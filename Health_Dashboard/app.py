from datetime import date
import json
import pandas as pd
import streamlit as st

from database import db
from sqlalchemy import select, func


GRADE_LABELS = {
    0: "No DR",
    1: "Mild DR",
    2: "Moderate DR",
    3: "Severe DR",
    4: "Proliferative DR"
}


def get_count(table):
    """Return the actual number of records in a database table."""
    with db.get_engine().connect() as conn:
        return conn.execute(
            select(func.count()).select_from(table)
        ).scalar_one()


def format_date(value):
    if not value:
        return "Date unavailable"

    try:
        return pd.to_datetime(value).strftime("%d %b %Y, %I:%M %p")
    except (ValueError, TypeError):
        return str(value)


def format_foods(value):
    if not value:
        return "Food details unavailable"

    try:
        foods = json.loads(value)

        if isinstance(foods, list):
            names = []
            for food in foods:
                if isinstance(food, dict):
                    name = food.get("name") or food.get("food") or str(food)
                    names.append(str(name))
                else:
                    names.append(str(food))

            return ", ".join(names) if names else "No food details"

        return str(foods)

    except (json.JSONDecodeError, TypeError):
        return str(value)


def render():
    st.header("Health History & Progress")
    st.write(
        "Your health journey, all in one place. "
        "Review your retinal reports, meal analyses and daily activities."
    )

    try:
        # Initialise and connect to the shared DiaCare database.
        db.init_db()

        # Fetch actual database counts.
        retina_count = get_count(db.retina_history)
        nutrition_count = get_count(db.nutrition_history)
        activity_count = get_count(db.activity_log)

        active_medicines = len(db.list_medicines(active_only=True))

        # Fetch latest saved records.
        retina_records = db.recent(db.retina_history, limit=10)
        nutrition_records = db.recent(db.nutrition_history, limit=10)
        activity_records = db.recent(db.activity_log, limit=10)

        appointments = db.list_appointments(active_only=True)

    except Exception as error:
        st.error(f"Unable to load your health history: {error}")
        st.info(
            "Please check the database connection and try again."
        )
        return

    # --------------------------------------------------
    # 0. BLOOD GLUCOSE TRACKER
    # --------------------------------------------------

    st.subheader("Blood Glucose Tracker")
    st.caption(
        "Record your blood glucose readings and follow your history over time. "
        "All readings are stored in mg/dL."
    )

    try:
        glucose_records = db.list_glucose_records(limit=1000)
    except Exception as error:
        st.error(f"Unable to load glucose readings: {error}")
        glucose_records = []

    chart_col, entry_col = st.columns([2.15, 1], gap="large")

    with chart_col:
        with st.container(border=True):
            st.markdown("**Glucose Trend**")
            st.caption("Your saved readings, shown in chronological order")

            if glucose_records:
                glucose_df = pd.DataFrame(glucose_records)
                glucose_df["reading_date"] = pd.to_datetime(
                    glucose_df["reading_date"], errors="coerce"
                )
                glucose_df["created_at"] = pd.to_datetime(
                    glucose_df["created_at"], errors="coerce", utc=True
                )

                # Use the entered reading date for the x-axis. A tiny,
                # ID-based offset keeps multiple readings on one date distinct.
                glucose_df = glucose_df.dropna(subset=["reading_date"]).copy()
                glucose_df = glucose_df.sort_values(
                    ["reading_date", "id"], kind="stable"
                )
                glucose_df["Chart date"] = (
                    glucose_df["reading_date"]
                    + pd.to_timedelta(glucose_df["id"], unit="us")
                )
                chart_data = glucose_df.set_index("Chart date")[["value"]]
                chart_data = chart_data.rename(
                    columns={"value": "Blood glucose (mg/dL)"}
                )
                st.line_chart(
                    chart_data,
                    use_container_width=True,
                    height=300,
                )
                st.caption(
                    f"{len(glucose_df)} saved reading(s) · Latest: "
                    f"{glucose_df.iloc[-1]['value']:g} mg/dL"
                )
            else:
                st.info(
                    "No glucose readings yet. Add your first reading using "
                    "the panel on the right."
                )
                # Keep the chart area visually balanced before the first entry.
                st.caption("Your glucose trend will appear here after saving a reading.")

    with entry_col:
        with st.container(border=True):
            st.markdown("**Add a Reading**")
            st.caption("Enter the value shown by your glucose meter")

            with st.form("glucose_entry_form", clear_on_submit=True):
                glucose_value = st.number_input(
                    "Blood glucose",
                    min_value=1.0,
                    max_value=1000.0,
                    value=120.0,
                    step=1.0,
                    help="Enter the reading displayed by your glucose meter.",
                )
                st.markdown("**Unit: mg/dL**")
                glucose_date = st.date_input(
                    "Reading date",
                    value=date.today(),
                    max_value=date.today(),
                    help="Choose the date when this reading was taken.",
                )
                glucose_type = st.selectbox(
                    "Reading type",
                    ["Fasting", "Post-meal", "Random"],
                )
                save_reading = st.form_submit_button(
                    "Save Reading",
                    type="primary",
                    use_container_width=True,
                )

                if save_reading:
                    try:
                        db.add_glucose_record(
                            value=glucose_value,
                            reading_date=glucose_date,
                            reading_type=glucose_type,
                        )
                        st.success("Glucose reading saved successfully.")
                        st.rerun()
                    except Exception as error:
                        st.error(f"Could not save this reading: {error}")

    if glucose_records:
        with st.expander("View glucose reading history", expanded=False):
            history_df = pd.DataFrame(glucose_records)
            history_df["Date"] = pd.to_datetime(
                history_df["reading_date"], errors="coerce"
            ).dt.strftime("%d %b %Y")
            history_df = history_df.rename(
                columns={
                    "value": "Glucose (mg/dL)",
                    "reading_type": "Reading type",
                }
            )
            history_df = history_df[["Date", "Glucose (mg/dL)", "Reading type"]]
            history_df = history_df.iloc[::-1].reset_index(drop=True)
            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True,
            )

    st.caption(
        "This tracker stores the values you enter. It does not interpret readings "
        "or provide a medical diagnosis."
    )

    st.divider()

    # --------------------------------------------------
    # 1. HEALTH OVERVIEW
    # --------------------------------------------------

    st.subheader("Your Health Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Retinal Reports", retina_count)
    col2.metric("Meal Analyses", nutrition_count)
    col3.metric("Health Activities", activity_count)
    col4.metric("Active Medicines", active_medicines)

    st.caption(
        "These figures are calculated from your saved DiaCare records."
    )

    st.divider()

    # --------------------------------------------------
    # 2. RETINAL HEALTH HISTORY
    # --------------------------------------------------

    st.subheader("Retinal Health History")

    if retina_records:
        latest = retina_records[0]

        left, right = st.columns(2)

        with left:
            st.metric("Total Screenings", retina_count)
            st.markdown("**Latest Screening**")
            st.write(format_date(latest.get("created_at")))
            st.write(
                f"Eye: {latest.get('eye') or 'Not specified'}"
            )

        with right:
            grade = latest.get("grade")
            grade_name = GRADE_LABELS.get(
                grade, "Unknown grade"
            )

            st.markdown("**Latest Prediction**")
            st.write(grade_name)

            confidence = latest.get("confidence")
            if confidence is not None:
                st.write(f"Model confidence: {confidence:.2f}%")

        retina_rows = []

        for record in retina_records:
            grade = record.get("grade")

            retina_rows.append({
                "Date": format_date(record.get("created_at")),
                "Eye": record.get("eye") or "Not specified",
                "DR Grade": GRADE_LABELS.get(
                    grade, "Unknown"
                ),
                "Confidence": (
                    f"{record['confidence']:.2f}%"
                    if record.get("confidence") is not None
                    else "Not available"
                )
            })

        st.markdown("**Previous Screenings**")
        st.dataframe(
            pd.DataFrame(retina_rows),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(
            "No retinal screening records have been saved yet. "
            "Your DiaRetina results will appear here once recorded."
        )

    st.divider()

    # --------------------------------------------------
    # 3. NUTRITION HISTORY
    # --------------------------------------------------

    st.subheader("Nutrition & Meal History")

    if nutrition_records:
        latest_meal = nutrition_records[0]

        st.markdown("**Latest Meal Analysis**")
        st.caption(format_date(latest_meal.get("created_at")))

        st.write(
            format_foods(latest_meal.get("foods"))
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Calories",
            f"{latest_meal['calories']:.1f}"
            if latest_meal.get("calories") is not None else "N/A"
        )

        col2.metric(
            "Carbohydrates",
            f"{latest_meal['carbs']:.1f} g"
            if latest_meal.get("carbs") is not None else "N/A"
        )

        col3.metric(
            "Protein",
            f"{latest_meal['protein']:.1f} g"
            if latest_meal.get("protein") is not None else "N/A"
        )

        col4.metric(
            "Fat",
            f"{latest_meal['fat']:.1f} g"
            if latest_meal.get("fat") is not None else "N/A"
        )

        nutrition_rows = []

        for record in nutrition_records:
            nutrition_rows.append({
                "Date": format_date(record.get("created_at")),
                "Foods": format_foods(record.get("foods")),
                "Calories": record.get("calories"),
                "Carbs (g)": record.get("carbs"),
                "Protein (g)": record.get("protein"),
                "Fat (g)": record.get("fat"),
                "Fibre (g)": record.get("fibre")
            })

        st.markdown("**Previous Meal Analyses**")
        st.dataframe(
            pd.DataFrame(nutrition_rows),
            use_container_width=True,
            hide_index=True
        )

        # Display a simple trend from the latest saved analyses.
        if len(nutrition_records) > 1:
            trend_data = pd.DataFrame([
                {
                    "Date": record.get("created_at"),
                    "Calories": record.get("calories")
                }
                for record in reversed(nutrition_records)
                if record.get("calories") is not None
            ])

            if not trend_data.empty:
                trend_data["Date"] = pd.to_datetime(
                    trend_data["Date"], errors="coerce"
                )
                trend_data = trend_data.dropna(subset=["Date"])

                if not trend_data.empty:
                    st.markdown("**Recent Calorie History**")
                    st.line_chart(
                        trend_data.set_index("Date")["Calories"]
                    )

    else:
        st.info(
            "No meal analyses have been saved yet. "
            "Your Smart Nutrition results will appear here once recorded."
        )

    st.divider()

    # --------------------------------------------------
    # 4. MEDICATION & APPOINTMENT OVERVIEW
    # --------------------------------------------------

    st.subheader("Medication & Health Appointments")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Active Medicines", active_medicines)

        medicines = db.list_medicines(active_only=True)

        if medicines:
            for medicine in medicines:
                times = ", ".join(medicine.get("times", []))

                st.markdown(
                    f"**{medicine['name']}**"
                )

                st.caption(
                    f"Dose: {medicine.get('dosage') or 'Not specified'}"
                    f" | Schedule: {times or 'Not specified'}"
                )
        else:
            st.caption("No active medication schedules saved.")

    with col2:
        st.metric("Upcoming Appointments", len(appointments))

        if appointments:
            for appointment in appointments:
                st.markdown(
                    f"**{appointment['label']}**"
                )
                st.caption(
                    f"Date: {appointment['due_date']} "
                    f"| Time: {appointment['due_time']}"
                )
        else:
            st.caption("No active appointments saved.")

    st.divider()

    # --------------------------------------------------
    # 5. ACTIVITY HISTORY
    # --------------------------------------------------

    st.subheader("Lifestyle & Activity History")

    if activity_records:
        activity_rows = []

        for record in activity_records:
            activity_rows.append({
                "Date": format_date(record.get("created_at")),
                "Activity": record.get("kind") or "Activity",
                "Details": record.get("detail") or "-",
                "Duration (minutes)": (
                    record.get("minutes")
                    if record.get("minutes") is not None
                    else "-"
                )
            })

        st.dataframe(
            pd.DataFrame(activity_rows),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(
            "No lifestyle activities have been recorded yet."
        )

    st.divider()

    # --------------------------------------------------
    # 6. RECENT HEALTH REPORTS
    # --------------------------------------------------

    st.subheader("Recent Health Reports")

    report_rows = []

    for record in retina_records:
        grade = record.get("grade")

        report_rows.append({
            "Date": format_date(record.get("created_at")),
            "Report Type": "DiaRetina",
            "Summary": (
                f"{GRADE_LABELS.get(grade, 'Unknown grade')} "
                f"({record.get('eye') or 'Eye not specified'})"
            ),
            "Status": "Recorded"
        })

    for record in nutrition_records:
        report_rows.append({
            "Date": format_date(record.get("created_at")),
            "Report Type": "Smart Nutrition",
            "Summary": format_foods(record.get("foods")),
            "Status": "Recorded"
        })

    for record in activity_records:
        report_rows.append({
            "Date": format_date(record.get("created_at")),
            "Report Type": "Lifestyle Activity",
            "Summary": record.get("detail") or record.get("kind") or "-",
            "Status": "Recorded"
        })

    if report_rows:
        report_df = pd.DataFrame(report_rows)

        report_df["_sort_date"] = pd.to_datetime(
            report_df["Date"],
            format="%d %b %Y, %I:%M %p",
            errors="coerce"
        )

        report_df = (
            report_df.sort_values(
                "_sort_date", ascending=False
            )
            .drop(columns=["_sort_date"])
            .head(15)
        )

        st.dataframe(
            report_df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(
            "Your health reports will appear here after "
            "you save your first screening or meal analysis."
        )

    st.caption(
        "Your dashboard displays records saved in the DiaCare database. "
        "It does not create or assume medical readings or diagnoses."
    )
