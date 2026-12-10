from __future__ import annotations

import os
import re
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import asynccontextmanager, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

BASE_DIR = Path(__file__).resolve().parent
DB_PATH: Path | None = None
STATIC_DIR = BASE_DIR / "static"

EMAIL_REGEX = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
)
DATETIME_REGEX = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?$"
)

_INIT_LOCK = threading.Lock()
_INITIALIZED_DBS: set[Path] = set()


def get_db_path() -> Path:
    """Resolve the SQLite database path from module override or environment."""
    if DB_PATH is not None:
        return Path(DB_PATH).resolve()
    env_path = os.getenv("EVENT_RSVP_DB_PATH", "").strip()
    if env_path:
        path = Path(env_path)
        if not path.is_absolute():
            path = BASE_DIR / path
        return path.resolve()
    return (BASE_DIR / "events.db").resolve()


def should_seed_demo() -> bool:
    """Return whether demo events/RSVPs should be seeded on a fresh database."""
    raw = os.getenv("EVENT_RSVP_SEED_DEMO", "true").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def mask_email(email: str) -> str:
    """Mask an email address for public guest lists (e.g., m***n@example.com)."""
    local, sep, domain = email.partition("@")
    if not sep or not domain:
        return "***"
    if len(local) <= 1:
        masked_local = "*"
    elif len(local) == 2:
        masked_local = f"{local[0]}*"
    else:
        masked_local = f"{local[0]}***{local[-1]}"
    return f"{masked_local}@{domain}"


