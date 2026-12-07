
import json
import os
from groq import Groq
import re
from pathlib import Path

import pandas as pd
from rapidfuzz import process, fuzz

BASE_DIR = Path(__file__).parent
FOOD_FILE = BASE_DIR / "data" / "indian_food_nutrition.csv"
GI_FILE = BASE_DIR / "data" / "gi_reference.csv"

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def normalize(value):
    value = str(value).lower().strip()
    value = re.sub(r"[^a-z0-9 ]", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def load_foods():
    df = pd.read_csv(FOOD_FILE)
    df.columns = df.columns.str.lower().str.strip()
    return df


def load_gi_reference():
    df = pd.read_csv(GI_FILE)
    df.columns = df.columns.str.lower().str.strip()
    return df


def _is_gemini_quota_error(error):
    """Return True only for Gemini quota, rate-limit, or access-tier exhaustion."""
    message = str(error).lower()
    quota_indicators = (
        "resource_exhausted",
        "quota",
        "rate limit",
        "rate_limit",
        "too many requests",
        "429",
        "permission_denied",
        "permission denied",
        "free tier is not available",
        "billing",
        "403",
    )
    return any(indicator in message for indicator in quota_indicators)


def _build_meal_prompt(meal):
    return (
        "You are an Indian meal nutrition assistant.\n"
        "Identify the Indian foods in the meal and estimate "
        "their edible portions in grams. Preserve the actual "
        "food names and preparation. Do not replace dal with "
        "another food or assume all potato sabzi recipes are "
        "identical.\n\n"
        "Then suggest exactly 3 practical meal adjustments "
        "based on the foods the user actually ate. Write in "
        "simple, natural language. Each suggestion should "
        "explain what to keep, reduce, add or replace and why. "
        "Avoid generic advice. Do not prescribe calorie or "
        "carbohydrate limits. Do not claim to diagnose or treat "
        "diabetes.\n\n"
        "Do not calculate calories, nutrients, GI or GL. "
        "Nutrition calculations will be performed separately "
        "using the food database.\n\n"
        "Return valid JSON only, with exactly this structure: "
        '{"items":[{"food_name":"Chapati","grams":60,"portion":"2 medium"}],'
        '"adjustments":["...","...","..."],"explanation":"..."}.\n\n'
        f"Meal: {meal}"
    )


def _validate_meal_analysis(result):
    """Validate and normalize the shared Gemini/Groq response structure."""
    if not isinstance(result, dict):
        raise ValueError("The AI response was not a JSON object.")

    items = result.get("items")
    adjustments = result.get("adjustments")
    explanation = result.get("explanation", "")

    if not isinstance(items, list):
        raise ValueError("The AI response is missing the items list.")

    cleaned_items = []
    for item in items:
        if not isinstance(item, dict):
            continue
        food_name = str(item.get("food_name", "")).strip()
        portion = str(item.get("portion", "")).strip()
        try:
            grams = float(item.get("grams"))
        except (TypeError, ValueError):
            continue
        if food_name and portion and grams > 0:
            cleaned_items.append({
                "food_name": food_name,
                "grams": grams,
                "portion": portion,
            })

    if not cleaned_items:
        raise ValueError("The AI did not identify any valid food portions.")

    if not isinstance(adjustments, list):
        adjustments = []

    return {
        "items": cleaned_items,
        "adjustments": [str(value).strip() for value in adjustments if str(value).strip()][:3],
        "explanation": str(explanation).strip(),
    }


def parse_meal(client, meal, groq_client=None):
    """Use Gemini as primary; use Groq only when Gemini quota/access is exhausted."""
    from google.genai import types

    prompt = _build_meal_prompt(meal)
    schema = {
        "type": "OBJECT",
        "properties": {
            "items": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "food_name": {"type": "STRING"},
                        "grams": {"type": "NUMBER"},
                        "portion": {"type": "STRING"},
                    },
                    "required": ["food_name", "grams", "portion"],
                },
            },
            "adjustments": {
                "type": "ARRAY",
                "items": {"type": "STRING"},
            },
            "explanation": {"type": "STRING"},
        },
        "required": ["items", "adjustments", "explanation"],
    }

    if client is None:
        raise RuntimeError(
            "Gemini is the primary AI service but GEMINI_API_KEY is missing. "
            "Groq is reserved as a backup when Gemini quota/access is exhausted."
        )

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema=schema,
                temperature=0.3,
            ),
        )
        if not response or not response.text:
            raise ValueError("Gemini returned an empty response.")
        return _validate_meal_analysis(json.loads(response.text))

    except Exception as gemini_error:
        if not _is_gemini_quota_error(gemini_error):
            raise RuntimeError(f"Gemini analysis failed: {gemini_error}") from gemini_error

        if groq_client is None:
            raise RuntimeError(
                "Gemini quota/access is exhausted and GROQ_API_KEY is not configured. "
                f"Gemini error: {gemini_error}"
            ) from gemini_error

        try:
            groq_response = groq_client.chat.completions.create(
                model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an Indian meal nutrition assistant. "
                            "Return only valid JSON matching the requested structure. "
                            "Do not calculate nutrients, GI or GL."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
                max_completion_tokens=1200,
            )
            content = groq_response.choices[0].message.content
            if not content:
                raise ValueError("Groq returned an empty response.")
            return _validate_meal_analysis(json.loads(content))
        except Exception as groq_error:
            raise RuntimeError(
                "Gemini quota/access is exhausted and the Groq backup also failed. "
                f"Gemini: {gemini_error} | Groq: {groq_error}"
            ) from groq_error

