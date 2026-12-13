"""Desktop notifications with fallback to log + in-page toast."""
from __future__ import annotations

import os
import shutil
import subprocess
from datetime import datetime, timezone

_TOASTS = []


def _log_path() -> str:
    base = os.environ.get("WALLETGUARD_DESKTOP_LOG", "data/desktop.log")
    os.makedirs(os.path.dirname(base) if os.path.dirname(base) else ".", exist_ok=True)
    return base


def notify(title, body=""):
    if shutil.which("notify-send"):
        try:
            subprocess.run(["notify-send", title, body], check=False)
            return {"method": "notify-send", "ok": True}
        except Exception as e:
            pass
    # fallback
    path = _log_path()
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now(timezone.utc).isoformat()} {title}: {body}\n")
    toast = {"title": title, "body": body, "created_at": datetime.now(timezone.utc).isoformat()}
    _TOASTS.append(toast)
    return {"method": "fallback", "ok": True, "log": path, "toast": toast}


# aliases
notify_desktop = notify
desktop_notify = notify


def get_toasts():
    return list(_TOASTS)


def clear_toasts():
    _TOASTS.clear()
