
"""
DiaCare shared database layer.

Local development:
    SQLite file at database/diacare.db (automatic).

Render / production:
    Set DATABASE_URL to a Postgres URL so the Streamlit app,
    reminder worker and PWA server share one database.

Dates are stored as ISO text (YYYY-MM-DD), times as HH:MM.
No images and no raw prescription text are stored.
"""

import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import (
    Column, Float, ForeignKey, Integer, MetaData, String, Table, Text,
    UniqueConstraint, create_engine, delete, event, insert, select, update,
)
from sqlalchemy.exc import IntegrityError


ROOT = Path(__file__).resolve().parent.parent


def _database_url():
    url = os.getenv("DATABASE_URL", "").strip()

    if not url:
        return f"sqlite:///{(ROOT / 'database' / 'diacare.db').as_posix()}"

    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://"):]

    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://"):]

    return url


metadata = MetaData()


# ---------------------------------------------------------------- settings

settings = Table(
    "settings", metadata,
    Column("key", String(80), primary_key=True),
    Column("value", Text),
)


# ---------------------------------------------------------------- medicines

medicines = Table(
    "medicines", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("match_key", String(300), nullable=False, unique=True),
    Column("name", String(200), nullable=False),
    Column("dosage", String(200)),
    Column("frequency_text", String(200)),
    Column("meal_instruction", String(200)),
    Column("duration_days", Integer),
    Column("start_date", String(10)),
    Column("end_date", String(10)),
    Column("notes", Text),
    Column("active", Integer, nullable=False, default=1),
    Column("created_at", String(30)),
)


medicine_times = Table(
    "medicine_times", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("medicine_id", Integer, ForeignKey("medicines.id"), nullable=False),
    Column("time_hhmm", String(5), nullable=False),
    UniqueConstraint("medicine_id", "time_hhmm", name="uq_med_time"),
)


# ---------------------------------------------------------------- reminders

# One row per (reminder, day, channel).
# The UNIQUE constraint prevents duplicate notifications.

reminder_log = Table(
    "reminder_log", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("kind", String(10), nullable=False),
    Column("ref_id", Integer, nullable=False),
    Column("slot", String(5), nullable=False),
    Column("due_date", String(10), nullable=False),
    Column("channel", String(10), nullable=False),
    Column("status", String(10), nullable=False),
    Column("attempts", Integer, nullable=False, default=1),
    Column("updated_at", String(30)),
    UniqueConstraint(
        "kind", "ref_id", "slot", "due_date", "channel",
        name="uq_reminder"
    ),
)


dose_log = Table(
    "dose_log", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("medicine_id", Integer, nullable=False),
    Column("slot", String(5), nullable=False),
    Column("due_date", String(10), nullable=False),
    Column("taken_at", String(30)),
    UniqueConstraint(
        "medicine_id", "slot", "due_date",
        name="uq_dose"
    ),
)


# ---------------------------------------------------------------- push subscriptions

push_subscriptions = Table(
    "push_subscriptions", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("endpoint", String(700), nullable=False, unique=True),
    Column("p256dh", String(200), nullable=False),
    Column("auth", String(100), nullable=False),
    Column("created_at", String(30)),
)


# ---------------------------------------------------------------- appointments

appointments = Table(
    "appointments", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("label", String(60), nullable=False, unique=True),
    Column("due_date", String(10), nullable=False),
    Column("due_time", String(5), nullable=False),
    Column("source", String(20), nullable=False),
    Column("active", Integer, nullable=False, default=1),
    Column("created_at", String(30)),
)


# ---------------------------------------------------------------- nutrition history

nutrition_history = Table(
    "nutrition_history", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("created_at", String(30)),
    Column("foods", Text),
    Column("calories", Float),
    Column("protein", Float),
    Column("carbs", Float),
    Column("fat", Float),
    Column("fibre", Float),
    Column("gl_known", Float),
)


# ---------------------------------------------------------------- retina history

retina_history = Table(
    "retina_history", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("created_at", String(30)),
    Column("eye", String(10)),
    Column("grade", Integer),
    Column("confidence", Float),
)


# ---------------------------------------------------------------- glucose history

glucose_history = Table(
    "glucose_history",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("reading_date", String(10), nullable=False),
    Column("value", Float, nullable=False),
    Column("reading_type", String(20), nullable=False),
    Column("unit", String(10), default="mg/dL"),
    Column("created_at", String(30)),
)


# ---------------------------------------------------------------- activity log

activity_log = Table(
    "activity_log", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("created_at", String(30)),
    Column("kind", String(40)),
    Column("detail", String(200)),
    Column("minutes", Integer),
)


# ---------------------------------------------------------------- engine

_engine = None
_initialised = False


