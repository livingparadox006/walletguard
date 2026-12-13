"""SMTP delivery with file-mode fallback (.eml files)."""
from __future__ import annotations

import os
import smtplib
import uuid
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

from app.config import (
    SMTP_MODE, SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, EMAIL_TO,
)


def _outbox_dir() -> Path:
    base = os.environ.get("WALLETGUARD_OUTBOX", "data/outbox")
    p = Path(base)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _default_to():
    return EMAIL_TO or "walletguard@localhost"


def build_message(subject, text, html=None, to=None, sender="walletguard@localhost"):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to or _default_to()
    msg.set_content(text or "")
    if html:
        msg.add_alternative(html, subtype="html")
    return msg


def send_email(subject, text=None, html=None, to=None, mode=None, sender="walletguard@localhost"):
    """Send an email. Returns dict with status/path. Credentials never logged."""
    mode = (mode or SMTP_MODE or "file").lower()
    msg = build_message(subject, text, html, to, sender)
    if mode == "file":
        outbox = _outbox_dir()
        name = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')}_{uuid.uuid4().hex[:8]}.eml"
        path = outbox / name
        path.write_text(msg.as_string(), encoding="utf-8")
        return {"status": "file", "path": str(path)}
    # smtp mode
    host = SMTP_HOST
    port = SMTP_PORT
    if not host:
        # fallback to file if not configured
        outbox = _outbox_dir()
        name = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')}_{uuid.uuid4().hex[:8]}.eml"
        path = outbox / name
        path.write_text(msg.as_string(), encoding="utf-8")
        return {"status": "file", "path": str(path)}
    try:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.starttls()
            if SMTP_USER:
                server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        return {"status": "sent", "path": None}
    except Exception as e:
        return {"status": "error", "error": str(e)}


# aliases
send = send_email
send_message = send_email


class SMTP:
    def __init__(self, mode=None):
        self.mode = mode

    def send(self, subject, text=None, html=None, to=None):
        return send_email(subject, text, html, to, mode=self.mode)


class SMTPClient(SMTP):
    pass
