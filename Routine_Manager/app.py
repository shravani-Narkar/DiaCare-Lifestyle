"""
Routine Manager: prescription upload -> review -> ONE-click reminders.

Reminders are sent by worker.py (separate process), not by this page.
This page only reads/writes the confirmed schedule in the shared database.
"""
import os
import tempfile
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from database.db import (
    add_activity, deactivate_appointment, deactivate_medicine, due_slots_for_day,
    get_all_settings, is_dose_taken, init_db, list_appointments, list_medicines,
    list_subscriptions, mark_dose_taken, save_schedule, set_settings, upsert_appointment,
)
from Routine_Manager.document_reader import read_prescription
from Routine_Manager.notifier import email_configured, push_configured, send_email, send_push_to_all
from Routine_Manager.parser import parse_prescription, parse_times_text, row_to_schedule, validate_row

COLS = {
    "include": "Include",
    "medicine": "Medicine",
    "dosage": "Dosage",
    "frequency": "Frequency (as written)",
    "meal": "Before/after food",
    "times": "Reminder times",
    "duration_days": "Duration (days)",
    "start_date": "Start date",
    "end_date": "End date",
    "notes": "Notes (check these)",
}
INV = {v: k for k, v in COLS.items()}
DEFAULT_APPT_DAYS = 90   # application default, NOT a medical recommendation


def _tz(cfg):
    try:
        return ZoneInfo(cfg["timezone"])
    except Exception:
        return ZoneInfo("Asia/Kolkata")


def _hhmm_to_time(value, fallback):
    try:
        h, m = map(int, value.split(":"))
        return time(h, m)
    except Exception:
        return fallback


def _empty_frame():
    return pd.DataFrame({
        COLS["include"]: pd.Series(dtype="bool"),
        COLS["medicine"]: pd.Series(dtype="str"),
        COLS["dosage"]: pd.Series(dtype="str"),
        COLS["frequency"]: pd.Series(dtype="str"),
        COLS["meal"]: pd.Series(dtype="str"),
        COLS["times"]: pd.Series(dtype="str"),
        COLS["duration_days"]: pd.Series(dtype="float"),
        COLS["start_date"]: pd.Series(dtype="str"),
        COLS["end_date"]: pd.Series(dtype="str"),
        COLS["notes"]: pd.Series(dtype="str"),
    })


def _rows_to_frame(rows):
    if not rows:
        return _empty_frame()
    frame = pd.DataFrame([{COLS[k]: r[k] for k in COLS} for r in rows])
    frame[COLS["duration_days"]] = pd.to_numeric(frame[COLS["duration_days"]], errors="coerce")
    return frame


def _frame_to_rows(frame):
    rows = []
    for record in frame.to_dict("records"):
        row = {INV[c]: record.get(c) for c in COLS}
        for key, value in list(row.items()):
            if isinstance(value, float) and value != value:
                row[key] = None
        row["include"] = bool(row.get("include"))
        rows.append(row)
    return rows


# ------------------------------------------------------------- tab: prescription

