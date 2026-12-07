"""
Prescription text -> structured medicine rows.

Rule-based on purpose: every value shown to the patient comes from the
prescription text (or is clearly labelled as a suggestion). Nothing is guessed.
Anything unclear is left blank or flagged for the patient to correct.
"""
import re
from datetime import date, timedelta

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}

FORMS = r"(?:tab(?:let)?s?|cap(?:sule)?s?|syp|syrup|inj(?:ection)?|susp(?:ension)?|drops?|oint(?:ment)?|cream|gel|sachet)"
HEADER_RE = re.compile(
    r"^\s*(?:patient|name|age|sex|gender|dr\b|doctor|date|reg\b|regn|clinic|hospital|phone|mob|address|"
    r"diagnosis|dx\b|advice|follow[\s-]?up|review|signature|rx\s*$|weight|bp\b|uid|opd|ipd|note)", re.I)
MED_START_RE = re.compile(
    rf"^\s*(?:\(?\d{{1,2}}\s*[\).:\-]\s*)?(?:rx\s*[:\-]?\s*)?"
    rf"(?:(?:{FORMS})\b\.?\s*|(?:medicine|drug|medication)\s*[:\-]\s*)", re.I)
NUMBERED_RE = re.compile(r"^\s*\d{1,2}\s*[\).]\s*[A-Za-z]")
NUM_PREFIX_RE = re.compile(r"^\s*\(?\d{1,2}\s*[\).:\-]\s*")

DOSE_RE = re.compile(
    r"(\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?)\s*(mg|mcg|µg|ug|gm|g|ml|iu|units?|u)\b", re.I)
QTY_RE = re.compile(
    r"\b(\d+(?:\.\d+)?|½|one|two)\s*(tab(?:let)?s?|cap(?:sule)?s?|tsp|teaspoons?|spoons?|puffs?|drops?|sachets?)\b", re.I)

PATTERN_RE = re.compile(
    r"(?<![\d/.\-])([0-9½])\s*[-–—]\s*([0-9½])\s*[-–—]\s*([0-9½])(?:\s*[-–—]\s*([0-9½]))?(?![\d/\-])")
WORD_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
            "seven": 7, "eight": 8, "once": 1, "twice": 2, "thrice": 3}
TIMES_A_DAY_RE = re.compile(
    r"\b(\d+|one|two|three|four|five|six|seven|eight)\s*(?:times?|x)\s*(?:a|per|/)?\s*(?:day|daily)\b", re.I)
WORD_FREQ_RE = re.compile(
    r"\b(once|twice|thrice)\s*(?:a\s*day|daily|per\s*day)\b|\b(od|qd|bd|bid|tds|tid|qid|qds)\b", re.I)
INTERVAL_RE = re.compile(
    r"\bevery\s*(\d+)\s*(?:hours?|hrs?|h)\b|\bq\s*(\d+)\s*h\b|\b(\d+)\s*hourly\b", re.I)
AS_NEEDED_RE = re.compile(r"\b(sos|prn|if needed|as needed|when required|if required)\b", re.I)
BEDTIME_RE = re.compile(r"\b(hs|h\.s\.|at bedtime|bedtime|at night|nocte)\b", re.I)
WEEKLY_RE = re.compile(r"\b(once a week|once weekly|weekly|every week)\b", re.I)
EYE_EAR_RE = re.compile(r"\b(eye|ear|drops?)\b", re.I)

MEAL_RE = re.compile(
    r"(?:(\d+)\s*(?:min(?:ute)?s?)\s*)?\b(before|bef|after|aft)\.?\s+(food|meals?|breakfast|lunch|dinner|eating)\b", re.I)
MEAL_ABBR_RE = re.compile(r"\b(a\.?c\.?|p\.?c\.?)\b", re.I)
DURATION_RE = re.compile(
    r"(?:\bx\s*|×\s*|\bfor\s+|\bduration\s*[:\-]?\s*)(\d+)\s*(days?|d|weeks?|wks?|w|months?|mths?)\b", re.I)
