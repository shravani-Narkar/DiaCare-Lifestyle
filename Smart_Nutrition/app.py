import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai
from groq import Groq

from .engine import (
    load_foods,
    load_gi_reference,
    parse_meal,
    analyze_meal
)

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def render():
    st.header("🥗 Smart Nutrition Analyzer")

    st.write(
        "Describe your Indian meal and understand its nutritional "
        "contribution, glycemic impact and possible improvements."
    )

    meal = st.text_area(
        "What did you eat?",
        placeholder=(
            "I ate 2 chapatis, one bowl of dal "
            "and one bowl of potato sabzi."
        ),
        height=110,
        key="nutrition_meal"
    )

    st.caption(
        "Mention quantities and cooking methods for better estimates."
    )

    if st.button("Analyse My Meal", type="primary"):
        gemini_api_key = os.getenv("GEMINI_API_KEY")
        groq_api_key = os.getenv("GROQ_API_KEY")

        if not gemini_api_key or gemini_api_key == "your_actual_api_key":
            st.error(
                "Please configure GEMINI_API_KEY in the root .env file. "
                "Gemini is the primary service; Groq is only its quota-exhaustion backup."
            )
            return

        if not meal.strip():
            st.warning("Please enter your meal.")
            return

        try:
            with st.spinner("Analysing your meal with Gemini..."):
                gemini_client = genai.Client(api_key=gemini_api_key)
                groq_client = Groq(api_key=groq_api_key) if groq_api_key else None

                foods = load_foods()
                gi_data = load_gi_reference()

                analysis = parse_meal(
                    gemini_client,
                    meal,
                    groq_client=groq_client,
                )

                items = analysis.get("items", [])

                if not items:
                    st.warning("No food items were identified.")
                    return

                result = analyze_meal(items, foods, gi_data)

                st.session_state["nutrition_result"] = result
                st.session_state["nutrition_adjustments"] = (
                    analysis.get("adjustments", [])
                )
                st.session_state["nutrition_explanation"] = (
                    analysis.get("explanation", "")
                )

        except Exception as error:
            st.error(f"Analysis failed: {error}")
            return

    if "nutrition_result" not in st.session_state:
        return

    result = st.session_state["nutrition_result"]

    st.divider()
    st.subheader("1. Your Meal Breakdown")

    st.dataframe(
        result[["Food", "Portion", "Carbs (g)"]].rename(
            columns={"Carbs (g)": "Carbohydrates (g)"}
        ),
        use_container_width=True,
        hide_index=True
    )

    total_carbs = result["Carbs (g)"].sum(min_count=1)

    if pd.notna(total_carbs):
        st.metric("Total Carbohydrates", f"{total_carbs:.1f} g")

    st.caption(
        "Values are estimates based on the entered portions and "
        "available food records."
    )

    st.divider()
    st.subheader("2. Estimated Nutrition")

    metrics = [
        ("Calories", "Calories", "kcal"),
        ("Protein", "Protein (g)", "g"),
        ("Carbohydrates", "Carbs (g)", "g"),
        ("Fat", "Fat (g)", "g"),
        ("Fibre", "Fibre (g)", "g")
    ]

    columns = st.columns(3)

    for index, (label, column, unit) in enumerate(metrics):
        total = result[column].sum(min_count=1)

        value = (
            f"{total:.1f} {unit}"
            if pd.notna(total)
            else "Unavailable"
        )

        columns[index % 3].metric(label, value)

    st.divider()
    st.subheader("3. Glycemic Index (GI) and Glycemic Load (GL)")

    st.dataframe(
        result[["Food", "GI", "GI category", "GL"]],
        use_container_width=True,
        hide_index=True
    )

    if result["GI"].isna().any():
        st.caption(
            "GI is unavailable for foods without a suitable "
            "research reference."
        )

    known_gl = result["GL"].dropna()

    if not known_gl.empty:
        if result["GL"].notna().all():
            st.metric("Estimated Meal GL", f"{known_gl.sum():.1f}")
        else:
            st.metric("Known-item GL Subtotal", f"{known_gl.sum():.1f}")
            st.caption(
                "This is a partial subtotal, not the complete meal GL."
            )

    st.caption(
        "GI categories: Low ≤55, Medium 56–69, High ≥70. "
        "GL = GI × available carbohydrates per serving ÷ 100. "
        "GL is shown only when the required data is available."
    )

    st.divider()
    st.subheader("4. Possible Adjustments")

    adjustments = st.session_state.get(
        "nutrition_adjustments", []
    )

    if adjustments:
        for index, suggestion in enumerate(adjustments[:3], start=1):
            st.markdown(f"**{index}.** {suggestion}")
    else:
        st.write("No meal adjustments could be generated.")

    explanation = st.session_state.get(
        "nutrition_explanation", ""
    )

    if explanation:
        st.markdown("**Why these changes?**")
        st.write(explanation)

    st.info(
        "These are educational suggestions, not a medical prescription. "
        "Follow your clinician's or dietitian's individual food plan."
    )

    st.caption(
        "Nutrition and portion values are estimates. GI references "
        "depend on food variety and preparation. Unavailable values "
        "are not invented."
    )
