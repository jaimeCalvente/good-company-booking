import json
import secrets
import smtplib
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from threading import Barrier
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage

from app import chat, google_calendar, mail, store
from app.main import TRAINER_KEY, app
from scope_answers.index import PassageIndex
from scope_answers.workflow import Claim, Draft, build_workflow

PREFIX = "/api/training"
STAFF = {"Authorization": f"Bearer {TRAINER_KEY}"}


class FakeEmbedding(Embeddings):
    def embed_documents(self, texts):
        return [[1.0] for _ in texts]

    def embed_query(self, text):
        return [1.0]


class FixedModel:
    def __init__(self, claims):
        self.claims = claims

    def with_structured_output(self, *args, **kwargs):
        return self

    def invoke(self, messages):
        self.sent = json.loads(messages[1].content)
        return {"parsed": Draft(claims=self.claims), "raw": AIMessage(content="")}


class TrainingTest(unittest.TestCase):
    def setUp(self):
        disabled = patch.object(google_calendar, "configured", return_value=None)
        disabled.start()
        self.addCleanup(disabled.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = patch("app.store.DATA", new=Path(self.temp.name))
        self.data.start()
        self.addCleanup(self.data.stop)
        # Reset the in-memory demo rate window for each fixture and use isolated clients.
        app.middleware_stack = None
        store.initialize()
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        today = store.now().astimezone(store.ZONE).date()
        self.day = next((today + timedelta(days=n)).isoformat() for n in range(1, 8)
                        if (today + timedelta(days=n)).weekday() in range(1, 6))

    def slots(self, service="consultation"):
        response = self.client.get(PREFIX + "/availability",
                                   params={"service": service, "first": self.day, "last": self.day})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["days"][self.day]

    def body(self, start, service="consultation"):
        return {"service": service, "start": start, "owner": "Sabine Kramer", "dog": "Bruno",
                "age": "14 months", "email": "sabine@good-company.test",
                "goal": "Practice calmer starts on our walks.", "token": secrets.token_urlsafe(32)}

    def auth(self, body):
        return {"Authorization": f"Bearer {body['token']}"}

    def book(self, body):
        response = self.client.post(PREFIX + "/bookings", json=body)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def booking_path(self, booked):
        return PREFIX + "/bookings/" + booked["id"]

    def test_shared_calendar_conflict_across_clients(self):
        start = self.slots()[0]
        barrier = Barrier(2)

        # TestClient used without an entered lifespan; initialize once and use separate cookie jars.
        def isolated_client():
            client = TestClient(app)
            try:
                barrier.wait(timeout=5)
                return client.post(PREFIX + "/bookings", json=self.body(start)).status_code
            finally:
                client.close()

        with ThreadPoolExecutor(2) as pool:
            futures = [pool.submit(isolated_client) for _ in range(2)]
            self.assertEqual(sorted(f.result(timeout=12) for f in futures), [201, 409])
        self.assertNotIn(start, self.slots())
        with store.database() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM bookings").fetchone()[0], 1)
            kinds = db.execute("SELECT kind FROM mail_outbox ORDER BY id").fetchall()
            self.assertEqual([row["kind"] for row in kinds], ["transactional", "reminder"])

    def test_booking_rejects_non_test_recipients_and_mail_rejects_remote_hosts(self):
        body = self.body(self.slots()[0])
        too_real = {**body, "email": "sabine@example.com"}
        response = self.client.post(PREFIX + "/bookings", json=too_real)
        self.assertEqual(response.status_code, 422)
        self.assertIn(".test", response.json()["detail"])
        booking = self.book(body)
        with patch.dict("app.mail.os.environ", {"GC_SMTP_HOST": "smtp.external.invalid"}), patch("app.mail.smtplib.SMTP") as smtp:
            self.assertTrue(mail.deliver_one())
        smtp.assert_not_called()
        with store.database() as db:
            self.assertEqual(mail.latest_mail_status(db, booking["id"])["status"], "failed")

    def test_ownership_atomic_reschedule_and_cancel(self):
        starts = self.slots()
        original = self.body(starts[0])
        first = self.book(original)
        self.assertEqual(first["id"], self.book(original)["id"])
        self.book(self.body(starts[4]))
        booking = self.booking_path(first)
        authorized = self.auth(original)
        stale = {"start": starts[4], "version": first["version"]}
        self.assertEqual(self.client.get(booking).status_code, 404)
        self.assertEqual(self.client.get(booking, headers=self.auth(self.body(starts[0]))).status_code, 404)
        self.assertEqual(self.client.post(booking + "/cancel", json={"version": 1}).status_code, 404)
        self.assertEqual(self.client.post(booking + "/reschedule", json=stale, headers=authorized).status_code, 409)
        view = self.client.get(booking, headers=authorized).json()
        self.assertEqual(view["start"], starts[0])
        self.assertEqual(view["version"], 1)
        self.assertNotIn(starts[0], self.slots())
        moved = self.client.post(booking + "/reschedule", json={"start": starts[8], "version": 1}, headers=authorized)
        self.assertEqual(moved.status_code, 200, moved.text)
        self.assertEqual(moved.json()["start"], starts[8])
        self.assertIn(starts[0], self.slots())
        self.assertNotIn(starts[8], self.slots())
        stale_cancel = self.client.post(booking + "/cancel", json={"version": 1}, headers=authorized)
        self.assertEqual(stale_cancel.status_code, 409)
        cancelled = self.client.post(booking + "/cancel", json={"version": 2}, headers=authorized)
        self.assertEqual(cancelled.json()["status"], "cancelled")
        self.assertIn(starts[8], self.slots())

    def test_in_person_duration_and_travel_buffer_applies_to_blocks_and_other_services(self):
        slots = self.slots()
        puppy_starts = self.slots("puppy")
        self.assertEqual(len(puppy_starts), len(slots) - 3)
        puppy = self.book(self.body(slots[0], "puppy"))
        self.assertEqual(puppy["end"], slots[4])
        self.assertNotIn(slots[4], self.slots())
        self.assertIn(slots[5], self.slots())
        self.assertEqual(self.client.post(PREFIX + "/bookings", json=self.body(slots[4])).status_code, 409)
        block = {"start": slots[4], "end": slots[5], "label": "Travel"}
        blocks = PREFIX + "/trainer/blocks"
        self.assertEqual(self.client.post(blocks, json=block).status_code, 401)
        self.assertEqual(self.client.post(blocks, json=block, headers=STAFF).status_code, 409)
        block.update(start=slots[5], end=slots[7])
        created = self.client.post(blocks, json=block, headers=STAFF)
        self.assertEqual(created.status_code, 201, created.text)
        self.assertNotIn(slots[5], self.slots())
        self.assertEqual(self.client.post(PREFIX + "/bookings", json=self.body(slots[5])).status_code, 409)
        schedule = self.client.get(PREFIX + "/trainer/schedule", headers=STAFF,
                                   params={"first": self.day, "last": self.day}).json()
        self.assertEqual(schedule["bookings"][0]["id"], puppy["id"])
        self.assertEqual(len(schedule["blocks"]), 1)
        self.assertNotIn("token_hash", schedule["bookings"][0])
        self.assertEqual(self.client.delete(blocks + "/" + created.json()["id"], headers=STAFF).status_code, 200)
        self.assertIn(slots[5], self.slots())

    def test_mail_outbox_retains_booking_on_failure_and_retries(self):
        body = self.body(self.slots()[0])
        booking = self.book(body)
        self.assertEqual(booking["mail"]["status"], "pending")
        with patch("app.mail.smtplib.SMTP", side_effect=ConnectionRefusedError):
            self.assertTrue(mail.deliver_one())
        view = self.client.get(self.booking_path(booking), headers=self.auth(body)).json()
        self.assertEqual(view["status"], "confirmed")
        self.assertEqual(view["mail"]["attempts"], 1)
        with store.database(write=True) as db:
            db.execute("UPDATE mail_outbox SET next_attempt=0 WHERE kind='transactional'")
        smtp = Mock()
        smtp.send_message.return_value = {}
        with patch("app.mail.smtplib.SMTP", return_value=smtp):
            self.assertTrue(mail.deliver_one())
        smtp.quit.assert_not_called()
        message = smtp.send_message.call_args.args[0]
        self.assertIn(booking["id"] + "." + body["token"], message.get_content())
        with store.database() as db:
            self.assertEqual(db.execute("SELECT body FROM mail_outbox WHERE kind='transactional'").fetchone()[0], "")
        view = self.client.get(self.booking_path(booking), headers=self.auth(body)).json()
        self.assertEqual(view["mail"]["status"], "sent")
        self.assertIsNotNone(view["mail"]["sent_at"])

    def test_mail_ambiguous_or_exhausted_attempts_do_not_retry(self):
        booking = self.book(self.body(self.slots()[0]))
        with store.database(write=True) as db:
            db.execute("UPDATE mail_outbox SET next_attempt=next_attempt+86400 WHERE kind='reminder'")
        smtp = Mock()
        smtp.send_message.side_effect = smtplib.SMTPServerDisconnected("connection lost during DATA")
        with patch("app.mail.smtplib.SMTP", return_value=smtp):
            self.assertTrue(mail.deliver_one())
            self.assertFalse(mail.deliver_one())
        with store.database(write=True) as db:
            self.assertEqual(mail.latest_mail_status(db, booking["id"])["status"], "unknown")
            db.execute("UPDATE mail_outbox SET status='pending', next_attempt=0, attempts=7 WHERE kind='transactional'")
        with patch("app.mail.smtplib.SMTP", side_effect=ConnectionRefusedError):
            self.assertTrue(mail.deliver_one())
            self.assertFalse(mail.deliver_one())
        with store.database() as db:
            self.assertEqual(mail.latest_mail_status(db, booking["id"])["status"], "failed")
        with store.database(write=True) as db:
            db.execute("UPDATE mail_outbox SET status='sending' WHERE kind='transactional'")
        mail.recover_interrupted()
        self.assertFalse(mail.deliver_one())
        with store.database() as db:
            self.assertEqual(mail.latest_mail_status(db, booking["id"])["status"], "unknown")

    def test_reminder_tracks_current_start_and_sends_only_once(self):
        slots = self.slots()
        details = self.body(slots[0])
        booked = self.book(details)
        path = self.booking_path(booked)
        headers = self.auth(details)
        current = store.now()
        with patch("app.mail.now", return_value=current):
            moved = self.client.post(path + "/reschedule", headers=headers, json={"start": slots[8], "version": 1})
        self.assertEqual(moved.status_code, 200, moved.text)
        with store.database() as db:
            reminder = db.execute("SELECT * FROM mail_outbox WHERE kind='reminder'").fetchone()
            start = datetime.fromisoformat(slots[8])
            self.assertIn(start.astimezone(store.ZONE).strftime("%H:%M"), reminder["body"])
            self.assertEqual(reminder["next_attempt"], max(int(current.timestamp()), int(start.timestamp()) - 86400))
        with patch("app.mail.deliver", return_value="sent") as delivery:
            self.assertTrue(mail.deliver_one())
            self.assertTrue(mail.deliver_one())
            with patch("app.mail.now", return_value=start - timedelta(minutes=30)):
                self.assertTrue(mail.deliver_one())
                self.assertFalse(mail.deliver_one())
            moved = self.client.post(path + "/reschedule", headers=headers, json={"start": slots[12], "version": 2})
            self.assertEqual(moved.status_code, 200, moved.text)
            later = datetime.fromisoformat(slots[12]) - timedelta(minutes=5)
            with patch("app.mail.now", return_value=later):
                self.assertTrue(mail.deliver_one())
                self.assertFalse(mail.deliver_one())
            self.assertEqual([call.args[0]["Subject"] for call in delivery.call_args_list].count("Good Company · Session reminder"), 1)

    def test_migrates_existing_bookings_and_outbox(self):
        details = self.body(self.slots()[0])
        booking = self.book(details)
        with store.database(write=True) as db:
            db.execute("DROP INDEX one_reminder")
            db.execute("DELETE FROM mail_outbox WHERE kind='reminder'")
            db.execute("ALTER TABLE mail_outbox DROP COLUMN kind")
        for _ in range(2):
            store.initialize()
            mail.recover_interrupted()
        with store.database() as db:
            rows = db.execute("SELECT kind, body FROM mail_outbox WHERE booking_id=? ORDER BY id", (booking["id"],)).fetchall()
            self.assertEqual([row["kind"] for row in rows], ["transactional", "reminder"])
            self.assertIn(details["token"], rows[0]["body"])
            self.assertNotIn(details["token"], rows[1]["body"])

    def test_cancel_suppresses_pending_or_claimed_reminder(self):
        slots = self.slots()
        with patch("app.mail.deliver", return_value="sent") as delivery:
            for index, status in enumerate(("pending", "sending")):
                details = self.body(slots[index * 4])
                booked = self.book(details)
                self.assertTrue(mail.deliver_one())
                with store.database(write=True) as db:
                    db.execute("UPDATE mail_outbox SET status=?, next_attempt=0 WHERE booking_id=? AND kind='reminder'",
                               (status, booked["id"]))
                cancelled = self.client.post(self.booking_path(booked) + "/cancel", headers=self.auth(details), json={"version": 1})
                self.assertEqual(cancelled.status_code, 200, cancelled.text)
                self.assertTrue(mail.deliver_one())
                self.assertFalse(mail.deliver_one())
                with store.database() as db:
                    self.assertEqual(mail.latest_mail_status(db, booked["id"], "reminder")["status"], "cancelled")
            self.assertFalse(any("reminder" in call.args[0]["Subject"] for call in delivery.call_args_list))

    def test_calendar_contract_busy_create_move_retry_and_cancel(self):
        slots = self.slots()
        api = google_calendar.GoogleCalendar("test@group.calendar.google.com", "test-client", "test-secret", "test-token")
        external = {"id": "someone-else", "start": {"dateTime": slots[0]}, "end": {"dateTime": slots[2]}}
        events = {}
        calls = []
        offline = False
        lose_create_reply = True

        def transport(method, *, event="", params=None, data=None):
            nonlocal lose_create_reply
            calls.append((method, event, params, data))
            if offline:
                raise google_calendar.CalendarError(503)
            if method == "GET":
                self.assertEqual(params["singleEvents"], "true")
                if not params.get("pageToken"):
                    return {"items": [external], "nextPageToken": "next"}
                return {"items": list(events.values())}
            self.assertEqual(params, {"sendUpdates": "none"})
            if method == "POST":
                events[data["id"]] = data
                if lose_create_reply:
                    lose_create_reply = False
                    raise google_calendar.CalendarError(503)
            elif event not in events:
                raise google_calendar.CalendarError(404)
            elif method == "PATCH":
                events[event].update(data)
            elif method == "DELETE":
                del events[event]

        with patch.object(google_calendar, "configured", return_value=api), patch.object(api, "call", side_effect=transport):
            google_calendar.initialize()
            self.assertNotIn(slots[0], self.slots())
            self.assertEqual(self.client.post(PREFIX + "/bookings", json=self.body(slots[0])).status_code, 409)
            offline = True
            self.assertEqual(self.client.post(PREFIX + "/bookings", json=self.body(slots[2])).status_code, 503)
            offline = False
            details = self.body(slots[2], "puppy")
            booked = self.book(details)
            self.assertTrue(google_calendar.deliver_one())
            identifier = google_calendar.event_id(booked["id"])
            self.assertEqual(events[identifier]["end"]["dateTime"], slots[7])
            self.assertNotIn("Sabine Kramer", json.dumps(events))
            with store.database(write=True) as db:
                self.assertEqual(google_calendar.status(db, db.execute("SELECT * FROM bookings").fetchone()), "pending")
                db.execute("UPDATE google_calendar_sync SET next_attempt=0")
            self.assertTrue(google_calendar.deliver_one())
            self.assertEqual([method for method, *_ in calls].count("POST"), 1)
            path = self.booking_path(booked)
            headers = self.auth(details)
            self.assertNotIn(slots[3], self.slots("puppy"))
            owner_slots = self.client.get(path + "/availability", params={"first": self.day, "last": self.day}, headers=headers)
            self.assertIn(slots[3], owner_slots.json()["days"][self.day])
            moved = self.client.post(path + "/reschedule", json={"start": slots[3], "version": 1}, headers=headers)
            self.assertEqual(moved.status_code, 200, moved.text)
            self.assertTrue(google_calendar.deliver_one())
            self.assertEqual(list(events), [identifier])
            self.assertEqual(events[identifier]["start"]["dateTime"], slots[3])
            offline = True
            cancelled = self.client.post(path + "/cancel", json={"version": 2}, headers=headers)
            self.assertEqual(cancelled.status_code, 200, cancelled.text)
            self.assertTrue(google_calendar.deliver_one())
            self.assertIn(identifier, events)
            offline = False
            with store.database(write=True) as db:
                db.execute("UPDATE google_calendar_sync SET next_attempt=0")
            self.assertTrue(google_calendar.deliver_one())
            self.assertEqual(events, {})

    def test_chat_citations_public_scope_and_invalid_quotes(self):
        temp = Path(self.temp.name)
        index = PassageIndex(temp / "public.db", FakeEmbedding(), "test")
        allowed = "Everyday walks is an individual, in-person session for lead pulling, distraction on walks, and practising a calmer start at the door."
        self.assertEqual(index.import_manifest(chat.MANIFEST), 10)
        with store.database() as db:
            self.assertIsNone(db.execute("SELECT 1 FROM sqlite_master WHERE name='answer_passages'").fetchone())
        with closing(sqlite3.connect(index.path)) as db, db:
            db.execute("INSERT INTO answer_passages VALUES (?,?,?,?,?,?,?)",
                       ("0-private/1", "staff", "Staff", "1", "Private", "Secret studio record.", "[1.0]"))
        model = FixedModel([Claim(source_id="everyday-walks/1", quote=allowed)])
        body = {"question": "Which session covers lead pulling?"}
        with patch("app.chat.workflow", return_value=build_workflow(index, model)):
            response = self.client.post(PREFIX + "/chat", json=body)
            self.assertEqual(response.status_code, 200)
            result = response.json()
            self.assertEqual(result["status"], "answered")
            self.assertEqual(result["service_ids"], ["walks"])
            self.assertEqual(result["claims"][0]["text"], allowed)
            self.assertTrue(result["claims"][0]["source"]["url"].endswith("#section-1"))
            source = self.client.get(result["claims"][0]["source"]["url"])
            self.assertIn(allowed, source.text)
            self.assertNotIn("Secret studio record", json.dumps(model.sent))
            rejected = self.client.post(PREFIX + "/chat", json={**body, "scope": "staff"})
            self.assertEqual(rejected.status_code, 422)
            model.claims = [Claim(source_id="0-private/1", quote="Secret studio record.")]
            self.assertEqual(self.client.post(PREFIX + "/chat", json=body).json()["status"], "unverified")
            model.claims = [Claim(source_id="everyday-walks/1", quote="for lead pulling, distraction on walks")]
            self.assertEqual(self.client.post(PREFIX + "/chat", json=body).json()["status"], "unverified")
            model.claims = []
            self.assertEqual(self.client.post(PREFIX + "/chat", json=body).json()["status"], "insufficient")
            wrong = "A studio sentence absent from every approved guide."
            with closing(sqlite3.connect(index.path)) as db, db:
                db.execute("UPDATE answer_passages SET body=? WHERE id='everyday-walks/1'", (wrong,))
            model.claims = [Claim(source_id="everyday-walks/1", quote=wrong)]
            self.assertEqual(self.client.post(PREFIX + "/chat", json=body).json()["status"], "unverified")

    def write_lock_free(self):
        """True when another connection could take the SQLite write lock right now."""
        with closing(sqlite3.connect(Path(self.temp.name) / "training.db", timeout=0.1)) as other:
            try:
                other.execute("BEGIN IMMEDIATE")
            except sqlite3.OperationalError:
                return False
            other.rollback()
            return True

    def test_google_calls_never_hold_the_database_write_lock(self):
        seen = []

        def busy(*args):
            seen.append(("busy", self.write_lock_free()))
            return []

        with patch.object(google_calendar, "busy", side_effect=busy):
            request = self.body(self.slots()[0])
            booked = self.book(request)
            later = self.slots()[-1]
            moved = self.client.post(self.booking_path(booked) + "/reschedule", headers=self.auth(request),
                                     json={"start": later, "version": booked["version"]})
            self.assertEqual(moved.status_code, 200, moved.text)

        api = google_calendar.GoogleCalendar("test@group.calendar.google.com", "id", "secret", "token")

        def transport(method, **kwargs):
            seen.append((method, self.write_lock_free()))
            return {}

        with patch.object(google_calendar, "configured", return_value=api), patch.object(api, "call", side_effect=transport):
            with store.database(write=True) as db:
                google_calendar.enqueue(db, booked["id"])
            self.assertTrue(google_calendar.deliver_one())
            with store.database() as db:
                self.assertEqual(google_calendar.status(db, db.execute("SELECT * FROM bookings").fetchone()), "synced")
        # Availability listings, the booking, the move, then the calendar write.
        self.assertGreaterEqual([name for name, _ in seen].count("busy"), 2)
        self.assertEqual(seen[-1][0], "PATCH")
        self.assertTrue(all(free for _, free in seen), seen)

    def test_booking_rate_limit_is_per_client(self):
        path = PREFIX + "/bookings"
        for _ in range(30):
            self.client.post(path, json={})
        self.assertEqual(self.client.post(path, json={}).status_code, 429)
        other = TestClient(app, client=("198.51.100.7", 50000))
        self.addCleanup(other.close)
        self.assertEqual(other.post(path, json={}).status_code, 422)

    def test_chat_unavailable_never_blocks_booking_and_request_caps(self):
        with patch("app.chat.workflow", side_effect=ConnectionError):
            path = PREFIX + "/chat"
            self.assertEqual(self.client.post(path, json={"question": "What should I bring?"}).status_code, 503)
            self.assertEqual(self.client.post(path, json={"question": "X" * 9000}).status_code, 413)
            for _ in range(10):
                self.assertEqual(self.client.post(path, json={"question": "What should I bring?"}).status_code, 503)
            self.assertEqual(self.client.post(path, json={"question": "What should I bring?"}).status_code, 429)
            self.book(self.body(self.slots()[0]))
