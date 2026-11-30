"""Google Calendar v3 adapter and durable trainer event projection."""
import json
import logging
import os
from datetime import date, datetime
from functools import lru_cache
from threading import Lock
from time import monotonic, time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from fastapi import HTTPException

from .store import database, iso, local_midnight

logger = logging.getLogger("uvicorn.error")
API = "https://www.googleapis.com/calendar/v3"
TOKEN = "https://oauth2.googleapis.com/token"


class CalendarError(Exception):
    def __init__(self, status=None):
        super().__init__(status)
        self.status = status


def request(url, *, method="GET", body=None, headers=None):
    try:
        with urlopen(Request(url, data=body, headers=headers or {}, method=method), timeout=5) as response:
            content = response.read()
            return json.loads(content) if content else {}
    except HTTPError as exc:
        exc.close()
        raise CalendarError(exc.code) from None
    except (URLError, OSError, ValueError):
        raise CalendarError() from None


def event_id(booking_id):
    return "gc" + booking_id


def event_time(value):
    if "dateTime" in value:
        return datetime.fromisoformat(value["dateTime"]).timestamp()
    return local_midnight(date.fromisoformat(value["date"]))


class GoogleCalendar:
    def __init__(self, calendar_id, client_id, secret, refresh_token):
        self.calendar_id = calendar_id
        self.events = API + "/calendars/" + quote(calendar_id, safe="") + "/events"
        self.credentials = {"client_id": client_id, "client_secret": secret, "refresh_token": refresh_token,
                            "grant_type": "refresh_token"}
        self.token = ""
        self.expires = 0
        self.lock = Lock()

    def access_token(self):
        with self.lock:
            if monotonic() >= self.expires:
                data = request(TOKEN, method="POST", body=urlencode(self.credentials).encode(),
                               headers={"Content-Type": "application/x-www-form-urlencoded"})
                try:
                    self.token = data["access_token"]
                    self.expires = monotonic() + max(0, data["expires_in"] - 30)
                except (KeyError, TypeError):
                    raise CalendarError() from None
            return self.token

    def call(self, method, *, event="", params=None, data=None):
        url = self.events + ("/" + event if event else "") + ("?" + urlencode(params) if params else "")
        token = self.access_token()
        try:
            return request(url, method=method, body=json.dumps(data).encode() if data is not None else None,
                           headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
        except CalendarError as exc:
            if exc.status == 401:
                with self.lock:
                    if token == self.token:
                        self.expires = 0
            raise

    def busy(self, start, end, omit=""):
        params = {"timeMin": iso(start), "timeMax": iso(end), "singleEvents": "true", "showDeleted": "false",
                  "timeZone": "Europe/Berlin", "fields": "nextPageToken,items(id,status,transparency,start,end)"}
        occupied = []
        for _ in range(20):
            page = self.call("GET", params=params)
            try:
                for event in page.get("items", []):
                    if event["id"] == event_id(omit) or event.get("status") == "cancelled" or event.get("transparency") == "transparent":
                        continue
                    occupied.append({"starts": event_time(event["start"]), "ends": event_time(event["end"])})
            except (KeyError, TypeError, ValueError):
                raise CalendarError() from None
            if not page.get("nextPageToken"):
                return occupied
            params["pageToken"] = page["nextPageToken"]
        raise CalendarError()

    def sync(self, row):
        identifier = event_id(row["id"])
        options = {"sendUpdates": "none"}
        if row["status"] == "cancelled":
            try:
                self.call("DELETE", event=identifier, params=options)
            except CalendarError as exc:
                if exc.status not in (404, 410):
                    raise
            return
        data = {
            "summary": "Good Company · " + row["service_name"],
            "start": {"dateTime": iso(row["starts"])},
            "end": {"dateTime": iso(row["ends"] + row["buffer"] * 60)},
            "visibility": "private",
            "transparency": "opaque",
            "reminders": {"useDefault": False},
        }
        try:
            self.call("PATCH", event=identifier, params=options, data=data)
        except CalendarError as exc:
            if exc.status != 404:
                raise
            try:
                self.call("POST", params=options, data={**data, "id": identifier})
            except CalendarError as duplicate:
                if duplicate.status != 409:
                    raise
                self.call("PATCH", event=identifier, params=options, data=data)


@lru_cache(maxsize=1)
def configured():
    keys = ("GC_GOOGLE_CALENDAR_ID", "GC_GOOGLE_CLIENT_ID", "GC_GOOGLE_CLIENT_SECRET", "GC_GOOGLE_REFRESH_TOKEN")
    values = [os.getenv(key, "").strip() for key in keys]
    if any(values):
        if not all(values):
            raise RuntimeError("Set all four Good Company Google Calendar configuration values.")
        return GoogleCalendar(*values)


def initialize():
    adapter = configured()
    with database(write=True) as db:
        binding = db.execute("SELECT calendar_id FROM google_calendar_config WHERE id=1").fetchone()
        if binding and (not adapter or adapter.calendar_id != binding["calendar_id"]):
            raise RuntimeError("This Good Company database is already bound to a Google Calendar. Restore its configuration or use a separate data directory.")
        if adapter and binding is None:
            db.execute("INSERT INTO google_calendar_config VALUES (1,?)", (adapter.calendar_id,))
            db.execute("""
                INSERT INTO google_calendar_sync(booking_id)
                SELECT id FROM bookings WHERE status='confirmed' AND starts>?
            """, (int(time()),))


def busy(start, end, omit=""):
    adapter = configured()
    if adapter is None:
        return []
    try:
        return adapter.busy(start, end, omit)
    except CalendarError as exc:
        logger.warning("Good Company Google Calendar availability request failed status=%s", exc.status)
        raise HTTPException(503, "The trainer calendar is temporarily unavailable. Try again shortly.") from None


def ensure_available(start, end, omit="", occupied=None):
    """Reject overlaps with Google busy periods.

    Callers fetch `occupied` with busy() before opening a SQLite write transaction, so a slow
    Google API never holds the database lock that every other booking needs.
    """
    rows = busy(start, end, omit) if occupied is None else occupied
    if any(row["starts"] < end and row["ends"] > start for row in rows):
        raise HTTPException(409, "That time is unavailable. Choose another slot.")


def enqueue(db, booking_id):
    if configured():
        db.execute("""
            INSERT INTO google_calendar_sync(booking_id) VALUES (?)
            ON CONFLICT(booking_id) DO UPDATE SET attempts=0, next_attempt=0
        """, (booking_id,))


def deliver_one():
    adapter = configured()
    if adapter is None:
        return
    # The HTTP calls run outside any SQLite transaction so a slow Google API cannot block bookings.
    # Ordering stays safe because the app runs one delivery worker: it pushes the booking's full
    # current state, records the version it pushed, and picks the booking up again if it changed
    # meanwhile, so an older move can never overwrite a newer cancellation.
    with database() as db:
        row = db.execute("""
            SELECT b.*, sync.attempts, sync.applied_version
            FROM google_calendar_sync sync JOIN bookings b ON b.id=sync.booking_id
            WHERE sync.applied_version<b.version AND sync.next_attempt<=?
            ORDER BY sync.next_attempt, b.id LIMIT 1
        """, (int(time()),)).fetchone()
    if row is None:
        return
    try:
        adapter.sync(row)
    except CalendarError as exc:
        attempts = row["attempts"] + 1
        retry = int(time()) + min(300, 2 ** min(attempts, 9))
        with database(write=True) as db:
            db.execute("UPDATE google_calendar_sync SET attempts=?, next_attempt=? WHERE booking_id=?",
                       (attempts, retry, row["id"]))
        logger.warning("Good Company Google Calendar sync pending booking=%s status=%s attempt=%s",
                       row["id"], exc.status, attempts)
    else:
        with database(write=True) as db:
            db.execute("""
                UPDATE google_calendar_sync SET applied_version=MAX(applied_version, ?), attempts=0, next_attempt=0
                WHERE booking_id=?
            """, (row["version"], row["id"]))
    return True


def status(db, row):
    sync = db.execute("SELECT * FROM google_calendar_sync WHERE booking_id=?", (row["id"],)).fetchone()
    if sync:
        return "synced" if sync["applied_version"] == row["version"] else "pending"
    return "local"