DEFAULT_SETTINGS = {
    "timezone": "Asia/Kolkata",
    "patient_name": "",
    "patient_email": "",
    "nominee_enabled": "0",
    "nominee_name": "",
    "nominee_email": "",
    "nominee_mode": "every_dose",
    "t_morning": "08:00",
    "t_afternoon": "13:30",
    "t_evening": "17:30",
    "t_night": "21:30",
}


def get_engine():
    global _engine

    if _engine is None:
        url = _database_url()
        kwargs = {"pool_pre_ping": True}

        if url.startswith("sqlite"):
            kwargs["connect_args"] = {"timeout": 30}

        _engine = create_engine(url, **kwargs)

        if url.startswith("sqlite"):

            @event.listens_for(_engine, "connect")
            def _pragmas(dbapi_conn, _):
                cur = dbapi_conn.cursor()
                cur.execute("PRAGMA journal_mode=WAL")
                cur.execute("PRAGMA busy_timeout=30000")
                cur.close()

    return _engine


def init_db():
    global _initialised

    if _initialised:
        return

    get_engine()
    metadata.create_all(_engine)
    _initialised = True


def reset_engine_for_tests():
    """Test helper: forget the engine so DATABASE_URL is re-read."""
    global _engine, _initialised

    if _engine is not None:
        _engine.dispose()

    _engine, _initialised = None, False


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _norm(text):
    return " ".join(str(text or "").lower().split())


# ---------------------------------------------------------------- settings

def get_setting(key, default=None):
    init_db()

    with get_engine().connect() as conn:
        row = conn.execute(
            select(settings.c.value).where(settings.c.key == key)
        ).first()

    if row is not None and row[0] is not None:
        return row[0]

    return DEFAULT_SETTINGS.get(key, default) if default is None else default


def get_all_settings():
    init_db()

    with get_engine().connect() as conn:
        stored = dict(
            conn.execute(select(settings.c.key, settings.c.value)).all()
        )

    merged = dict(DEFAULT_SETTINGS)
    merged.update({k: v for k, v in stored.items() if v is not None})

    return merged


def set_settings(values: dict):
    init_db()

    with get_engine().begin() as conn:
        for key, value in values.items():
            exists = conn.execute(
                select(settings.c.key).where(settings.c.key == key)
            ).first()

            if exists:
                conn.execute(
                    update(settings)
                    .where(settings.c.key == key)
                    .values(value=str(value))
                )
            else:
                conn.execute(
                    insert(settings).values(key=key, value=str(value))
                )


# ---------------------------------------------------------------- medicines

def save_schedule(rows):
    """
    Save confirmed medicines in ONE transaction.

    A medicine with the same name + dosage is updated, never duplicated.
    Past reminder_log rows are kept.
    """
    init_db()

    created = updated_count = 0

    with get_engine().begin() as conn:
        for r in rows:
            key = f"{_norm(r['name'])}|{_norm(r.get('dosage'))}"

            values = dict(
                name=r["name"].strip(),
                dosage=(r.get("dosage") or "").strip(),
                frequency_text=(r.get("frequency_text") or "").strip(),
                meal_instruction=(r.get("meal_instruction") or "").strip(),
                duration_days=r.get("duration_days"),
                start_date=r.get("start_date") or None,
                end_date=r.get("end_date") or None,
                notes=(r.get("notes") or "").strip(),
                active=1,
            )

            existing = conn.execute(
                select(medicines.c.id).where(medicines.c.match_key == key)
            ).first()

            if existing:
                mid = existing[0]
                conn.execute(
                    update(medicines)
                    .where(medicines.c.id == mid)
                    .values(**values)
                )
                updated_count += 1
            else:
                res = conn.execute(
                    insert(medicines).values(
                        match_key=key,
                        created_at=_now(),
                        **values
                    )
                )
                mid = res.inserted_primary_key[0]
                created += 1

            current = {
                t for (t,) in conn.execute(
                    select(medicine_times.c.time_hhmm)
                    .where(medicine_times.c.medicine_id == mid)
                )
            }

            wanted = set(r["times"])

            for t in current - wanted:
                conn.execute(
                    delete(medicine_times).where(
                        (medicine_times.c.medicine_id == mid)
                        & (medicine_times.c.time_hhmm == t)
                    )
                )

            for t in wanted - current:
                conn.execute(
                    insert(medicine_times).values(
                        medicine_id=mid,
                        time_hhmm=t
                    )
                )

    total_times = sum(len(set(r["times"])) for r in rows)

    return {
        "created": created,
        "updated": updated_count,
        "daily_reminders": total_times
    }