def utc_now_iso() -> str:
    """Return the current UTC timestamp as an ISO-8601 string."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def _connect(db_path: Path) -> sqlite3.Connection:
    """Open a configured SQLite connection with WAL mode and busy timeout."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    """Yield an initialized SQLite connection."""
    db_path = get_db_path()
    if db_path not in _INITIALIZED_DBS or not db_path.exists():
        init_db(db_path)
    conn = _connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    """Initialize SQLite schema and optionally seed sample events once."""
    target = (db_path or get_db_path()).resolve()
    with _INIT_LOCK:
        conn = _connect(target)
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    date_time TEXT NOT NULL,
                    location TEXT NOT NULL,
                    capacity INTEGER NOT NULL CHECK(capacity >= 1),
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS rsvps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('yes', 'no')),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(event_id, email)
                );
                """)

            seeded = conn.execute(
                "SELECT value FROM meta WHERE key = 'seeded'"
            ).fetchone()
            if not seeded and should_seed_demo():
                now = utc_now_iso()
                sample_events = [
                    (
                        "Design Systems Workshop",
                        "Hands-on session covering design tokens, accessible component patterns, and cross-team collaboration.",
                        "2026-12-18T17:30",
                        "Studio Loft B, Downtown",
                        3,
                        now,
                    ),
                    (
                        "Local AI & FastAPI Meetup",
                        "Lightning talks and live demos on building fast, local-first AI tools with Python and SQLite.",
                        "2026-12-22T18:30",
                        "Founders Hub, 4th Floor",
                        25,
                        now,
                    ),
                    (
                        "Weekend Coffee & Code",
                        "Casual Saturday morning coworking, coffee tastings, and side-project show-and-tell.",
                        "2026-12-26T10:00",
                        "Roastery Commons",
                        12,
                        now,
                    ),
                ]
                conn.executemany(
                    """
                    INSERT INTO events (title, description, date_time, location, capacity, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    sample_events,
                )
                events_rows = conn.execute(
                    "SELECT id, title FROM events ORDER BY id ASC"
                ).fetchall()
                event_ids = {row["title"]: row["id"] for row in events_rows}

                sample_rsvps = []
                if "Design Systems Workshop" in event_ids:
                    eid = event_ids["Design Systems Workshop"]
                    sample_rsvps.extend(
                        [
                            (eid, "Maya Lin", "maya.lin@example.com", "yes", now, now),
                            (
                                eid,
                                "Liam Patel",
                                "liam.patel@example.com",
                                "yes",
                                now,
                                now,
                            ),
                            (
                                eid,
                                "Sofia Reyes",
                                "sofia.reyes@example.com",
                                "yes",
                                now,
                                now,
                            ),
                        ]
                    )
                if "Local AI & FastAPI Meetup" in event_ids:
                    eid = event_ids["Local AI & FastAPI Meetup"]
                    sample_rsvps.extend(
                        [
                            (eid, "Noah Kim", "noah.kim@example.com", "yes", now, now),
                            (
                                eid,
                                "Elena Novak",
                                "elena.novak@example.com",
                                "no",
                                now,
                                now,
                            ),
                        ]
                    )

                if sample_rsvps:
                    conn.executemany(
                        """
                        INSERT INTO rsvps (event_id, name, email, status, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        sample_rsvps,
                    )

                conn.execute("INSERT INTO meta (key, value) VALUES ('seeded', '1')")
                conn.commit()
            _INITIALIZED_DBS.add(target)
        finally:
            conn.close()


def _clean_required_text(value: str, field_label: str, max_length: int) -> str:
    """Validate and trim a non-empty text field."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_label} is required.")
    if len(cleaned) > max_length:
        raise ValueError(f"{field_label} must be {max_length} characters or fewer.")
    return cleaned


class EventPayload(BaseModel):
    """Shared validation model for creating and updating events."""

    title: str = Field(..., description="Event title")
    description: str = Field(..., description="Event description")
    date_time: str = Field(..., description="Event date and time")
    location: str = Field(..., description="Event location")
    capacity: int = Field(..., description="Maximum number of 'yes' RSVPs")

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        return _clean_required_text(value, "Title", 140)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        return _clean_required_text(value, "Description", 2000)

    @field_validator("date_time")
    @classmethod
    def validate_date_time(cls, value: str) -> str:
        cleaned = _clean_required_text(value, "Date & time", 64)
        if not DATETIME_REGEX.match(cleaned):
            raise ValueError(
                "Please provide a valid date and time in YYYY-MM-DDTHH:MM format."
            )
        try:
            datetime.fromisoformat(cleaned)
        except ValueError as exc:
            raise ValueError("Please provide a valid calendar date and time.") from exc
        return cleaned

    @field_validator("location")
    @classmethod
    def validate_location(cls, value: str) -> str:
        return _clean_required_text(value, "Location", 200)

    @field_validator("capacity", mode="before")
    @classmethod
    def reject_boolean_capacity(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("Capacity must be a whole number.")  # noqa: TRY004
        return value

    @field_validator("capacity")
    @classmethod
    def validate_capacity(cls, value: int) -> int:
        if value < 1:
            raise ValueError("Capacity must be at least 1.")
        if value > 100000:
            raise ValueError("Capacity cannot exceed 100,000.")
        return value


class RSVPPayload(BaseModel):
    """Validation model for submitting or updating an RSVP."""

    name: str = Field(..., description="Attendee name")
    email: str = Field(..., description="Attendee email")
    status: Literal["yes", "no"] = Field(..., description="RSVP response")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _clean_required_text(value, "Name", 120)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not cleaned:
            raise ValueError("Email is required.")
        if len(cleaned) > 254 or ".." in cleaned or not EMAIL_REGEX.match(cleaned):
            raise ValueError("Please enter a valid email address.")
        local, _, domain = cleaned.partition("@")
        if local.startswith(".") or local.endswith("."):
            raise ValueError("Please enter a valid email address.")
        domain_labels = domain.split(".")
        if len(domain_labels[-1]) < 2 or any(
            not lbl or lbl.startswith("-") or lbl.endswith("-") for lbl in domain_labels
        ):
            raise ValueError("Please enter a valid email address.")
        return cleaned


class RSVPOut(BaseModel):
    id: int
    event_id: int
    name: str
    email: str
    status: Literal["yes", "no"]
    created_at: str
    updated_at: str


class EventSummary(BaseModel):
    id: int
    title: str
    description: str
    date_time: str
    location: str
    capacity: int
    created_at: str
    yes_count: int
    no_count: int
    spots_remaining: int
    is_full: bool


class EventDetail(EventSummary):
    rsvps: list[RSVPOut]


class RSVPActionResponse(BaseModel):
    message: str
    rsvp: RSVPOut
    event: EventDetail


def _row_to_event_summary(row: sqlite3.Row) -> EventSummary:
    """Convert an event row with aggregated RSVP counts into EventSummary."""
    yes_count = int(row["yes_count"] or 0)
    no_count = int(row["no_count"] or 0)
    capacity = int(row["capacity"])
    spots_remaining = max(0, capacity - yes_count)
    return EventSummary(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        date_time=row["date_time"],
        location=row["location"],
        capacity=capacity,
        created_at=row["created_at"],
        yes_count=yes_count,
        no_count=no_count,
        spots_remaining=spots_remaining,
        is_full=yes_count >= capacity,
    )


def _fetch_event_summary(
    conn: sqlite3.Connection, event_id: int
) -> EventSummary | None:
    row = conn.execute(
        """
        SELECT
            e.*,
            COALESCE(SUM(CASE WHEN r.status = 'yes' THEN 1 ELSE 0 END), 0) AS yes_count,
            COALESCE(SUM(CASE WHEN r.status = 'no' THEN 1 ELSE 0 END), 0) AS no_count
        FROM events e
        LEFT JOIN rsvps r ON r.event_id = e.id
        WHERE e.id = ?
        GROUP BY e.id
        """,
        (event_id,),
    ).fetchone()
    if row is None:
        return None
    return _row_to_event_summary(row)


def _fetch_event_detail(conn: sqlite3.Connection, event_id: int) -> EventDetail | None:
    summary = _fetch_event_summary(conn, event_id)
    if summary is None:
        return None
    rsvp_rows = conn.execute(
        """
        SELECT id, event_id, name, email, status, created_at, updated_at
        FROM rsvps
        WHERE event_id = ?
        ORDER BY updated_at DESC, id DESC
        """,
        (event_id,),
    ).fetchall()
    rsvps = [
        RSVPOut(
            id=r["id"],
            event_id=r["event_id"],
            name=r["name"],
            email=mask_email(r["email"]),
            status=r["status"],
            created_at=r["created_at"],
            updated_at=r["updated_at"],
        )
        for r in rsvp_rows
    ]
    return EventDetail(**summary.model_dump(), rsvps=rsvps)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Event RSVP API", version="1.0.0", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return user-friendly validation errors keyed by field name."""
    field_errors: dict[str, str] = {}
    messages: list[str] = []

    for err in exc.errors():
        loc = [str(part) for part in err.get("loc", []) if part != "body"]
        field_name = loc[-1] if loc else "form"
        raw_msg = err.get("msg", "Invalid input.")
        if raw_msg.startswith("Value error, "):
            friendly_msg = raw_msg[len("Value error, ") :]
        elif err.get("type") == "int_parsing":
            friendly_msg = f"{field_name.capitalize()} must be a whole number."
        elif err.get("type") == "missing":
            friendly_msg = f"{field_name.replace('_', ' ').capitalize()} is required."
        elif err.get("type") == "literal_error":
            friendly_msg = "Please choose either 'yes' or 'no'."
        else:
            friendly_msg = raw_msg

        if field_name not in field_errors:
            field_errors[field_name] = friendly_msg
        if friendly_msg not in messages:
            messages.append(friendly_msg)

    return JSONResponse(
        status_code=422,
        content={
            "detail": " ".join(messages) if messages else "Please check your input.",
            "errors": field_errors,
        },
    )


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
async def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/events", response_model=list[EventSummary])
def list_events() -> list[EventSummary]:
    with get_db() as conn:
        rows = conn.execute("""
            SELECT
                e.*,
                COALESCE(SUM(CASE WHEN r.status = 'yes' THEN 1 ELSE 0 END), 0) AS yes_count,
                COALESCE(SUM(CASE WHEN r.status = 'no' THEN 1 ELSE 0 END), 0) AS no_count
            FROM events e
            LEFT JOIN rsvps r ON r.event_id = e.id
            GROUP BY e.id
            ORDER BY e.date_time ASC, e.id DESC
            """).fetchall()
        return [_row_to_event_summary(row) for row in rows]


@app.post(
    "/api/events",
    response_model=EventSummary,
    status_code=status.HTTP_201_CREATED,
)
def create_event(payload: EventPayload) -> EventSummary:
    now = utc_now_iso()
    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO events (title, description, date_time, location, capacity, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload.title,
                payload.description,
                payload.date_time,
                payload.location,
                payload.capacity,
                now,
            ),
        )
        conn.commit()
        summary = _fetch_event_summary(conn, cursor.lastrowid)
        if summary is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to load newly created event.",
            )
        return summary


