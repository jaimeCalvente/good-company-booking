# Good Company booking

[![CI](https://github.com/jaimeCalvente/good-company-booking/actions/workflows/ci.yml/badge.svg)](https://github.com/jaimeCalvente/good-company-booking/actions/workflows/ci.yml)

![Booking page for an Everyday walks session: a free 10:00 slot on 2 December and the dog intake filled in](docs/screenshots/book-a-session.png)

A one-person dog-training business spends a surprising part of the week on messages. Is Thursday free? Can we move to Saturday? Did you get my dog's details? Good Company is a booking site for a small Berlin trainer (made up for this portfolio, like every name in it). Clients book a free time from their phone and can move or cancel it later through a private link. They get a confirmation and a reminder by email. The trainer has one diary with every session, each client's intake and any blocked time. Double bookings, travel time between home visits and the clock change are the server's job, not the trainer's.

## What it does

- Clients pick a session, a date and a start time. Sessions run Tuesday to Saturday, 09:00 to 17:00 Berlin time, with starts every 15 minutes up to 30 days ahead. In-person sessions reserve 15 extra minutes for travel, so the next slot is never back-to-back. Times are calculated in `Europe/Berlin` and stored as UTC, which keeps slots right across daylight-saving changes.
- The confirmation screen and email carry a private link. Until the session starts, the client can open it to see the booking, pick a new free time or cancel. If the new time collides with another booking, the original time stays in place.
- The trainer diary is behind a key. It lists sessions with intake details, email and reminder status, and calendar sync state. Blocking out time removes it from public availability straight away, and releasing it puts it back.
- Every booking, move and cancellation queues an email in the same transaction as the change. A background worker sends it and retries temporary SMTP failures up to eight times. If the reply was lost and the server can't tell whether a message went out, it doesn't send it again. Each booking gets one reminder 24 hours ahead, which follows the booking when it moves and is dropped when it's cancelled.
- Google Calendar sync is optional. With credentials set, availability also excludes the trainer's busy Google events, and each booking is mirrored to one private event that moves and disappears with it. Setup is in [docs/google-calendar.md](docs/google-calendar.md).
- An optional "Ask the training guide" panel answers from the published guides using a local Ollama model. Each answer is a verbatim excerpt that the server checks against the approved text and links to its section. It declines questions about prices, availability, health or private data and points back to the booking page.

| Moving a booking from the private link | Trainer diary with a blocked afternoon |
| --- | --- |
| ![Private booking page after moving Emma's walk to Thursday 3 December at 10:30, showing New time saved](docs/screenshots/manage-booking.png) | ![Trainer diary listing sessions with owner, dog, goal and reminder status, and a blocked team training afternoon](docs/screenshots/trainer-diary.png) |

<img src="docs/screenshots/mobile-booking.png" width="300" align="right" alt="Booking page on a phone with Puppy foundations, the calendar and 11:00 selected">

On a phone the form stacks into one column. A 39-second [walkthrough video](docs/screenshots/walkthrough.mp4) shows a booking, a move from the private link and the result in the trainer diary.

<br clear="right">

## Run it

With Docker:

```bash
docker compose up --build
```

- Site and booking: <http://127.0.0.1:8101/> (booking is at `/book`; private links open `/manage`)
- Trainer diary: <http://127.0.0.1:8101/trainer>, key **`good-company-demo`**
- Mailpit inbox with the confirmations and reminders: <http://127.0.0.1:8127/>

Both ports bind to 127.0.0.1. You can change them with `GC_PORT` and `GC_MAIL_UI_PORT`, and the trainer key with `GC_TRAINER_KEY` (see [.env.example](.env.example)). Data lives in Compose volumes and survives `docker compose down`.

Without Docker, install [uv](https://docs.astral.sh/uv/) and run from the repository root. It sets up Python 3.14 and the dependencies on first run:

```bash
uv run uvicorn app.main:app --port 8101
```

No environment variables are needed, and SQLite data goes to `./data`. Email goes to an SMTP server on `127.0.0.1:1025`. If nothing is listening there, messages stay queued and keep retrying, and booking still works. To read them, run Mailpit next to the app: `docker run --rm -p 127.0.0.1:1025:1025 -p 127.0.0.1:8025:8025 axllent/mailpit:v1.27.11`.

On the booking page, **Use sample details** fills in a client for you. Email addresses must end in `.test`.

### Training-guide assistant (optional)

Install [Ollama](https://ollama.com/), pull the two models and build the guide index:

```bash
ollama pull embeddinggemma:300m
ollama pull qwen3.5:4b
python -m app.chat                          # local run
docker compose exec app python -m app.chat  # Docker (Compose reaches the host's Ollama)
```

Run the index command again after editing a guide in `content/guides/` (and bump its version in `manifest.json`) or switching the embedding model. Until the index exists, or while Ollama is down, the panel says the guide is offline. Nothing else is affected.

## How it works

```mermaid
flowchart TD
  client([Client on phone]):::actor
  trainer([Trainer]):::actor

  subgraph app["One FastAPI process"]
    api["JSON API<br/>limits and validation"]:::svc
    guide["Guide assistant<br/>chat.py"]:::svc
    mailer["Mail worker<br/>mail.py"]:::svc
    sync["Calendar worker<br/>google_calendar.py"]:::svc
  end

  db[("SQLite<br/>bookings, outbox, sync")]:::store
  ollama["Ollama<br/>optional"]:::ext
  smtp[("Mailpit<br/>local SMTP")]:::ext
  gcal["Google Calendar<br/>optional"]:::ext

  client -->|"/api/training"| api
  trainer -->|"trainer key"| api
  api --> guide
  api <-->|"one write lock"| db
  db --> mailer
  db --> sync
  guide -.-> ollama
  mailer --> smtp
  sync --> gcal
  api -.->|"busy times"| gcal

  style app fill:#f7f6f1,stroke:#b9b4a3,color:#3a382f
  classDef actor fill:#e8efe9,stroke:#4f6f58,color:#1e2a22
  classDef svc fill:#eef1f6,stroke:#5a6b8c,color:#1f2633
  classDef store fill:#f5efe2,stroke:#9a7b3f,color:#2e2414
  classDef ext fill:#f3eef3,stroke:#86648a,color:#2b1f2c
```

The pages in `web/` are static HTML and ES modules that call the API on the same origin. `app/main.py` applies rate limits, an 8 KB body cap and validation, and `store.py` owns the SQLite schema. The two workers run in the same process and pick up their work from the database.

Every booking, move, cancellation and block runs in a SQLite `BEGIN IMMEDIATE` transaction that rechecks overlap, travel buffers included, before it writes. When two clients race for the same slot, one gets a 201 and the other a 409. Each change also carries a version number, so a stale tab can't overwrite a newer change.

A private link holds a random 256-bit token in the URL fragment, which never reaches request URLs or logs. The browser sends the token as a bearer header, and the database stores only its SHA-256 hash. Booking requests are idempotent on that token, so a double tap doesn't create two bookings.

Emails go through an outbox. The booking row and its messages commit together, and delivery happens later, outside the request:

```mermaid
stateDiagram-v2
  [*] --> pending: queued with the booking
  pending --> sending: worker claims it
  pending --> cancelled: reminder no longer needed
  sending --> sent: SMTP accepted
  sending --> pending: temporary failure, backoff
  sending --> failed: permanent error or 8th try
  sending --> unknown: reply lost, never resent

  classDef ok fill:#e8efe9,stroke:#4f6f58,color:#1e2a22
  classDef bad fill:#f6e9e6,stroke:#a35a4a,color:#331b16
  classDef wait fill:#f5efe2,stroke:#9a7b3f,color:#2e2414
  class sent ok
  class failed,unknown bad
  class pending,sending,cancelled wait
```

I made `unknown` a dead end on purpose. If the connection drops after the message was handed over, a retry risks a duplicate. Two confirmations for one booking worry a client more than a missing one, and the private link always shows the real state. SMTP is restricted to local hosts and recipients to `.test` addresses.

Google busy times are read before the write lock is taken, and event writes go through a durable queue with backoff, so a slow or failing Google API never blocks the booking database. The sequence is in [docs/google-calendar.md](docs/google-calendar.md#how-sync-works).

The guide assistant doesn't trust the model. The model only picks passages; the server checks each excerpt against the approved Markdown and its version before returning it with a link. Prices, availability and booking changes always come from application code, and conversations aren't stored.

Services, durations, buffers and prices are seeded from [content/catalog.json](content/catalog.json) at start-up. A booking keeps the name, price, duration and buffer it was made with.

## Tests

```bash
uv run ruff check .
uv run python -m unittest discover -s tests -v
```

There are 14 tests. They cover two clients competing for one slot, ownership checks, atomic reschedule and cancel, travel buffers across services and blocks, and outbox retries including the no-resend rule for ambiguous sends. Reminders are tested for timing, rescheduling and suppression on cancel. Others check migration of older databases, request-rate and size limits, and citation checking and offline behaviour in the guide assistant. The Google Calendar adapter runs against a simulated API: busy periods, a lost insert response, event identity across a move, recovery after an outage, and no Google calls while the database write lock is held. None of the tests need a network, an SMTP server, Ollama or a Google account. CI also builds the Docker image.

## Limits

- One trainer, one calendar and opening hours fixed in code. There are no payments.
- Email only reaches a local Mailpit inbox. Real delivery would need an SMTP provider and removing the `.test` and local-host restrictions.
- Google Calendar sync is tested against a simulated API. A live run needs your own Google Cloud project, OAuth client and refresh token ([setup](docs/google-calendar.md)). An event added in Google between the availability check and the booking can still overlap, because Google has no atomic reserve.
- The guide assistant needs a local Ollama with both models pulled, and its answers are only as good as the model.
- The trainer diary uses one shared key, and rate limits are held in memory per process. Behind a reverse proxy, enable forwarded headers so the limits apply per visitor.

## Licence

Proprietary, all rights reserved. Use requires a written licence agreement ([LICENSE](LICENSE)).

The stock photograph is used under the Unsplash License ([credit and terms](web/assets/CREDITS.md)).

[Third-party licence audit](docs/third-party-licences.md)