def list_medicines(active_only=True):
    init_db()

    q = select(medicines).order_by(medicines.c.name)

    if active_only:
        q = q.where(medicines.c.active == 1)

    with get_engine().connect() as conn:
        meds = [dict(r._mapping) for r in conn.execute(q)]

        for m in meds:
            m["times"] = sorted(
                t for (t,) in conn.execute(
                    select(medicine_times.c.time_hhmm)
                    .where(medicine_times.c.medicine_id == m["id"])
                )
            )

    return meds


def deactivate_medicine(medicine_id):
    init_db()

    with get_engine().begin() as conn:
        conn.execute(
            update(medicines)
            .where(medicines.c.id == medicine_id)
            .values(active=0)
        )


def med_in_date_range(med, day: date):
    start, end = med.get("start_date"), med.get("end_date")

    if start and day < date.fromisoformat(start):
        return False

    if end and day > date.fromisoformat(end):
        return False

    return True


def due_slots_for_day(day: date):
    """All (medicine, HH:MM) pairs scheduled for a given day."""
    out = []

    for med in list_medicines():
        if med_in_date_range(med, day):
            for t in med["times"]:
                out.append((med, t))

    return sorted(out, key=lambda x: x[1])


# ---------------------------------------------------------------- dose / log

def mark_dose_taken(medicine_id, slot, due_date):
    init_db()

    try:
        with get_engine().begin() as conn:
            conn.execute(
                insert(dose_log).values(
                    medicine_id=medicine_id,
                    slot=slot,
                    due_date=due_date,
                    taken_at=_now()
                )
            )

        return True

    except IntegrityError:
        return False


def is_dose_taken(medicine_id, slot, due_date):
    init_db()

    with get_engine().connect() as conn:
        return conn.execute(
            select(dose_log.c.id).where(
                (dose_log.c.medicine_id == medicine_id)
                & (dose_log.c.slot == slot)
                & (dose_log.c.due_date == due_date)
            )
        ).first() is not None


def adherence_summary(today: date, now_hhmm: str, days=7):
    """
    Taken vs scheduled doses over the last `days` days.
    Returns None if nothing was scheduled.
    """
    init_db()

    expected = taken = 0
    meds = list_medicines()

    with get_engine().connect() as conn:
        for offset in range(days):
            day = today - timedelta(days=offset)

            for med in meds:
                created = (med.get("created_at") or "")[:10]

                if created and day < date.fromisoformat(created):
                    continue

                if not med_in_date_range(med, day):
                    continue

                for t in med["times"]:
                    if day == today and t > now_hhmm:
                        continue

                    expected += 1

                    hit = conn.execute(
                        select(dose_log.c.id).where(
                            (dose_log.c.medicine_id == med["id"])
                            & (dose_log.c.slot == t)
                            & (dose_log.c.due_date == day.isoformat())
                        )
                    ).first()

                    taken += 1 if hit else 0

    if expected == 0:
        return None

    return {
        "expected": expected,
        "taken": taken,
        "percent": round(100 * taken / expected)
    }


def claim_reminder(kind, ref_id, slot, due_date, channel, max_attempts=3):
    """
    Atomically claim the right to send one reminder.
    """
    init_db()

    key = (
        (reminder_log.c.kind == kind)
        & (reminder_log.c.ref_id == ref_id)
        & (reminder_log.c.slot == slot)
        & (reminder_log.c.due_date == due_date)
        & (reminder_log.c.channel == channel)
    )

    try:
        with get_engine().begin() as conn:
            row = conn.execute(
                select(reminder_log).where(key)
            ).first()

            if row is None:
                conn.execute(
                    insert(reminder_log).values(
                        kind=kind,
                        ref_id=ref_id,
                        slot=slot,
                        due_date=due_date,
                        channel=channel,
                        status="pending",
                        attempts=1,
                        updated_at=_now()
                    )
                )
                return True

            row = row._mapping

            if row["status"] == "sent" or row["attempts"] >= max_attempts:
                return False

            if row["status"] == "pending":
                age = datetime.now(timezone.utc) - datetime.fromisoformat(
                    row["updated_at"]
                )

                if age < timedelta(minutes=10):
                    return False

            conn.execute(
                update(reminder_log)
                .where(key)
                .values(
                    status="pending",
                    attempts=row["attempts"] + 1,
                    updated_at=_now()
                )
            )

            return True

    except IntegrityError:
        return False


def set_reminder_status(kind, ref_id, slot, due_date, channel, status):
    with get_engine().begin() as conn:
        conn.execute(
            update(reminder_log)
            .where(
                (reminder_log.c.kind == kind)
                & (reminder_log.c.ref_id == ref_id)
                & (reminder_log.c.slot == slot)
                & (reminder_log.c.due_date == due_date)
                & (reminder_log.c.channel == channel)
            )
            .values(status=status, updated_at=_now())
        )


# ---------------------------------------------------------------- push devices

