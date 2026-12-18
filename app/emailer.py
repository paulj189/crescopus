"""Sending emails through SendGrid, or Resend as an alternative (same as Crescontent).
Uses whichever key is set, SendGrid first. With neither, emails are skipped and logged,
so local runs and tests never send anything.

Password reset and sign-up confirmation emails are sent by Supabase Auth itself; this
module sends Crescopus's own emails (password-changed notices, and attention emails via app/attention.py)."""
import os
import re

import requests
from flask import current_app

DEFAULT_FROM = "Crescopus <info@crescodigo.com>"


def _sender():
    """("Crescopus", "info@crescodigo.com") from EMAIL_FROM."""
    raw = os.environ.get("EMAIL_FROM", "").strip() or DEFAULT_FROM
    m = re.match(r"\s*(.*?)\s*<([^>]+)>\s*$", raw)
    return (m.group(1), m.group(2)) if m else ("", raw)


def _sendgrid(key, to, subject, text, html, http):
    name, address = _sender()
    content = [{"type": "text/plain", "value": text}] + ([{"type": "text/html", "value": html}] if html else [])
    return http.post("https://api.sendgrid.com/v3/mail/send",
                     headers={"Authorization": f"Bearer {key}"},
                     json={"personalizations": [{"to": [{"email": to}]}],
                           "from": {"email": address, **({"name": name} if name else {})},
                           "subject": subject, "content": content,
                           # Service emails: no click-tracking rewrites of our links, no open-tracking pixel.
                           "tracking_settings": {"click_tracking": {"enable": False, "enable_text": False},
                                                 "open_tracking": {"enable": False}}},
                     timeout=10)


def _resend(key, to, subject, text, html, http):
    name, address = _sender()
    return http.post("https://api.resend.com/emails",
                     headers={"Authorization": f"Bearer {key}"},
                     json={"from": f"{name} <{address}>" if name else address, "to": [to],
                           "subject": subject, "text": text, **({"html": html} if html else {})},
                     timeout=10)


def send(to, subject, text, html=None, http=requests):
    """True if the email service accepted the email. Never raises."""
    sendgrid, resend = os.environ.get("SENDGRID_API_KEY"), os.environ.get("RESEND_API_KEY")
    if not to or not (sendgrid or resend):
        current_app.logger.info("Email not sent (no email key or address): %s", subject)
        return False
    try:
        resp = (_sendgrid(sendgrid, to, subject, text, html, http) if sendgrid
                else _resend(resend, to, subject, text, html, http))
        ok = 200 <= resp.status_code < 300
        why = "" if ok else f"{resp.status_code} {(resp.text or '')[:300]}"
    except requests.RequestException as exc:
        ok, why = False, repr(exc)
    if not ok:
        current_app.logger.warning("Email to %s failed (%s): %s", to, why, subject)
    return ok
