"""Shared trainer calendar. Every booking and block mutation takes a write lock."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import HTTPException

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "content" / "catalog.json"
ZONE = ZoneInfo("Europe/Berlin")
ZONE_NAME = "Europe/Berlin"
HORIZON = 30
DATA = Path(os.getenv("GC_DATA", ROOT / "data"))
SCHEMA = """
CREATE TABLE IF NOT EXISTS services (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, duration INTEGER NOT NULL,
    buffer INTEGER NOT NULL, format TEXT NOT NULL, price_cents INTEGER NOT NULL, prerequisite TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS bookings (
    id TEXT PRIMARY KEY, token_hash TEXT NOT NULL UNIQUE,
    service_id TEXT NOT NULL REFERENCES services(id), service_name TEXT NOT NULL,
    duration INTEGER NOT NULL, buffer INTEGER NOT NULL, price_cents INTEGER NOT NULL, starts INTEGER NOT NULL,
    ends INTEGER NOT NULL, owner TEXT NOT NULL, email TEXT NOT NULL,
    dog TEXT NOT NULL, age TEXT NOT NULL, goal TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('confirmed', 'cancelled')),
    version INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS bookings_period ON bookings(status, starts, ends);
CREATE TABLE IF NOT EXISTS blocks (
    id TEXT PRIMARY KEY, starts INTEGER NOT NULL, ends INTEGER NOT NULL, label TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mail_outbox (
    id INTEGER PRIMARY KEY, booking_id TEXT NOT NULL REFERENCES bookings(id),
    recipient TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0,
    next_attempt INTEGER NOT NULL DEFAULT 0, sent_at INTEGER, kind TEXT NOT NULL DEFAULT 'transactional'
);
CREATE TABLE IF NOT EXISTS google_calendar_config (
    id INTEGER PRIMARY KEY CHECK(id=1), calendar_id TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS google_calendar_sync (
    booking_id TEXT PRIMARY KEY REFERENCES bookings(id),
    applied_version INTEGER NOT NULL DEFAULT 0,
    attempts INTEGER NOT NULL DEFAULT 0, next_attempt INTEGER NOT NULL DEFAULT 0
);
"""


@contextmanager
def database(*, write=False):
    db = sqlite3.connect(DATA / "training.db", timeout=8)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def initialize():
    DATA.mkdir(parents=True, exist_ok=True)
    with database(write=True) as db:
        db.executescript(SCHEMA)
    with database(write=True) as db:
        if not any(row["name"] == "kind" for row in db.execute("PRAGMA table_info(mail_outbox)")):
            db.execute("ALTER TABLE mail_outbox ADD COLUMN kind TEXT NOT NULL DEFAULT 'transactional'")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_reminder ON mail_outbox(booking_id) WHERE kind='reminder'")
        for service in json.loads(CATALOG.read_text(encoding="utf-8")):
            db.execute("""
                INSERT INTO services VALUES (:id, :name, :duration, :buffer, :format, :price_cents, :prerequisite)
                ON CONFLICT(id) DO UPDATE SET name=excluded.name, duration=excluded.duration,
                buffer=excluded.buffer, format=excluded.format, price_cents=excluded.price_cents, prerequisite=excluded.prerequisite
            """, service)


def now():
    return datetime.now(UTC)


def timestamp(value):
    if value.tzinfo is None or value.microsecond:
        raise HTTPException(422, "Select a time with a timezone and whole seconds.")
    return int(value.timestamp())


def iso(epoch):
    return datetime.fromtimestamp(epoch, UTC).isoformat().replace("+00:00", "Z")


def date_bounds(first, last):
    today = now().astimezone(ZONE).date()
    if not today <= first <= last <= today + timedelta(days=HORIZON):
        raise HTTPException(422, "Choose a date within the next 30 days.")
    if (last - first).days > 13:
        raise HTTPException(422, "Choose at most 14 days.")


def service_week(start, duration):
    """Tuesday–Saturday, 09:00–17:00 Berlin time, quarter-hour starts."""
    day = datetime.fromtimestamp(start, ZONE)
    end = day + timedelta(minutes=duration)
    return (day.weekday() in range(1, 6) and day.minute % 15 == 0 and day.second == 0
            and day.time() >= time(9) and end.date() == day.date() and end.time() <= time(17))


def in_future(start):
    current = now()
    last_day = current.astimezone(ZONE).date() + timedelta(days=HORIZON)
    return current.timestamp() < start < local_midnight(last_day + timedelta(days=1))


def busy(db, start, end, omit=""):
    return db.execute("""
        SELECT 1 FROM bookings
         WHERE status='confirmed' AND id != ? AND starts < ? AND ends + buffer * 60 > ?
        UNION ALL SELECT 1 FROM blocks WHERE starts < ? AND ends > ?
        LIMIT 1
    """, (omit, end, start, end, start)).fetchone()


def ensure_available(db, start, duration, buffer, omit=""):
    end = start + duration * 60
    if not in_future(start) or not service_week(start, duration + buffer) or busy(db, start, end + buffer * 60, omit):
        raise HTTPException(409, "That time is unavailable. Choose another slot.")
    return end


def catalog_service(db, service_id):
    row = db.execute("SELECT * FROM services WHERE id=?", (service_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Session not found.")
    return row


def local_midnight(day: date):
    return int(datetime.combine(day, time.min, ZONE).timestamp())


def availability(db, first, last, duration, buffer, omit="", external=None):
    date_bounds(first, last)
    lower, upper = local_midnight(first), local_midnight(last + timedelta(days=1))
    occupied = list(db.execute("""
        SELECT starts, ends + buffer * 60 AS ends FROM bookings
         WHERE status='confirmed' AND id != ? AND starts < ? AND ends + buffer * 60 > ?
        UNION ALL SELECT starts, ends FROM blocks WHERE starts < ? AND ends > ?
    """, (omit, upper, lower, upper, lower)).fetchall())
    if external:
        occupied.extend(external(lower, upper, omit))
    current = int(now().timestamp())
    slots = {}
    for offset in range((last - first).days + 1):
        day = first + timedelta(days=offset)
        slots[day.isoformat()] = result = []
        if day.weekday() not in range(1, 6):
            continue
        morning = datetime.combine(day, time(9), ZONE)
        for minutes in range(0, 8 * 60 - duration - buffer + 1, 15):
            start = int((morning + timedelta(minutes=minutes)).timestamp())
            end = start + (duration + buffer) * 60
            if start > current and not any(row["starts"] < end and row["ends"] > start for row in occupied):
                result.append(iso(start))
    return slots
