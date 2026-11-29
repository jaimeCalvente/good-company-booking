# Connect the trainer's Google Calendar

Google Calendar sync is optional. Without it, the app runs on SQLite and the local Mailpit inbox alone. With it, public availability also excludes the trainer's busy Google events, and each booking is mirrored as one private event on a dedicated calendar.

## How sync works

```mermaid
sequenceDiagram
  autonumber
  actor C as Client
  participant A as Booking API
  participant G as Google Calendar
  participant D as SQLite
  participant W as Sync worker

  C->>A: POST /bookings
  A->>G: Read busy periods
  alt Google unreachable
    A-->>C: 503, try again shortly
  else Busy periods returned
    A->>D: BEGIN IMMEDIATE
    Note over A,D: Recheck local and Google overlap,<br/>insert booking and sync row
    A-->>C: 201 with private link
  end

  loop Until the event matches the booking
    W->>D: Next booking with a newer version
    W->>G: Insert, move or delete the event
    alt Google call fails
      W->>D: Retry later, backoff up to 5 min
    else Event written
      W->>D: Record synced version
    end
  end
```

The Google read happens before the SQLite write lock is taken, and the worker's Google calls happen outside any transaction. The worker always pushes the booking's full current state and records the version it pushed. If the booking changed in the meantime it is picked up again, so an older move can never overwrite a newer cancellation. A move follows the same path as a new booking. A cancellation skips the Google read and only queues the delete.

## Prepare a Google account and calendar

1. Use an approved Google account that owns a separate secondary calendar set to Europe/Berlin. Don't point the app at a personal primary calendar.
2. In the account's Google Cloud project, enable the Google Calendar API and configure the OAuth consent screen.
3. Create OAuth client credentials and grant offline access with the scope `https://www.googleapis.com/auth/calendar.events.owned`. You can use your own OAuth flow or the [OAuth Playground](https://developers.google.com/oauthplayground/) with your client credentials and the matching authorized redirect URI. What you need at the end is the refresh token.
4. Copy the calendar ID from the calendar's settings, under **Integrate calendar**.

Google documents [offline access and refresh tokens](https://developers.google.com/identity/protocols/oauth2/web-server#offline) and the [Calendar scopes](https://developers.google.com/workspace/calendar/api/auth).

## Configure the app

Set all four variables in an untracked env file or the launch environment. The app refuses to start if only some of them are set. Keep the refresh token and client secret private.

```dotenv
GC_GOOGLE_CALENDAR_ID=
GC_GOOGLE_CLIENT_ID=
GC_GOOGLE_CLIENT_SECRET=
GC_GOOGLE_REFRESH_TOKEN=
```

```bash
docker compose --env-file path/to/private.env -p good-company-google up -d --build
```

This uses a separate Compose project. If the plain setup is already running, override `GC_PORT` and `GC_MAIL_UI_PORT` as well.

Once a database is bound to a calendar, it expects the same calendar ID on every restart. Use a fresh data volume when switching to a different calendar. Refresh tokens issued while an external consent screen is in Testing can expire after seven days; replace the credential and recreate the app container.

## Check the integration

1. Add a busy Google event inside a working day (Tuesday to Saturday, 09:00 to 17:00 Berlin time). The public slots drop that period, including any travel buffer that would overlap it. A slot picked before the event appeared is rejected on submit.
2. Make a test booking. Refresh the trainer diary after a few seconds and look for **Google Calendar synced**. Google Calendar shows one private event covering the session and its travel buffer. The event has no intake details, email address or management link.
3. Reschedule from the private link and check that the same event moves. Cancel, and the event is removed. Change bookings through the booking pages, not in Google Calendar.
4. If sync stays pending, read the logs with `docker compose -p good-company-google logs app`, fix the connection or credentials, and refresh the diary.

## When Google is unavailable

- New bookings and moves return a temporary error if Google availability can't be read, so the app never books blind.
- A cancellation commits locally during an outage and reaches Google once access returns.
- The worker retries the latest version of each booking, backing off to at most five minutes.
- An event created in Google between the availability check and the booking can still overlap, because Google Calendar has no atomic reserve. The diary shows each booking's sync state, so a clash is at least visible.

The test suite covers the integration against a simulated Calendar API: busy periods, a lost insert response, event identity across a move, and cancellation recovery after an outage. CI never calls a live Google account.