def _prescription_tab(cfg):
    st.subheader("1. Upload your prescription")
    uploaded = st.file_uploader(
        "Prescription image or PDF", type=["png", "jpg", "jpeg", "pdf"], key="rm_upload")

    if uploaded is not None:
        signature = (uploaded.name, uploaded.size)
        if uploaded.type and uploaded.type.startswith("image/"):
            st.image(uploaded, caption="Uploaded prescription", width=320)

        if st.button("Read prescription", key="rm_read"):
            suffix = Path(uploaded.name).suffix.lower() or ".png"
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                    tmp.write(uploaded.getvalue())
                    temp_path = Path(tmp.name)
                with st.spinner("Reading prescription..."):
                    result = read_prescription(temp_path)
            finally:
                if temp_path and temp_path.exists():
                    temp_path.unlink()

            slot_times = {s: cfg[f"t_{s}"] for s in ("morning", "afternoon", "evening", "night")}
            rows = parse_prescription(result["lines"], slot_times,
                                      today=datetime.now(_tz(cfg)).date()) if result["success"] else []
            st.session_state["rm_ocr"] = result
            st.session_state["rm_frame"] = _rows_to_frame(rows)
            st.session_state["rm_version"] = st.session_state.get("rm_version", 0) + 1
            st.session_state["rm_signature"] = signature

    ocr = st.session_state.get("rm_ocr")
    if ocr is not None:
        if not ocr["success"]:
            st.error("This document could not be read. Try a clearer, well-lit, straight-on photo, "
                     "or add your medicines manually in the table below.")
        else:
            st.caption(f"OCR confidence: {ocr['confidence']:.0f}%. "
                       "Handwriting and unusual layouts are often misread: always check every value.")
            if ocr["needs_review"]:
                st.warning("Some parts of the text were hard to read. Check the Notes column.")
        for warning in ocr["warnings"][:5]:
            st.caption(f"• {warning}")
        if ocr["lines"]:
            with st.expander("Show the text that was read"):
                for line in ocr["lines"]:
                    flag = "  (low confidence)" if line["needs_review"] else ""
                    st.text(f"{line['text']}{flag}")

    st.subheader("2. Check and correct")
    st.caption("Everything below came from your prescription. Edit any cell, tick or untick Include, "
               "or add a row with the + at the bottom. Times are 24-hour (08:00) or 8 am / 8 pm.")

    frame = st.session_state.get("rm_frame", _empty_frame())
    edited = st.data_editor(
        frame,
        key=f"rm_editor_{st.session_state.get('rm_version', 0)}",
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        column_config={
            COLS["include"]: st.column_config.CheckboxColumn(width="small", default=True),
            COLS["duration_days"]: st.column_config.NumberColumn(min_value=1, step=1, format="%d"),
            COLS["times"]: st.column_config.TextColumn(help="Comma-separated, e.g. 08:00, 14:00, 21:30"),
            COLS["start_date"]: st.column_config.TextColumn(help="YYYY-MM-DD, or leave empty"),
            COLS["end_date"]: st.column_config.TextColumn(help="YYYY-MM-DD, or leave empty"),
            COLS["notes"]: st.column_config.TextColumn(width="large"),
        },
    )

    rows = [r for r in _frame_to_rows(edited)
            if r["include"] and (r["medicine"] or r["times"])]
    blocking, warnings = [], []
    for row in rows:
        b, w = validate_row(row)
        blocking += b
        warnings += w

    if rows:
        total = sum(len(parse_times_text(r["times"])[0]) for r in rows)
        st.markdown(f"**{len(rows)} medicine(s), {total} reminder(s) per day will be created.**")
    for item in blocking:
        st.error(item)
    for item in warnings[:6]:
        st.caption(f"Note: {item}")

    st.subheader("3. Confirm")
    confirmed = st.checkbox(
        "I have checked every medicine, dose and time above against my original prescription.",
        key="rm_confirm")
    st.caption("This app never changes your prescribed doses or timings. Reminders are not a "
               "substitute for your doctor's advice.")

    if st.button("Save & Set All Reminders", type="primary",
                 disabled=not rows or bool(blocking) or not confirmed, key="rm_save"):
        summary = save_schedule([row_to_schedule(r) for r in rows])
        st.session_state.pop("rm_frame", None)
        st.session_state.pop("rm_ocr", None)
        st.session_state["rm_version"] = st.session_state.get("rm_version", 0) + 1
        st.session_state["rm_saved_summary"] = summary
        st.rerun()

    summary = st.session_state.pop("rm_saved_summary", None)
    if summary:
        st.success(f"Saved. {summary['created']} new and {summary['updated']} updated medicine(s); "
                   f"{summary['daily_reminders']} daily reminder time(s) are now scheduled.")
        if not (push_configured() and list_subscriptions()) and not (
                email_configured() and cfg.get("patient_email")):
            st.warning("No notification channel is set up yet, so nothing will be delivered. "
                       "Open the 'Reminders & Contacts' tab to add your phone or email.")


# ---------------------------------------------------------------- tab: schedule