ONGOING_RE = re.compile(r"\b(continue|ongoing|long[\s-]?term|lifelong|indefinitely)\b", re.I)

TIME_COLON_RE = re.compile(r"(?<![\d.])(\d{1,2}):(\d{2})\s*(am|pm)?\b", re.I)
TIME_AMPM_RE = re.compile(r"(?<![\d.:])(\d{1,2})(?:\.(\d{2}))?\s*(am|pm)\b", re.I)
DATE_NUM_RE = re.compile(r"\b(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})\b")
DATE_TXT_RE = re.compile(r"\b(\d{1,2})\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s+(\d{2,4})\b", re.I)

STOP_WORDS = {"before", "after", "with", "once", "twice", "thrice", "daily", "od", "bd", "bid", "tds",
              "tid", "qid", "qds", "at", "for", "x", "every", "sos", "prn", "hs", "in", "morning",
              "night", "evening", "afternoon", "as", "if", "take"}

SLOT_NAMES = ("morning", "afternoon", "evening", "night")
DEFAULT_SLOT_TIMES = {"morning": "08:00", "afternoon": "13:30", "evening": "17:30", "night": "21:30"}


# ------------------------------------------------------------------ helpers

def normalise_time(token):
    """'8 pm', '08:00', '8:30pm' -> '20:00' / '08:00' / '20:30'. None if invalid."""
    token = token.strip().lower().replace(".", ":", 1) if re.search(r"am|pm", token.lower()) else token.strip()
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", token.strip().lower())
    if not m:
        return None
    hour, minute, ampm = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ampm:
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if ampm == "pm" else 0)
    if not (0 <= hour < 24 and 0 <= minute < 60):
        return None
    return f"{hour:02d}:{minute:02d}"


def parse_times_text(text):
    """'08:00, 2 pm; 21:30' -> (['08:00','14:00','21:30'], [invalid tokens])."""
    good, bad = [], []
    for token in re.split(r"[,;/]+|\s{2,}", str(text or "")):
        token = token.strip()
        if not token:
            continue
        value = normalise_time(token)
        if value is None:
            bad.append(token)
        elif value not in good:
            good.append(value)
    return sorted(good), bad


def _parse_date(d, mth, y):
    try:
        y = int(y)
        y = y + 2000 if y < 100 else y
        mth = MONTHS[mth[:3].lower()] if isinstance(mth, str) and not mth.isdigit() else int(mth)
        return date(y, mth, int(d)).isoformat()
    except (ValueError, KeyError):
        return None


def _find_dates(text):
    found = []
    for m in DATE_NUM_RE.finditer(text):
        iso = _parse_date(m.group(1), m.group(2), m.group(3))   # day-first (India)
        if iso:
            found.append((m.start(), m.end(), iso))
    for m in DATE_TXT_RE.finditer(text):
        iso = _parse_date(m.group(1), m.group(2), m.group(3))
        if iso:
            found.append((m.start(), m.end(), iso))
    return sorted(found)


