# Gatherly - Event RSVP App

A full-stack Event RSVP web application built with **FastAPI**, **SQLite**, and a responsive vanilla **HTML/CSS/JS** frontend.

## Features

- **Event CRUD:** Create, view, edit, and delete events (`title`, `description`, `date_time`, `location`, `capacity`).
- **RSVP Flow:** Visitors can submit `yes` or `no` RSVPs with their name and email, or update an existing response by resubmitting with the same email.
- **Capacity Enforcement:** Tracks live `yes` RSVPs vs. capacity, displays **"Event full"** when capacity is reached, and enforces capacity transactionally (`BEGIN IMMEDIATE` + WAL mode) with `409 Conflict` for new `yes` RSVPs while still allowing `no` RSVPs and updates from existing `yes` attendees.
- **Privacy & Validation:** Masks attendee emails in public guest lists (`m***n@example.com`), rejects malformed emails, enforces strict `YYYY-MM-DDTHH:MM` dates, rejects boolean capacity values, and requires confirmation before deleting events or RSVPs.

## Prerequisites

- **Python 3.11+** (tested on Python 3.14)
- `pip` (or `venv`)

## Installation

1. Navigate into the application directory:
   ```bash
   cd event-rsvp
   ```

2. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
   *(On Windows PowerShell: `.venv\Scripts\Activate.ps1`)*

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Environment Variables

All environment variables are optional; sensible local defaults are used when unset. See [`.env.example`](.env.example).

| Variable | Default | Description |
|---|---|---|
| `EVENT_RSVP_DB_PATH` | `./events.db` | Path to the SQLite database file (absolute or relative to `event-rsvp/`). |
| `EVENT_RSVP_SEED_DEMO` | `true` | Seeds 3 sample events and starter RSVPs once when initializing a fresh database. Set to `false` for a blank database. |

Example override:
```bash
EVENT_RSVP_DB_PATH=/tmp/rsvp-dev.db EVENT_RSVP_SEED_DEMO=false uvicorn main:app --reload --port 8000
```

## Running Locally

Start the development server from inside `event-rsvp/`:
```bash
uvicorn main:app --reload --port 8000
```

Then open:
- **Web UI:** http://127.0.0.1:8000/
- **Interactive API Docs (Swagger):** http://127.0.0.1:8000/docs

## Running Tests

Run the automated test suite (13 tests covering CRUD, validation, privacy masking, capacity rules, and concurrent RSVP race conditions):
```bash
pytest -v
```

## Project Structure

```text
event-rsvp/
├── main.py              # FastAPI backend, SQLite persistence, validation, and REST API
├── test_main.py         # Automated pytest suite (13 tests)
├── requirements.txt     # Python dependencies
├── .env.example         # Optional environment variable template
├── README.md            # Setup, env, and usage instructions
└── static/
    ├── index.html       # Single-page UI markup
    ├── styles.css       # Responsive styling
    └── app.js           # Client routing, validation, modals, and live capacity UI
```

## API Endpoints

- `GET /api/health` - Health check
- `GET /api/events` - List all events with live `yes_count`, `no_count`, `spots_remaining`, and `is_full`
- `POST /api/events` - Create a new event (`201 Created`)
- `GET /api/events/{event_id}` - Get event details and public guest list (emails masked)
- `PUT /api/events/{event_id}` - Update an event (blocks lowering capacity below confirmed `yes` count)
- `DELETE /api/events/{event_id}` - Delete an event and cascade-delete its RSVPs
- `POST /api/events/{event_id}/rsvps` - Submit or update an RSVP (`409 Conflict` if full for new `yes`)
- `DELETE /api/events/{event_id}/rsvps/{rsvp_id}` - Remove an RSVP