def _schedule_tab(cfg):
    tz = _tz(cfg)
    now = datetime.now(tz)
    today = now.date()
    st.subheader("Today's doses")
    slots = due_slots_for_day(today)
    if not slots:
        st.info("No medicines are scheduled for today.")
    for med, slot in slots:
        taken = is_dose_taken(med["id"], slot, today.isoformat())
        c1, c2, c3 = st.columns([2, 3, 1.4])
        c1.markdown(f"**{slot}**")
        detail = ", ".join(x for x in (med["dosage"], med["meal_instruction"]) if x)
        c2.write(f"{med['name']}" + (f" ({detail})" if detail else ""))
        if taken:
            c3.success("Taken")
        elif c3.button("Mark taken", key=f"taken_{med['id']}_{slot}"):
            mark_dose_taken(med["id"], slot, today.isoformat())
            add_activity("medicine", f"Dose taken: {med['name']}")
            st.rerun()
    st.caption("Marking a dose only records what you did. It does not change your prescription.")

    st.divider()
    st.subheader("All saved medicines")
    meds = list_medicines()
    if not meds:
        st.info("No medicines saved yet. Use the Prescription tab.")
    for med in meds:
        with st.container(border=True):
            st.markdown(f"**{med['name']}**  {med['dosage'] or ''}")
            st.write(f"Times: {', '.join(med['times']) or 'none'}  |  "
                     f"Food: {med['meal_instruction'] or 'not entered'}")
            span = " to ".join(x for x in (med["start_date"], med["end_date"]) if x)
            if span:
                st.caption(f"Dates: {span}")
            if st.button("Remove reminders", key=f"rm_del_{med['id']}"):
                deactivate_medicine(med["id"])
                st.rerun()


# ---------------------------------------------------------------- tab: check-ups

def _checkups_tab(cfg):
    st.subheader("HbA1c and eye check-up reminders")
    st.caption(f"If you do not have a next date, the app uses a default of {DEFAULT_APPT_DAYS} days from "
               "today. This is an application reminder interval, not a medical recommendation. "
               "Follow the interval your doctor advises.")
    remind_time = st.time_input("Reminder time", value=time(9, 0), key="appt_time")

    entries = {}
    cols = st.columns(2)
    for col, label in zip(cols, ("HbA1c Test", "Eye Check-up")):
        with col, st.container(border=True):
            st.markdown(f"**{label}**")
            known = st.checkbox("I have a date", key=f"known_{label}")
            if known:
                entries[label] = (st.date_input("Date", min_value=date.today(),
                                                value=date.today() + timedelta(days=30),
                                                key=f"date_{label}"), "user_date")
            else:
                entries[label] = (date.today() + timedelta(days=DEFAULT_APPT_DAYS), "app_default_90d")
                st.caption(f"Default: {entries[label][0].strftime('%d %b %Y')} (app default)")

    if st.button("Save check-up reminders", type="primary", key="appt_save"):
        for label, (when, source) in entries.items():
            upsert_appointment(label, when.isoformat(), remind_time.strftime("%H:%M"), source)
        st.success("Check-up reminders saved.")
        st.rerun()

    st.divider()
    for appt in list_appointments():
        with st.container(border=True):
            tag = "app default (90 days)" if appt["source"] == "app_default_90d" else "date you entered"
            st.markdown(f"**{appt['label']}**: {appt['due_date']} at {appt['due_time']}")
            st.caption(f"Based on: {tag}")
            if st.button("Delete", key=f"appt_del_{appt['id']}"):
                deactivate_appointment(appt["id"])
                st.rerun()


# ------------------------------------------------------------ tab: contacts