def detect_frequency(text):
    """Return dict: text, per_day, slots, interval, as_needed, weekly, ambiguous."""
    out = {"text": "", "per_day": None, "slots": None, "interval": None,
           "as_needed": False, "weekly": False, "ambiguous": False, "span": None}

    m = PATTERN_RE.search(text)
    if m:
        digits = [g for g in m.groups() if g is not None]
        names = SLOT_NAMES if len(digits) == 4 else ("morning", "afternoon", "night")
        slots = [n for n, d in zip(names, digits) if d != "0"]
        out.update(text="-".join(digits), per_day=len(slots), slots=slots, span=m.span())
        return out

    if WEEKLY_RE.search(text):
        out.update(text=WEEKLY_RE.search(text).group(0), weekly=True)
        return out
    if AS_NEEDED_RE.search(text):
        out.update(text=AS_NEEDED_RE.search(text).group(0), as_needed=True)
        return out

    m = INTERVAL_RE.search(text)
    if m:
        hours = int(next(g for g in m.groups() if g))
        out.update(text=m.group(0), interval=hours, span=m.span())
        if hours and 24 % hours == 0:
            out["per_day"] = 24 // hours
        return out

    m = TIMES_A_DAY_RE.search(text)
    if m:
        raw = m.group(1).lower()
        out.update(text=m.group(0), per_day=int(raw) if raw.isdigit() else WORD_NUM[raw], span=m.span())
        return out

    m = WORD_FREQ_RE.search(text)
    if m:
        word = (m.group(1) or m.group(2)).lower()
        if word in ("od", "qd") and EYE_EAR_RE.search(text):
            out.update(text=m.group(0), ambiguous=True)   # "OD" can mean right eye
            return out
        per_day = {"once": 1, "od": 1, "qd": 1, "twice": 2, "bd": 2, "bid": 2,
                   "thrice": 3, "tds": 3, "tid": 3, "qid": 4, "qds": 4}[word]
        out.update(text=m.group(0), per_day=per_day, span=m.span())
        return out

    m = BEDTIME_RE.search(text)
    if m:
        out.update(text=m.group(0), per_day=1, slots=["night"], span=m.span())
    return out


def detect_meal(text):
    m = MEAL_RE.search(text)
    if m:
        gap, when, what = m.groups()
        when = "Before" if when.lower().startswith("bef") else "After"
        what = what.lower()
        what = "food" if what in ("meal", "meals", "eating") else what
        prefix = f"{gap} min " if gap else ""
        return f"{prefix}{when.lower() if gap else when} {what}".strip()
    if re.search(r"\bwith\s+(?:food|meals?)\b", text, re.I):
        return "With food"
    if re.search(r"\bempty stomach\b", text, re.I):
        return "Empty stomach"
    m = MEAL_ABBR_RE.search(text)
    if m:
        return "Before food" if m.group(1).lower().startswith("a") else "After food"
    if BEDTIME_RE.search(text):
        return "At bedtime"
    return ""


def detect_times(text):
    """Explicit clock times written in the prescription (never invented)."""
    cleaned = re.sub(r"\ba\.m\.", "am", text, flags=re.I)
    cleaned = re.sub(r"\bp\.m\.", "pm", cleaned, flags=re.I)
    cleaned = DOSE_RE.sub(" ", cleaned)
    for s, e, _ in reversed(_find_dates(cleaned)):
        cleaned = cleaned[:s] + " " + cleaned[e:]

    hits = []
    for m in TIME_COLON_RE.finditer(cleaned):
        hits.append((m.start(), normalise_time(m.group(0))))
    for m in TIME_AMPM_RE.finditer(cleaned):
        token = f"{m.group(1)}:{m.group(2) or '00'} {m.group(3)}"
        hits.append((m.start(), normalise_time(token)))
    times = []
    for _, value in sorted(hits):
        if value and value not in times:
            times.append(value)
    return times


def _slots_for_single_dose(text, meal):
    probe = f"{text} {meal}".lower()
    if re.search(r"\b(night|bedtime|dinner|hs)\b", probe):
        return ["night"]
    if "lunch" in probe or "afternoon" in probe:
        return ["afternoon"]
    return ["morning"]


# ------------------------------------------------------------- block parsing

def _split_blocks(lines):
    blocks, current = [], None
    for line in lines:
        text = line["text"].strip()
        if not text:
            continue
        if HEADER_RE.match(text) and not MED_START_RE.match(text):
            current = None
            continue
        starts = bool(MED_START_RE.match(text) or NUMBERED_RE.match(text))
        if not starts and DOSE_RE.search(text) and (
                PATTERN_RE.search(text) or WORD_FREQ_RE.search(text) or TIMES_A_DAY_RE.search(text)):
            starts = True
        if starts:
            current = {"lines": [line]}
            blocks.append(current)
        elif current is not None:
            current["lines"].append(line)
    return blocks


