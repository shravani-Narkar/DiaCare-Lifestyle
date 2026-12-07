"""
Routine Manager tests.   Run from the project root:   python -m tests.test_routine
Uses a temporary database; never touches your real data.
"""
import os
import sys
import tempfile
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD"):
    os.environ[k] = "x"                      # pretend email is configured
os.environ["SMTP_PORT"] = "465"

from database import db                                        # noqa: E402
from Routine_Manager import notifier, reminder_engine           # noqa: E402
from Routine_Manager.parser import (                            # noqa: E402
    parse_prescription, parse_times_text, row_to_schedule, validate_row)

IST = ZoneInfo("Asia/Kolkata")
passed = failed = 0


def check(name, condition):
    global passed, failed
    if condition:
        passed += 1
        print(f"  PASS  {name}")
    else:
        failed += 1
        print(f"  FAIL  {name}")


def lines(text):
    return [{"text": t, "confidence": 95, "needs_review": False} for t in text.strip().split("\n")]


print("Parser")
rows = parse_prescription(lines("""
1) Tab. Metformin 500 mg 1-0-1 after food x 30 days
2) Tab Telmisartan 40 mg at 6:00, 8:00, 10:00, 12:00, 14:00, 16:00
3) Tab Paracetamol 650mg SOS
4) Cap Vitamin D3 60000 IU once a week
"""), today=date(2026, 12, 6))
check("4 medicines found", len(rows) == 4)
check("1-0-1 gives 2 suggested times", rows[0]["times"] == "08:00, 21:30")
check("suggested times are labelled", "Please confirm" in rows[0]["notes"])
check("duration 30d -> end date", rows[0]["end_date"] == "2027-01-04")
check("six explicit times -> six reminders", len(parse_times_text(rows[1]["times"])[0]) == 6)
check("SOS not auto-scheduled", rows[2]["include"] is False and rows[2]["times"] == "")
check("weekly not auto-scheduled", rows[3]["include"] is False)
check("unresolved row is blocked", len(validate_row(rows[2])[0]) > 0)
check("bad time is blocked", len(validate_row({**rows[0], "times": "25:99"})[0]) > 0)
check("unreadable dose never invented",
      parse_prescription(lines("Medicine: TEST A\nDosage: TEST DOSAGE"))[0]["dosage"] == "")

print("Saving and duplicate prevention")
db.init_db()
r0 = row_to_schedule(rows[0]); r1 = row_to_schedule(rows[1])
s1 = db.save_schedule([r0, r1])
check("created 2 medicines, 8 reminders", s1 == {"created": 2, "updated": 0, "daily_reminders": 8})
s2 = db.save_schedule([r0, r1])
check("saving again updates, no duplicates", s2["created"] == 0 and len(db.list_medicines()) == 2)
r0b = dict(r0, times=["08:00", "13:00", "21:30"])
db.save_schedule([r0b])
metformin = [m for m in db.list_medicines() if m["name"] == "Metformin"][0]
check("editing times syncs (no leftovers)", metformin["times"] == ["08:00", "13:00", "21:30"])

print("Reminder engine")
db.set_settings({"patient_email": "me@example.com", "nominee_enabled": "1",
                 "nominee_email": "fam@example.com", "nominee_mode": "every_dose"})
sent = []
notifier.send_email = lambda to, subject, body: (sent.append((to, subject)) or (True, ""))
reminder_engine.send_email = notifier.send_email
start = db.list_medicines()
for m in start:   # make the schedule active today
    pass
today = datetime.now(IST).date()
db.save_schedule([dict(r0b, start_date="", end_date="")])
now = datetime(today.year, today.month, today.day, 8, 5, tzinfo=IST)
c1 = reminder_engine.process_due(now)
check("08:00 dose: patient + nominee emailed", c1["email"] >= 1 and c1["nominee"] >= 1)
n = len(sent)
c2 = reminder_engine.process_due(now)
check("second run (worker restart) sends nothing", len(sent) == n and sum(c2.values()) == 0)
db.save_schedule([dict(r0b, dosage=r0b["dosage"])])
reminder_engine.process_due(now)
check("editing schedule does not re-send", len(sent) == n)
late = datetime(today.year, today.month, today.day, 18, 30, tzinfo=IST)
before = len(sent)
reminder_engine.process_due(late)
check("old reminders are not sent hours late", len(sent) == before)

print("Missed-dose nominee mode")
db.set_settings({"nominee_mode": "missed_only"})
sent.clear()
t = datetime(today.year, today.month, today.day, 13, 40, tzinfo=IST)   # 13:00 dose, +40 min
reminder_engine.process_due(t)
check("nominee told when dose not marked", any(to == "fam@example.com" for to, _ in sent))

print("Check-up reminders")
db.upsert_appointment("HbA1c Test", today.isoformat(), "09:00", "app_default_90d")
db.upsert_appointment("HbA1c Test", today.isoformat(), "09:00", "app_default_90d")
check("one reminder per check-up type", len(db.list_appointments()) == 1)

print("Adherence")
db.mark_dose_taken(metformin["id"], "08:00", today.isoformat())
a = db.adherence_summary(today, "23:59", days=1)
check("adherence counts taken doses", a is not None and a["taken"] == 1 and a["expected"] >= 3)

print("PWA server")
from pwa_server.app import app                                  # noqa: E402
c = app.test_client()
check("manifest served", c.get("/manifest.webmanifest").status_code == 200)
sw = c.get("/sw.js")
check("service worker scope header", sw.headers.get("Service-Worker-Allowed") == "/")
check("bad subscription rejected", c.post("/api/subscribe", json={}).status_code == 400)
ok = c.post("/api/subscribe", json={"endpoint": "https://push.example/abc", "keys": {"p256dh": "k", "auth": "a"}})
check("subscription stored", ok.status_code == 200 and len(db.list_subscriptions()) == 1)
os.environ["PWA_SETUP_CODE"] = "secret"
check("wrong setup code refused", c.post("/api/subscribe", json={}).status_code == 403)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