def _contacts_tab(cfg):
    st.subheader("Where should reminders go?")

    c1, c2 = st.columns(2)
    c1.markdown("**Email**: " + ("ready" if email_configured() else "not configured on the server"))
    devices = len(list_subscriptions())
    c2.markdown(f"**Phone notifications**: {devices} device(s) registered"
                + ("" if push_configured() else " (push keys not configured)"))

    pwa_url = os.getenv("PWA_URL", "http://localhost:5001")
    st.link_button("Set up notifications on this phone", pwa_url)
    st.caption("Open that page on your phone, allow notifications, and (iPhone) add it to the Home Screen. "
               "Delivery depends on browser/OS permissions, battery settings and network. "
               "It is not alarm-clock reliable.")

    with st.form("contacts_form"):
        st.markdown("**You**")
        patient_name = st.text_input("Your name (used in family messages)", value=cfg["patient_name"])
        patient_email = st.text_input("Your email for reminders (optional)", value=cfg["patient_email"])

        st.markdown("**Usual meal times** (used only when a prescription gives no clock times)")
        t_cols = st.columns(4)
        t_morning = t_cols[0].time_input("Morning", _hhmm_to_time(cfg["t_morning"], time(8, 0)))
        t_afternoon = t_cols[1].time_input("Afternoon", _hhmm_to_time(cfg["t_afternoon"], time(13, 30)))
        t_evening = t_cols[2].time_input("Evening", _hhmm_to_time(cfg["t_evening"], time(17, 30)))
        t_night = t_cols[3].time_input("Night", _hhmm_to_time(cfg["t_night"], time(21, 30)))

        st.markdown("**Family contact (nominee)**")
        nominee_on = st.checkbox("Email a family member about my reminders",
                                 value=cfg["nominee_enabled"] == "1")
        nominee_name = st.text_input("Their name", value=cfg["nominee_name"])
        nominee_email = st.text_input("Their email", value=cfg["nominee_email"])
        mode = st.radio("When should they be emailed?",
                        ["every_dose", "missed_only"],
                        index=0 if cfg["nominee_mode"] == "every_dose" else 1,
                        format_func=lambda x: "Every reminder" if x == "every_dose"
                        else "Only if I don't mark a dose as taken within 30 minutes")
        consent = st.checkbox("This person has agreed to receive these emails, and I agree that my "
                              "medicine names will be shared with them.", value=nominee_on)
        timezone_name = st.text_input("Time zone", value=cfg["timezone"],
                                      help="For example Asia/Kolkata")

        if st.form_submit_button("Save contacts", type="primary"):
            problems = []
            try:
                ZoneInfo(timezone_name)
            except Exception:
                problems.append("Time zone name is not valid.")
            if patient_email and "@" not in patient_email:
                problems.append("Your email address looks invalid.")
            if nominee_on and ("@" not in nominee_email or not consent):
                problems.append("For a family contact, enter a valid email and tick the consent box.")
            if problems:
                for p in problems:
                    st.error(p)
            else:
                set_settings({
                    "patient_name": patient_name.strip(), "patient_email": patient_email.strip(),
                    "nominee_enabled": "1" if nominee_on else "0",
                    "nominee_name": nominee_name.strip(), "nominee_email": nominee_email.strip(),
                    "nominee_mode": mode, "timezone": timezone_name.strip(),
                    "t_morning": t_morning.strftime("%H:%M"), "t_afternoon": t_afternoon.strftime("%H:%M"),
                    "t_evening": t_evening.strftime("%H:%M"), "t_night": t_night.strftime("%H:%M"),
                })
                st.success("Saved.")
                st.rerun()

    st.markdown("**Send a test**")
    b1, b2 = st.columns(2)
    if b1.button("Test email to me"):
        ok, error = send_email(cfg["patient_email"], "DiaCare test", "Email reminders are working.")
        st.success("Test email sent.") if ok else st.error(f"Email failed: {error}")
    if b2.button("Test phone notification"):
        if not push_configured():
            st.error("Push keys are not configured on the server.")
        elif not devices:
            st.error("No phone is registered yet.")
        else:
            sent, failed = send_push_to_all("DiaCare test", "Notifications are working.")
            st.success(f"Sent to {sent} device(s).") if sent else st.error("Push could not be delivered.")

    st.info("The reminder worker must be running (python worker.py) for reminders to be sent "
            "when this page is closed.")


# --------------------------------------------------------------------- render

def render():
    init_db()
    cfg = get_all_settings()

    st.title("Routine Manager")
    st.caption("Turn your prescription into daily reminders. Check-ups and family alerts included.")
    st.info("Always check medicine details against the original prescription. This app does not "
            "prescribe, and never changes doses or timings.")

    tab_rx, tab_today, tab_check, tab_contacts = st.tabs(
        ["Prescription", "My Schedule", "Check-ups", "Reminders & Contacts"])
    with tab_rx:
        _prescription_tab(cfg)
    with tab_today:
        _schedule_tab(cfg)
    with tab_check:
        _checkups_tab(cfg)
    with tab_contacts:
        _contacts_tab(cfg)
