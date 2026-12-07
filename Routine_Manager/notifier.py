"""
Delivery channels: email (SMTP) and Web Push (VAPID).

Credentials come ONLY from environment variables. Message content is never
written to logs. Delivery depends on the device, browser permission, OS
battery settings and network, so it is best-effort, not alarm-clock reliable.
"""
import json
import logging
import os
import smtplib
from email.message import EmailMessage

from database.db import list_subscriptions, remove_subscription

log = logging.getLogger("diacare.notify")


def email_configured():
    return all(os.getenv(k) for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD"))


def push_configured():
    return all(os.getenv(k) for k in ("VAPID_PRIVATE_KEY", "VAPID_PUBLIC_KEY"))


def send_email(to_address, subject, body):
    """Returns (ok, error_text)."""
    if not email_configured():
        return False, "Email is not configured (SMTP_* variables missing)."
    if not to_address or "@" not in to_address:
        return False, "Invalid recipient address."
    try:
        sender = os.getenv("SMTP_FROM") or os.getenv("SMTP_USER")
        port = int(os.getenv("SMTP_PORT", "465"))
        message = EmailMessage()
        message["From"], message["To"], message["Subject"] = sender, to_address, subject
        message.set_content(body)
        if port == 465:
            with smtplib.SMTP_SSL(os.environ["SMTP_HOST"], port, timeout=20) as server:
                server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
                server.send_message(message)
        else:
            with smtplib.SMTP(os.environ["SMTP_HOST"], port, timeout=20) as server:
                server.starttls()
                server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
                server.send_message(message)
        return True, ""
    except Exception as error:
        log.warning("Email send failed: %s", type(error).__name__)
        return False, f"{type(error).__name__}"


def send_push_to_all(title, body, url="/"):
    """Send a Web Push to every registered device. Returns (sent, failed)."""
    if not push_configured():
        return 0, 0
    from pywebpush import WebPushException, webpush

    payload = json.dumps({"title": title, "body": body, "url": url})
    sent = failed = 0
    for sub in list_subscriptions():
        try:
            webpush(
                subscription_info={"endpoint": sub["endpoint"],
                                   "keys": {"p256dh": sub["p256dh"], "auth": sub["auth"]}},
                data=payload,
                vapid_private_key=os.environ["VAPID_PRIVATE_KEY"],
                vapid_claims={"sub": os.getenv("VAPID_SUBJECT", "mailto:admin@example.com")},
                ttl=3600,
            )
            sent += 1
        except WebPushException as error:
            failed += 1
            status = getattr(error.response, "status_code", None)
            if status in (404, 410):          # device unsubscribed / expired
                remove_subscription(sub["endpoint"])
            log.warning("Push failed (status %s)", status)
        except Exception as error:
            failed += 1
            log.warning("Push failed: %s", type(error).__name__)
    return sent, failed
