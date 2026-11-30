"""Good Company's local, same-origin website and appointment API."""
import asyncio
import hmac
import logging
import os
import secrets
from collections import deque
from contextlib import asynccontextmanager
from datetime import date, timedelta
from hashlib import sha256
from html import escape
from pathlib import Path
from time import monotonic
from typing import Annotated, ClassVar, Literal

from email_validator import EmailNotValidError, validate_email
from fastapi import Depends, FastAPI, Header, HTTPException, Path as ApiPath, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from . import chat, google_calendar, mail
from .store import (
    HORIZON,
    ROOT,
    ZONE,
    ZONE_NAME,
    availability,
    busy,
    catalog_service,
    database,
    ensure_available,
    initialize,
    iso,
    local_midnight,
    now,
    timestamp,
)

WEBSITE = Path(os.getenv("GC_WEBSITE", ROOT / "web"))
TRAINER_KEY = os.getenv("GC_TRAINER_KEY", "good-company-demo")
Token = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{43}$")]
Id = Annotated[str, ApiPath(pattern=r"^[0-9a-f]{24}$")]
Authorization = Annotated[str, Header(max_length=256)]
logger = logging.getLogger("uvicorn.error")


async def delivery_loop(stop, deliver):
    while not stop.is_set():
        try:
            if await asyncio.to_thread(deliver):
                continue
        except Exception as exc:  # noqa: BLE001 - one failed pass must not stop the background worker
            logger.warning("Good Company delivery worker error_type=%s", type(exc).__name__)
        try:
            await asyncio.wait_for(stop.wait(), timeout=2)
        except TimeoutError:
            pass


@asynccontextmanager
async def lifespan(_):
    initialize()
    google_calendar.initialize()
    mail.recover_interrupted()
    stop = asyncio.Event()
    workers = [asyncio.create_task(delivery_loop(stop, mail.deliver_one))]
    if google_calendar.configured():
        workers.append(asyncio.create_task(delivery_loop(stop, google_calendar.deliver_one)))
    try:
        yield
    finally:
        stop.set()
        await asyncio.gather(*workers)


app = FastAPI(title="Good Company", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)


class RequestBounds:
    """Limit live loopback workload before parsing public JSON request bodies."""

    # Requests per minute for one client address; the whole site accepts GLOBAL times as many,
    # so one busy visitor cannot lock everyone else out of booking.
    limits: ClassVar[dict[str, int]] = {"/api/training/chat": 12, "/api/training/bookings": 30}
    GLOBAL = 5

    def __init__(self, app):
        self.app = app
        self.recent = {}

    def allow(self, key, limit, current):
        recent = self.recent.setdefault(key, deque())
        while recent and recent[0] <= current - 60:
            recent.popleft()
        return len(recent) < limit

    def prune(self, current):
        for key in [key for key, recent in self.recent.items() if not recent or recent[-1] <= current - 60]:
            del self.recent[key]

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST" or not scope["path"].startswith("/api/training/"):
            await self.app(scope, receive, send)
            return

        path = scope["path"]
        if path in self.limits:
            current = monotonic()
            if len(self.recent) > 10_000:
                self.prune(current)
            # Behind a reverse proxy every request shares the proxy's address; set the proxy's
            # forwarded-for handling (uvicorn --proxy-headers) so this sees the visitor's address.
            client = (scope.get("client") or ("unknown",))[0]
            keys = ((path, client), (path, "*"))
            limits = (self.limits[path], self.limits[path] * self.GLOBAL)
            if not all(self.allow(key, limit, current) for key, limit in zip(keys, limits)):
                response = JSONResponse({"detail": "Too many requests. Try again in a minute."},
                                        status_code=429, headers={"Retry-After": "60"})
                await response(scope, receive, send)
                return
            for key in keys:
                self.recent[key].append(current)

        body = bytearray()
        while True:
            progress = await receive()
            if progress["type"] == "http.disconnect":
                return
            chunk = progress.get("body", b"")
            if len(body) + len(chunk) > 8192:
                response = JSONResponse({"detail": "Request is too large."}, status_code=413)
                await response(scope, receive, send)
                return
            body.extend(chunk)
            if not progress.get("more_body"):
                break

        sent = False

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)


