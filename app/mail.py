"""Durable delivery to the local SMTP inbox, with retries independent of booking."""
import logging
import os
import smtplib
from contextlib import closing
from datetime import datetime
from email.message import EmailMessage
from time import time

from .store import ZONE, database, iso, now

logger = logging.getLogger("uvicorn.error")


def content(booking, token=None):
    start = datetime.fromtimestamp(booking["starts"], ZONE).strftime("%A, %d %B %Y at %H:%M %Z")
    public = os.getenv("GC_PUBLIC_URL", "http://127.0.0.1:8101").rstrip("/")
    link = f"Manage this session: {public}/manage#{booking['id']}.{token}\n\n" if token else ""
    return (
        f"{booking['service_name']} for {booking['dog']}\n"
        f"{start} · {booking['duration']} minutes\n"
        f"Reference: {booking['id']}\n\n"
        f"{link}"
        "Fictional portfolio demo. No payment is collected. Keep the link private."
    )


def enqueue(db, booking, action, token):
    message = content(booking, token)
    booking_id = booking["id"]
    db.execute("INSERT INTO mail_outbox(booking_id, recipient, subject, body) VALUES (?,?,?,?)",
               (booking_id, booking["email"], f"Good Company · Session {action}", message))
    if action == "cancelled":
        db.execute("""
            UPDATE mail_outbox SET status='cancelled', body=''
            WHERE booking_id=? AND kind='reminder' AND status IN ('pending', 'sending')
        """, (booking_id,))
        return
    schedule_reminder(db, booking, message)


def schedule_reminder(db, booking, message):
    due = max(int(now().timestamp()), booking["starts"] - 24 * 60 * 60)
    db.execute("""
        INSERT INTO mail_outbox(booking_id, recipient, subject, body, next_attempt, kind)
        VALUES (?,?,?,?,?,'reminder')
        ON CONFLICT(booking_id) WHERE kind='reminder' DO UPDATE SET
            body=excluded.body, next_attempt=excluded.next_attempt, attempts=0, status='pending'
        WHERE mail_outbox.status IN ('pending', 'sending', 'failed')
    """, (booking["id"], booking["email"], "Good Company · Session reminder", message, due))


def recover_interrupted():
    with database(write=True) as db:
        db.execute("UPDATE mail_outbox SET status='unknown', body='' WHERE status='sending'")
        legacy = db.execute("""
            SELECT bookings.* FROM bookings WHERE status='confirmed' AND starts>?
            AND NOT EXISTS (SELECT 1 FROM mail_outbox WHERE booking_id=bookings.id AND kind='reminder')
        """, (int(now().timestamp()),)).fetchall()
        for booking in legacy:
            schedule_reminder(db, booking, content(booking))


def deliver_one():
    with database(write=True) as db:
        current = int(now().timestamp())
        db.execute("""
            UPDATE mail_outbox SET status='cancelled', body=''
            WHERE kind='reminder' AND status='pending' AND booking_id IN
                (SELECT id FROM bookings WHERE status='cancelled' OR starts<=?)
        """, (current,))
        row = db.execute("""
            SELECT candidate.*, booking.version FROM mail_outbox candidate
             JOIN bookings booking ON booking.id=candidate.booking_id
             WHERE candidate.status='pending' AND candidate.next_attempt <= ?
               AND NOT EXISTS (SELECT 1 FROM mail_outbox earlier
                    WHERE earlier.booking_id=candidate.booking_id AND earlier.kind='transactional'
                      AND earlier.status IN ('pending', 'sending')
                      AND (candidate.kind='reminder' OR earlier.id < candidate.id))
             ORDER BY candidate.id LIMIT 1
        """, (current,)).fetchone()
        if row is None:
            return False
        db.execute("UPDATE mail_outbox SET status='sending', attempts=attempts+1 WHERE id=?", (row["id"],))
    if row["kind"] == "reminder":
        # Hold the booking write lock through SMTP. A change can invalidate an unstarted
        # claim, and a cancellation can only commit before or after the actual submission.
        with database(write=True) as db:
            claimed = db.execute("""
                SELECT mail.status, booking.starts, booking.version FROM mail_outbox mail
                JOIN bookings booking ON booking.id=mail.booking_id WHERE mail.id=?
            """, (row["id"],)).fetchone()
            if claimed["status"] == "sending" and claimed["version"] == row["version"]:
                if claimed["starts"] <= now().timestamp():
                    db.execute("UPDATE mail_outbox SET status='cancelled', body='' WHERE id=?", (row["id"],))
                else:
                    record_delivery(db, row, submit(row))
        return True
    state = submit(row)
    with database(write=True) as db:
        record_delivery(db, row, state)
    return True


def submit(row):
    message = EmailMessage()
    message["From"] = "Good Company <training@good-company.example>"
    message["To"] = row["recipient"]
    message["Subject"] = row["subject"]
    message["Message-ID"] = f"<{row['booking_id']}.{row['id']}@good-company.example>"
    message.set_content(row["body"])
    return deliver(message)


def record_delivery(db, row, state):
    attempts = row["attempts"] + 1
    sent_at = int(time()) if state == "sent" else None
    if state == "pending" and attempts >= 8:
        state = "failed"
    next_attempt = int(time()) + min(300, 2 ** attempts) if state == "pending" else 0
    db.execute("""
        UPDATE mail_outbox SET status=?, attempts=?, next_attempt=?, sent_at=?, body=? WHERE id=?
    """, (state, attempts, next_attempt, sent_at, row["body"] if state == "pending" else "", row["id"]))
    if state != "sent":
        logger.info("Good Company mail state=%s id=%s attempt=%s", state, row["id"], attempts)


def deliver(message):
    """Retry explicit transient failures. A lost reply during submission is ambiguous."""
    host = os.getenv("GC_SMTP_HOST", "127.0.0.1")
    if host not in {"mail", "localhost", "127.0.0.1", "::1"}:
        return "failed"
    try:
        smtp = smtplib.SMTP(host, int(os.getenv("GC_SMTP_PORT", "1025")), timeout=4)
    except smtplib.SMTPResponseException as exc:
        return "pending" if 400 <= exc.smtp_code < 500 else "failed"
    except OSError:
        return "pending"

    try:
        with closing(smtp):
            refused = smtp.send_message(message)
            if refused:
                raise smtplib.SMTPRecipientsRefused(refused)
    except smtplib.SMTPRecipientsRefused as exc:
        return "pending" if all(400 <= code < 500 for code, _ in exc.recipients.values()) else "failed"
    except smtplib.SMTPResponseException as exc:
        return "pending" if 400 <= exc.smtp_code < 500 else "failed"
    except OSError:
        return "unknown"
    return "sent"


def latest_mail_status(db, booking_id, kind="transactional"):
    row = db.execute("""
        SELECT status, attempts, sent_at FROM mail_outbox WHERE booking_id=? AND kind=?
        ORDER BY id DESC LIMIT 1
    """, (booking_id, kind)).fetchone()
    return {"status": "pending" if row["status"] == "sending" else row["status"], "attempts": row["attempts"] - (row["status"] == "sending"),
            "sent_at": iso(row["sent_at"]) if row["sent_at"] is not None else None} if row else None