def add_subscription(endpoint, p256dh, auth):
    init_db()

    with get_engine().begin() as conn:
        exists = conn.execute(
            select(push_subscriptions.c.id)
            .where(push_subscriptions.c.endpoint == endpoint)
        ).first()

        if exists:
            conn.execute(
                update(push_subscriptions)
                .where(push_subscriptions.c.endpoint == endpoint)
                .values(p256dh=p256dh, auth=auth)
            )
        else:
            conn.execute(
                insert(push_subscriptions).values(
                    endpoint=endpoint,
                    p256dh=p256dh,
                    auth=auth,
                    created_at=_now()
                )
            )


def list_subscriptions():
    init_db()

    with get_engine().connect() as conn:
        return [
            dict(r._mapping)
            for r in conn.execute(select(push_subscriptions))
        ]


def remove_subscription(endpoint):
    init_db()

    with get_engine().begin() as conn:
        conn.execute(
            delete(push_subscriptions)
            .where(push_subscriptions.c.endpoint == endpoint)
        )


# ---------------------------------------------------------------- appointments

def upsert_appointment(label, due_date: str, due_time: str, source: str):
    """One reminder per check-up type; saving again replaces it."""
    init_db()

    with get_engine().begin() as conn:
        exists = conn.execute(
            select(appointments.c.id)
            .where(appointments.c.label == label)
        ).first()

        values = dict(
            due_date=due_date,
            due_time=due_time,
            source=source,
            active=1
        )

        if exists:
            conn.execute(
                update(appointments)
                .where(appointments.c.id == exists[0])
                .values(**values)
            )
        else:
            conn.execute(
                insert(appointments).values(
                    label=label,
                    created_at=_now(),
                    **values
                )
            )


def list_appointments(active_only=True):
    init_db()

    q = select(appointments).order_by(appointments.c.due_date)

    if active_only:
        q = q.where(appointments.c.active == 1)

    with get_engine().connect() as conn:
        return [dict(r._mapping) for r in conn.execute(q)]


def deactivate_appointment(appointment_id):
    init_db()

    with get_engine().begin() as conn:
        conn.execute(
            update(appointments)
            .where(appointments.c.id == appointment_id)
            .values(active=0)
        )


# ---------------------------------------------------------------- history

def add_nutrition_record(foods, totals):
    init_db()

    with get_engine().begin() as conn:
        conn.execute(
            insert(nutrition_history).values(
                created_at=_now(),
                foods=json.dumps(foods),
                calories=totals.get("calories"),
                protein=totals.get("protein"),
                carbs=totals.get("carbs"),
                fat=totals.get("fat"),
                fibre=totals.get("fibre"),
                gl_known=totals.get("gl_known")
            )
        )


def add_retina_record(eye, grade, confidence):
    init_db()

    with get_engine().begin() as conn:
        conn.execute(
            insert(retina_history).values(
                created_at=_now(),
                eye=eye,
                grade=int(grade),
                confidence=float(confidence)
            )
        )


# ---------------------------------------------------------------- glucose tracker

def add_glucose_record(value, reading_date, reading_type):
    """
    Save one blood glucose reading.
    Multiple readings on the same date are allowed.
    """
    init_db()

    if reading_type not in ("Fasting", "Post-meal", "Random"):
        raise ValueError("Invalid glucose reading type.")

    value = float(value)

    if not 0 < value <= 1000:
        raise ValueError("Glucose value must be between 1 and 1000 mg/dL.")

    if isinstance(reading_date, date):
        reading_date = reading_date.isoformat()
    else:
        reading_date = str(reading_date)

    date.fromisoformat(reading_date)

    with get_engine().begin() as conn:
        conn.execute(
            insert(glucose_history).values(
                reading_date=reading_date,
                value=value,
                reading_type=reading_type,
                unit="mg/dL",
                created_at=_now()
            )
        )


def list_glucose_records(limit=100):
    """Return the latest glucose readings in chronological order."""
    init_db()

    with get_engine().connect() as conn:
        rows = conn.execute(
            select(glucose_history)
            .order_by(
                glucose_history.c.reading_date.desc(),
                glucose_history.c.id.desc()
            )
            .limit(limit)
        )

        records = [dict(row._mapping) for row in rows]

    # Reverse the latest records so charts and tables read oldest to newest.
    return list(reversed(records))


# ---------------------------------------------------------------- activity

def add_activity(kind, detail="", minutes=None):
    init_db()

    with get_engine().begin() as conn:
        conn.execute(
            insert(activity_log).values(
                created_at=_now(),
                kind=kind,
                detail=detail,
                minutes=minutes
            )
        )


def recent(table, limit=20):
    init_db()

    with get_engine().connect() as conn:
        rows = conn.execute(
            select(table)
            .order_by(table.c.id.desc())
            .limit(limit)
        )

        return [dict(r._mapping) for r in rows]