app.add_middleware(RequestBounds)


@app.middleware("http")
async def local_privacy(request: Request, call_next):
    response = await call_next(request)
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.url.path.startswith("/api/") or request.url.path in ("/manage", "/trainer"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def bad_input(_request, error):
    for problem in error.errors():
        if problem["loc"] == ("body", "email"):
            return JSONResponse({"detail": "Enter a fictional .test email address."}, status_code=422)
    return JSONResponse({"detail": "Check the supplied fields and try again."}, status_code=422)


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class BookingInput(Body):
    service: Literal["consultation", "puppy", "walks"]
    start: AwareDatetime
    owner: str = Field(min_length=2, max_length=80)
    email: str = Field(max_length=160)
    dog: str = Field(min_length=1, max_length=60)
    age: str = Field(min_length=1, max_length=60)
    goal: str = Field(min_length=8, max_length=600)
    token: Token
    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        try:
            address = validate_email(value, check_deliverability=False, test_environment=True)
        except EmailNotValidError as exc:
            raise ValueError("Invalid demo email") from exc
        if not address.ascii_domain.endswith(".test"):
            raise ValueError("Use a fictional .test email address")
        return address.normalized


class ChangeTime(Body):
    start: AwareDatetime
    version: int = Field(ge=1)


class Cancel(Body):
    version: int = Field(ge=1)


class BlockTime(Body):
    start: AwareDatetime
    end: AwareDatetime
    label: str = Field(min_length=2, max_length=80)


def random_id():
    return secrets.token_hex(12)


def digest(token):
    return sha256(token.encode()).hexdigest()


def bearer(value):
    prefix, _, token = value.partition(" ")
    return token if prefix.lower() == "bearer" else ""


def owned(db, booking_id, token):
    row = db.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
    if row is None or not hmac.compare_digest(row["token_hash"], digest(token)):
        raise HTTPException(404, "Appointment not found. Check your private link.")
    return row


def trainer(authorization: Authorization = ""):
    if not TRAINER_KEY or not hmac.compare_digest(bearer(authorization).encode(), TRAINER_KEY.encode()):
        raise HTTPException(401, "Enter the trainer access key.")


def pack(db, row, *, staff=False):
    data = {k: row[k] for k in ("id", "service_id", "service_name", "duration", "price_cents", "owner",
                                "dog", "age", "goal", "status", "version")}
    data.update(start=iso(row["starts"]), end=iso(row["ends"]),
                mail=mail.latest_mail_status(db, row["id"]),
                can_change=row["status"] == "confirmed" and row["starts"] > now().timestamp())
    if staff:
        data["email"] = row["email"]
        data["google_calendar"] = google_calendar.status(db, row)
        data["reminder"] = mail.latest_mail_status(db, row["id"], "reminder")
    return data


@app.get("/api/training/catalog")
def catalog():
    current = now().astimezone(ZONE).date()
    with database() as db:
        rows = db.execute("SELECT * FROM services ORDER BY id").fetchall()
        return {"services": [dict(row) for row in rows], "timezone": ZONE_NAME,
                "today": current, "last_date": current + timedelta(days=HORIZON)}


@app.get("/api/training/availability")
def public_slots(service: str, first: date, last: date):
    with database() as db:
        selected = catalog_service(db, service)
        return {"days": availability(db, first, last, selected["duration"], selected["buffer"],
                                     external=google_calendar.busy)}


@app.post("/api/training/bookings", status_code=201)
def book(body: BookingInput):
    start = timestamp(body.start)
    # Ask Google for busy periods before taking the SQLite write lock (see google_calendar.ensure_available).
    with database() as db:
        replay = db.execute("SELECT 1 FROM bookings WHERE token_hash=?", (digest(body.token),)).fetchone()
        selected = catalog_service(db, body.service)
    occupied = [] if replay else google_calendar.busy(start, start + (selected["duration"] + selected["buffer"]) * 60)
    with database(write=True) as db:
        prior = db.execute("SELECT * FROM bookings WHERE token_hash=?", (digest(body.token),)).fetchone()
        if prior:
            given = (body.service, start, body.owner, body.email, body.dog, body.age, body.goal)
            keys = ("service_id", "starts", "owner", "email", "dog", "age", "goal")
            if tuple(prior[key] for key in keys) != given or prior["version"] != 1:
                raise HTTPException(409, "This booking request has already been used.")
            return pack(db, prior)
        service = catalog_service(db, body.service)
        end = ensure_available(db, start, service["duration"], service["buffer"])
        google_calendar.ensure_available(start, end + service["buffer"] * 60, occupied=occupied)
        booking_id = random_id()
        db.execute("""
            INSERT INTO bookings(id,token_hash,service_id,service_name,duration,buffer,price_cents,
                                 starts,ends,owner,email,dog,age,goal,status)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,'confirmed')
        """, (booking_id, digest(body.token), body.service, service["name"], service["duration"], service["buffer"],
              service["price_cents"], start, end, body.owner, body.email, body.dog, body.age, body.goal))
        row = owned(db, booking_id, body.token)
        mail.enqueue(db, row, "confirmed", body.token)
        google_calendar.enqueue(db, booking_id)
        return pack(db, row)


@app.get("/api/training/bookings/{booking_id}")
def view_booking(booking_id: Id, authorization: Authorization = ""):
    with database() as db:
        return pack(db, owned(db, booking_id, bearer(authorization)))


@app.get("/api/training/bookings/{booking_id}/availability")
def owner_slots(booking_id: Id, first: date, last: date, authorization: Authorization = ""):
    with database() as db:
        row = owned(db, booking_id, bearer(authorization))
        return {"days": availability(db, first, last, row["duration"], row["buffer"], row["id"], google_calendar.busy)}


def ensure_mutable(row, version):
    if row["version"] != version:
        raise HTTPException(409, "This booking changed. Refresh before trying again.")
    if row["status"] != "confirmed" or row["starts"] <= now().timestamp():
        raise HTTPException(409, "Only upcoming confirmed sessions can be changed.")


@app.post("/api/training/bookings/{booking_id}/reschedule")
def reschedule(booking_id: Id, body: ChangeTime, authorization: Authorization = ""):
    token = bearer(authorization)
    start = timestamp(body.start)
    with database() as db:
        current = owned(db, booking_id, token)
    occupied = (google_calendar.busy(start, start + (current["duration"] + current["buffer"]) * 60, booking_id)
                if start != current["starts"] else [])
    with database(write=True) as db:
        row = owned(db, booking_id, token)
        ensure_mutable(row, body.version)
        if start == row["starts"]:
            return pack(db, row)
        end = ensure_available(db, start, row["duration"], row["buffer"], booking_id)
        google_calendar.ensure_available(start, end + row["buffer"] * 60, booking_id, occupied=occupied)
        db.execute("UPDATE bookings SET starts=?, ends=?, version=version+1 WHERE id=?", (start, end, booking_id))
        updated = owned(db, booking_id, token)
        mail.enqueue(db, updated, "rescheduled", token)
        google_calendar.enqueue(db, booking_id)
        return pack(db, updated)


@app.post("/api/training/bookings/{booking_id}/cancel")
def cancel(booking_id: Id, body: Cancel, authorization: Authorization = ""):
    token = bearer(authorization)
    with database(write=True) as db:
        row = owned(db, booking_id, token)
        ensure_mutable(row, body.version)
        db.execute("UPDATE bookings SET status='cancelled', version=version+1 WHERE id=?", (booking_id,))
        updated = owned(db, booking_id, token)
        mail.enqueue(db, updated, "cancelled", token)
        google_calendar.enqueue(db, booking_id)
        return pack(db, updated)


@app.get("/api/training/trainer/schedule", dependencies=[Depends(trainer)])
def schedule(first: date, last: date):
    today = now().astimezone(ZONE).date()
    if not today - timedelta(days=90) <= first <= last <= today + timedelta(days=HORIZON) or (last-first).days > 13:
        raise HTTPException(422, "Choose up to 14 days within the trainer schedule.")
    start, end = local_midnight(first), local_midnight(last + timedelta(days=1))
    with database() as db:
        bookings = db.execute("SELECT * FROM bookings WHERE starts < ? AND ends > ? ORDER BY starts", (end, start))
        blocks = db.execute("SELECT * FROM blocks WHERE starts < ? AND ends > ? ORDER BY starts", (end, start))
        return {"bookings": [pack(db, row, staff=True) for row in bookings],
                "blocks": [{"id": row["id"], "start": iso(row["starts"]), "end": iso(row["ends"]),
                            "label": row["label"]} for row in blocks]}


@app.post("/api/training/trainer/blocks", status_code=201, dependencies=[Depends(trainer)])
def block(body: BlockTime):
    start, end = timestamp(body.start), timestamp(body.end)
    current = now()
    close = local_midnight(current.astimezone(ZONE).date() + timedelta(days=HORIZON + 1))
    if not current.timestamp() < start < end <= close:
        raise HTTPException(422, "Choose an upcoming break within the next 30 days.")
    with database(write=True) as db:
        if busy(db, start, end):
            raise HTTPException(409, "This time overlaps a session or existing block.")
        block_id = random_id()
        db.execute("INSERT INTO blocks VALUES (?,?,?,?)", (block_id, start, end, body.label))
        return {"id": block_id}


@app.delete("/api/training/trainer/blocks/{block_id}", dependencies=[Depends(trainer)])
def release(block_id: Id):
    with database(write=True) as db:
        if not db.execute("DELETE FROM blocks WHERE id=?", (block_id,)).rowcount:
            raise HTTPException(404, "Blocked time not found.")
    return {"released": True}


@app.get("/api/training/health")
def health():
    with database() as db:
        db.execute("SELECT 1 FROM services").fetchone()
    return {"status": "ok"}


chat.attach(app)
app.mount("/assets", StaticFiles(directory=WEBSITE / "assets"), name="brand-assets")
app.mount("/static", StaticFiles(directory=WEBSITE / "static"), name="training-assets")


@app.get("/")
def home():
    return FileResponse(WEBSITE / "index.html")


@app.get("/book")
def booking_page():
    return FileResponse(WEBSITE / "book.html")


@app.get("/manage")
def manage_page():
    return FileResponse(WEBSITE / "manage.html")


@app.get("/trainer")
def trainer_page():
    return FileResponse(WEBSITE / "trainer.html")


@app.get("/guides/{slug}")
def guide(slug: str):
    document = chat.DOCUMENTS.get(slug)
    if document is None:
        raise HTTPException(404, "Guide not found.")
    title = escape(document["title"])
    sections = "".join(
        f'<section id="section-{n}"><h2>{escape(heading)}</h2><p>{escape(body)}</p></section>'
        for n, (heading, body) in enumerate(chat.SECTIONS[slug], start=1)
    )
    version = escape(document["version"])
    return HTMLResponse(f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>{title} – Good Company</title>
<link rel="icon" href="/assets/mark.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/site.css"></head>
<body><header class="site-header"><div class="wrap header-row">
<a class="logo" href="/"><img src="/assets/mark.svg" alt="" width="34" height="34"><span>Good Company<small>Dog training in Berlin</small></span></a>
<nav aria-label="Main navigation"><a href="/#sessions">Sessions</a><a href="/manage">My booking</a><a class="button button-small" href="/book">Book a session</a></nav>
</div></header><main class="wrap page"><h1>{title}</h1><p class="muted">Version {version}</p>
<div class="guide-document">{sections}</div></main></body></html>""")
