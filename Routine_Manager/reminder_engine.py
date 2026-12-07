"""
Reminder processing, run by worker.py (NOT inside Streamlit).

Duplicate protection: every notification is claimed in reminder_log (UNIQUE per
reminder + day + channel) BEFORE it is sent, so restarts, two workers, or
schedule edits cannot send the same reminder twice.

The engine only reads the confirmed schedule. It never changes doses or times.
"""
import logging
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from database.db import (
    claim_reminder, due_slots_for_day, get_all_settings, is_dose_taken,
    list_appointments, list_subscriptions, set_reminder_status,
)
from Routine_Manager.notifier import (
    email_configured, push_configured, send_email, send_push_to_all,
)

log = logging.getLogger("diacare.engine")
CATCHUP_MINUTES = int(os.getenv("REMINDER_CATCHUP_MINUTES", "120"))
APPT_CATCHUP_MINUTES = 12 * 60
MISSED_GRACE_MINUTES = int(os.getenv("NOMINEE_GRACE_MINUTES", "30"))


def _tz(name):
    try:
        return ZoneInfo(name)
    except Exception:
        return ZoneInfo("Asia/Kolkata")


def _at(day, hhmm, tz):
    hour, minute = map(int, hhmm.split(":"))
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=tz)


def _send_once(kind, ref_id, slot, due_date, channel, action):
    """Claim then send. Returns True/False, or None if already handled."""
    if not claim_reminder(kind, ref_id, slot, due_date, channel):
        return None
    try:
        ok = bool(action())
    except Exception as error:
        log.warning("Reminder action failed: %s", type(error).__name__)
        ok = False
    set_reminder_status(kind, ref_id, slot, due_date, channel, "sent" if ok else "failed")
    return ok


def _patient_channels(kind, ref_id, slot, due_date, title, body, cfg, counts):
    if push_configured() and list_subscriptions():
        result = _send_once(kind, ref_id, slot, due_date, "push",
                            lambda: send_push_to_all(title, body)[0] > 0)
        counts["push"] += 1 if result else 0
    if email_configured() and cfg.get("patient_email"):
        result = _send_once(kind, ref_id, slot, due_date, "email",
                            lambda: send_email(cfg["patient_email"], title, body)[0])
        counts["email"] += 1 if result else 0


def process_due(now=None):
    cfg = get_all_settings()
    tz = _tz(cfg["timezone"])
    now = now.astimezone(tz) if now else datetime.now(tz)
    today = now.date()
    today_iso = today.isoformat()
    counts = {"push": 0, "email": 0, "nominee": 0}

    nominee_on = cfg.get("nominee_enabled") == "1" and cfg.get("nominee_email")
    who = cfg.get("patient_name") or "your family member"

    # ---- medicines
    for med, slot in due_slots_for_day(today):
        due = _at(today, slot, tz)
        detail = ", ".join(x for x in (med["dosage"], med["meal_instruction"]) if x)
        title = f"Medicine reminder: {med['name']}"
        body = (f"{detail}. " if detail else "") + "Follow your prescription."

        if due <= now <= due + timedelta(minutes=CATCHUP_MINUTES):
            _patient_channels("med", med["id"], slot, today_iso, title, body, cfg, counts)
            if nominee_on and cfg["nominee_mode"] == "every_dose" and email_configured():
                result = _send_once(
                    "med", med["id"], slot, today_iso, "nominee",
                    lambda: send_email(
                        cfg["nominee_email"], f"DiaCare: reminder sent for {who}",
                        f"A medicine reminder was sent to {who}: {med['name']}"
                        f"{' (' + med['dosage'] + ')' if med['dosage'] else ''} due at {slot}.\n\n"
                        "You are receiving this because you were chosen as a family contact."))
                counts["nominee"] += 1 if result else 0

        grace_end = due + timedelta(minutes=MISSED_GRACE_MINUTES)
        if (nominee_on and cfg["nominee_mode"] == "missed_only" and email_configured()
                and grace_end <= now <= grace_end + timedelta(minutes=CATCHUP_MINUTES)
                and not is_dose_taken(med["id"], slot, today_iso)):
            result = _send_once(
                "med", med["id"], slot, today_iso, "nominee",
                lambda: send_email(
                    cfg["nominee_email"], f"DiaCare: dose not marked as taken for {who}",
                    f"{med['name']} was due at {slot} and has not been marked as taken in DiaCare. "
                    f"{who} may have taken it without recording it.\n\n"
                    "You are receiving this because you were chosen as a family contact."))
            counts["nominee"] += 1 if result else 0

    # ---- health check-ups (HbA1c / eye)
    for appt in list_appointments():
        due = _at(datetime.fromisoformat(appt["due_date"]).date(), appt["due_time"], tz)
        if due <= now <= due + timedelta(minutes=APPT_CATCHUP_MINUTES):
            title = f"Health check-up reminder: {appt['label']}"
            body = (f"Your {appt['label']} reminder is due today ({appt['due_date']}). "
                    "Please follow the schedule advised by your doctor.")
            _patient_channels("appt", appt["id"], appt["due_time"], appt["due_date"],
                              title, body, cfg, counts)
            if nominee_on and cfg["nominee_mode"] == "every_dose" and email_configured():
                _send_once("appt", appt["id"], appt["due_time"], appt["due_date"], "nominee",
                           lambda: send_email(cfg["nominee_email"], f"DiaCare: {appt['label']} reminder for {who}",
                                              f"{who} has a {appt['label']} reminder due on {appt['due_date']}."))
    return counts
