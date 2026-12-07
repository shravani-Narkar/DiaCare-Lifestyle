"""
Background reminder worker.  Run it in its own terminal / Render worker:

    python worker.py

It does not need the website to be open. It reads the confirmed schedule from
the shared database and sends push / email reminders.
"""
import logging
import os
import time

from dotenv import load_dotenv

load_dotenv()

from database.db import init_db                                  # noqa: E402
from Routine_Manager.reminder_engine import process_due           # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
log = logging.getLogger("diacare.worker")


def main():
    init_db()
    interval = int(os.getenv("WORKER_INTERVAL_SECONDS", "30"))
    log.info("Reminder worker started (checking every %ss).", interval)
    while True:
        try:
            counts = process_due()
            if any(counts.values()):
                log.info("Sent: %s", counts)
        except Exception as error:      # keep the worker alive
            log.error("Cycle failed: %s", type(error).__name__)
        time.sleep(interval)


if __name__ == "__main__":
    main()