@app.get("/api/events/{event_id}", response_model=EventDetail)
def get_event(event_id: int) -> EventDetail:
    with get_db() as conn:
        detail = _fetch_event_detail(conn, event_id)
        if detail is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found.",
            )
        return detail


@app.put("/api/events/{event_id}", response_model=EventSummary)
def update_event(event_id: int, payload: EventPayload) -> EventSummary:
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        existing = _fetch_event_summary(conn, event_id)
        if existing is None:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found.",
            )

        if payload.capacity < existing.yes_count:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Capacity cannot be less than the {existing.yes_count} "
                    f"confirmed 'yes' RSVP(s)."
                ),
            )

        conn.execute(
            """
            UPDATE events
            SET title = ?, description = ?, date_time = ?, location = ?, capacity = ?
            WHERE id = ?
            """,
            (
                payload.title,
                payload.description,
                payload.date_time,
                payload.location,
                payload.capacity,
                event_id,
            ),
        )
        conn.commit()
        updated = _fetch_event_summary(conn, event_id)
        assert updated is not None
        return updated


@app.delete("/api/events/{event_id}")
def delete_event(event_id: int) -> dict[str, str]:
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found.",
            )
        return {"message": "Event deleted."}


@app.post("/api/events/{event_id}/rsvps", response_model=RSVPActionResponse)
def submit_rsvp(event_id: int, payload: RSVPPayload) -> RSVPActionResponse:
    now = utc_now_iso()
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        event_row = conn.execute(
            "SELECT id, capacity FROM events WHERE id = ?", (event_id,)
        ).fetchone()
        if event_row is None:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found.",
            )

        capacity = int(event_row["capacity"])
        existing_rsvp = conn.execute(
            "SELECT id, status FROM rsvps WHERE event_id = ? AND email = ?",
            (event_id, payload.email),
        ).fetchone()

        yes_count_row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM rsvps WHERE event_id = ? AND status = 'yes'",
            (event_id,),
        ).fetchone()
        yes_count = int(yes_count_row["cnt"])

        already_yes = existing_rsvp is not None and existing_rsvp["status"] == "yes"
        if payload.status == "yes" and not already_yes and yes_count >= capacity:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Event full. No spots remaining for 'yes' RSVPs.",
            )

        if existing_rsvp is not None:
            conn.execute(
                """
                UPDATE rsvps
                SET name = ?, status = ?, updated_at = ?
                WHERE id = ?
                """,
                (payload.name, payload.status, now, existing_rsvp["id"]),
            )
            rsvp_id = int(existing_rsvp["id"])
            action_msg = "Your RSVP has been updated."
        else:
            cursor = conn.execute(
                """
                INSERT INTO rsvps (event_id, name, email, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (event_id, payload.name, payload.email, payload.status, now, now),
            )
            rsvp_id = int(cursor.lastrowid)
            action_msg = "Your RSVP has been recorded."

        conn.commit()
        rsvp_row = conn.execute(
            """
            SELECT id, event_id, name, email, status, created_at, updated_at
            FROM rsvps
            WHERE id = ?
            """,
            (rsvp_id,),
        ).fetchone()
        detail = _fetch_event_detail(conn, event_id)
        assert rsvp_row is not None and detail is not None
        return RSVPActionResponse(
            message=action_msg,
            rsvp=RSVPOut(**dict(rsvp_row)),
            event=detail,
        )


@app.delete("/api/events/{event_id}/rsvps/{rsvp_id}")
def delete_rsvp(event_id: int, rsvp_id: int) -> dict[str, str]:
    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM rsvps WHERE id = ? AND event_id = ?",
            (rsvp_id, event_id),
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="RSVP not found.",
            )
        return {"message": "RSVP removed."}