def build_food_choices(foods):
    choices = {}

    for index, row in foods.iterrows():
        names = [row.get("name", "")]

        hindi = row.get("hindiname")
        if pd.notna(hindi):
            names.append(hindi)

        aliases = row.get("aliases")
        if pd.notna(aliases):
            names.extend(re.split(r"[,;|]", str(aliases)))

        for name in names:
            name = normalize(name)
            if name:
                choices[name] = index

    return choices


def match_food(food_name, foods, choices):
    query = normalize(food_name)

    if query in choices:
        return foods.iloc[choices[query]], 100

    match = process.extractOne(
        query,
        list(choices.keys()),
        scorer=fuzz.WRatio
    )

    if not match or match[1] < 85:
        return None, 0

    return foods.iloc[choices[match[0]]], match[1]


GI_ALIASES = {
    "chapati": "chapatti",
    "chapatti": "chapatti",
    "wheat roti": "wheat roti",
    "white rice boiled": "white rice boiled",
    "brown rice boiled": "brown rice boiled",
    "boiled potato": "potato boiled"
}


def match_gi(food_name, gi_data):
    query = normalize(food_name)
    query = GI_ALIASES.get(query, query)

    for _, row in gi_data.iterrows():
        if query == normalize(row["food_name"]):
            return row

    return None


def gi_category(value):
    if pd.isna(value):
        return "Unavailable"

    value = float(value)

    if value <= 55:
        return "Low"
    if value <= 69:
        return "Medium"
    return "High"


def analyze_meal(items, foods, gi_data):
    choices = build_food_choices(foods)
    results = []

    for item in items:
        food, confidence = match_food(
            item["food_name"], foods, choices
        )

        if food is None:
            results.append({
                "Food": item["food_name"],
                "Portion": item["portion"],
                "Calories": None,
                "Protein (g)": None,
                "Carbs (g)": None,
                "Fat (g)": None,
                "Fibre (g)": None,
                "GI": None,
                "GI category": "Unavailable",
                "GL": None
            })
            continue

        factor = float(item["grams"]) / 100

        def nutrient(column):
            value = food.get(column)
            if pd.isna(value):
                return None
            return float(value) * factor

        calories = nutrient("calories")
        protein = nutrient("protein")
        carbs = nutrient("carbs")
        fat = nutrient("fat")
        fibre = nutrient("fiber") if "fiber" in foods.columns else None

        gi_row = match_gi(item["food_name"], gi_data)

        gi = None
        category = "Unavailable"
        gl = None

        if gi_row is not None:
            gi = float(gi_row["gi_mean"])
            category = gi_category(gi)

            if carbs is not None and fibre is not None:
                available_carbs = max(carbs - fibre, 0)
                gl = gi * available_carbs / 100

        results.append({
            "Food": item["food_name"],
            "Portion": item["portion"],
            "Calories": calories,
            "Protein (g)": protein,
            "Carbs (g)": carbs,
            "Fat (g)": fat,
            "Fibre (g)": fibre,
            "GI": gi,
            "GI category": category,
            "GL": gl
        })

    return pd.DataFrame(results)