def _extract_name(first_line):
    text = MED_START_RE.sub("", first_line, count=1)
    text = NUM_PREFIX_RE.sub("", text, count=1)
    text = re.split(r"[\(\[]", text)[0]
    words = []
    for token in text.split():
        bare = token.strip(".,:;").lower()
        if not bare or bare[0].isdigit() or bare in STOP_WORDS:
            break
        words.append(token.strip(".,:;"))
        if len(words) == 4:
            break
    name = " ".join(words).strip()
    return name.title() if name.isupper() else name


def _keyed(block_text, label):
    m = re.search(rf"(?im)^\s*{label}\s*[:\-]\s*(.+)$", block_text)
    return m.group(1).strip() if m else ""


def parse_prescription(lines, slot_times=None, today=None):
    """
    lines: list of {"text", "confidence", "needs_review"} from the OCR engine.
    Returns list of row dicts (see ROW_KEYS) for the patient review table.
    """
    slot_times = {**DEFAULT_SLOT_TIMES, **(slot_times or {})}
    today = today or date.today()
    rows = []

    for block in _split_blocks(lines):
        texts = [l["text"] for l in block["lines"]]
        text = "\n".join(texts)
        flat = " ".join(texts)
        notes, include = [], True
        low_conf = any(l.get("needs_review") for l in block["lines"])
        if low_conf:
            notes.append("Low OCR confidence: check the name, dose and times.")

        name = _extract_name(texts[0])
        keyed_name = _keyed(text, r"(?:medicine|drug|medication)")
        if not name and keyed_name:
            name = _extract_name(keyed_name)
        if not name:
            notes.append("Medicine name could not be read.")

        # dosage
        d = DOSE_RE.search(flat)
        dosage = ""
        if d:
            dosage = re.sub(r"\s+", " ", d.group(0)).strip()
            q = QTY_RE.search(flat)
            if q:
                dosage += f", {q.group(0).strip()}"
        else:
            keyed = _keyed(text, "dos(?:e|age)")
            if keyed:
                notes.append(f'Dosage text "{keyed}" could not be understood; enter it from the prescription.')

        meal = detect_meal(flat) or ""
        keyed_meal = _keyed(text, r"(?:instruction|instructions|direction|directions)")
        if not meal and keyed_meal:
            meal = detect_meal(keyed_meal)

        freq = detect_frequency(flat)
        explicit = detect_times(flat)

        # duration / dates
        duration = None
        m = DURATION_RE.search(flat)
        if m:
            n, unit = int(m.group(1)), m.group(2).lower()
            if unit.startswith("w"):
                duration = n * 7
            elif unit.startswith("m"):
                duration = n * 30
                notes.append("1 month was counted as 30 days.")
            else:
                duration = n
        start = end = ""
        for s, e, iso in _find_dates(flat):
            before = flat[max(0, s - 14):s].lower()
            if re.search(r"(start|from|begin)", before) and not start:
                start = iso
            elif re.search(r"(end|till|until|to\b)", before) and not end:
                end = iso
            else:
                notes.append("A date was found but not recognised as a start or end date.")
        if duration and not end:
            if not start:
                start = today.isoformat()
                notes.append("Start date is not on the prescription; counted from today.")
            end = (date.fromisoformat(start) + timedelta(days=duration - 1)).isoformat()

        # times
        times, origin = [], "none"
        if freq["as_needed"]:
            include = False
            notes.append("Taken only when needed: no scheduled reminder was created.")
        elif freq["weekly"]:
            include = False
            notes.append("Weekly dosing is not supported by daily reminders.")
        elif freq["ambiguous"]:
            notes.append('"OD" can mean once daily or right eye; set the times yourself.')
        elif freq["interval"] and not freq["per_day"]:
            notes.append(f"Every {freq['interval']} hours does not divide a day evenly; enter the times.")
        elif freq["interval"] and len(explicit) == 1:
            h, mi = map(int, explicit[0].split(":"))
            times = sorted({f"{(h + k * freq['interval']) % 24:02d}:{mi:02d}"
                            for k in range(24 // freq["interval"])})
            origin = "prescription"
            notes.append(f"Every {freq['interval']} hours, starting from {explicit[0]}.")
        elif explicit:
            times, origin = explicit, "prescription"
            if freq["per_day"] and freq["per_day"] != len(explicit):
                notes.append(f"Prescription says {freq['per_day']} doses a day but {len(explicit)} "
                             f"time(s) were found: check.")
        elif freq["per_day"] and freq["per_day"] <= 4:
            slots = freq["slots"]
            if not slots:
                n = freq["per_day"]
                slots = (_slots_for_single_dose(flat, meal) if n == 1 else
                         ["morning", "night"] if n == 2 else
                         ["morning", "afternoon", "night"] if n == 3 else list(SLOT_NAMES))
            times = sorted(slot_times[s] for s in slots)
            origin = "meal_settings"
            notes.append("No clock times on the prescription. Times were set from your usual "
                         "meal times (Reminders & Contacts). Please confirm them.")
        elif freq["per_day"]:
            notes.append(f"{freq['per_day']} doses a day: no clock times were found. Enter all times.")
        else:
            notes.append("Frequency could not be understood. Enter the times from the prescription.")

        if freq["interval"] and freq["interval"] not in (0,) and not times and not freq["as_needed"] \
                and freq["per_day"] and len(explicit) != 1:
            notes.append("Enter the first dose time so the other times can be filled in.")

        rows.append({
            "include": include and bool(name),
            "medicine": name,
            "dosage": dosage,
            "frequency": freq["text"],
            "meal": meal,
            "times": ", ".join(times),
            "duration_days": duration,
            "start_date": start,
            "end_date": end,
            "notes": " ".join(dict.fromkeys(notes)),
            "times_origin": origin,
        })
    return rows


# ----------------------------------------------------------------- validation

def validate_row(row):
    """
    Check one (possibly patient-edited) row.
    Returns (blocking, warnings). Blocking problems stop the save.
    """
    blocking, warnings = [], []
    name = str(row.get("medicine") or "").strip()
    label = name or "Unnamed row"

    if not name:
        blocking.append("Medicine name is missing.")

    times, bad = parse_times_text(row.get("times"))
    if bad:
        blocking.append(f"{label}: time(s) not understood: {', '.join(bad)}. Use e.g. 08:00 or 8 pm.")
    elif not times:
        blocking.append(f"{label}: add at least one reminder time (or untick Include).")

    start, end = str(row.get("start_date") or "").strip(), str(row.get("end_date") or "").strip()
    parsed = {}
    for key, value in (("Start", start), ("End", end)):
        if value:
            try:
                parsed[key] = date.fromisoformat(value)
            except ValueError:
                blocking.append(f"{label}: {key.lower()} date must look like 2026-12-31.")
    if len(parsed) == 2 and parsed["End"] < parsed["Start"]:
        blocking.append(f"{label}: end date is before the start date.")

    if not str(row.get("dosage") or "").strip():
        warnings.append(f"{label}: no dosage entered.")
    if not str(row.get("meal") or "").strip():
        warnings.append(f"{label}: no before/after-food instruction entered.")
    return blocking, warnings


def row_to_schedule(row):
    times, _ = parse_times_text(row.get("times"))
    duration = row.get("duration_days")
    try:
        duration = int(duration) if duration not in (None, "") and duration == duration else None
    except (TypeError, ValueError):
        duration = None
    return {
        "name": str(row["medicine"]).strip(),
        "dosage": str(row.get("dosage") or "").strip(),
        "frequency_text": str(row.get("frequency") or "").strip(),
        "meal_instruction": str(row.get("meal") or "").strip(),
        "duration_days": duration,
        "start_date": str(row.get("start_date") or "").strip(),
        "end_date": str(row.get("end_date") or "").strip(),
        "notes": str(row.get("notes") or "").strip(),
        "times": times,
    }
