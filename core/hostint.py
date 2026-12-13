"""Host integrity checks."""
from __future__ import annotations

import os
import hashlib
import json
from datetime import datetime, timezone


def _tracer_pid() -> int:
    try:
        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("TracerPid:"):
                    return int(line.split()[1])
    except Exception:
        return 0
    return 0


def _env_check() -> dict:
    env = {}
    for k in ("LD_PRELOAD", "LD_AUDIT"):
        v = os.environ.get(k)
        if v:
            env[k] = v
    return env


def _suspicious_maps() -> list[str]:
    out = []
    try:
        with open("/proc/self/maps") as f:
            for line in f:
                if (".so" in line) and ("/tmp" in line or "/dev/shm" in line):
                    parts = line.split()
                    if parts:
                        out.append(parts[-1])
    except Exception:
        pass
    return list(set(out))


def _app_tamper(manifest_path: str = "data/manifest.json") -> bool:
    if not os.path.exists(manifest_path):
        return False
    try:
        with open(manifest_path) as f:
            manifest = json.load(f)
    except Exception:
        return True
    # normalize: support dict path->hash or {"files":[{"path":..,"sha256":..}]}
    items = []
    if isinstance(manifest, dict):
        if "files" in manifest and isinstance(manifest["files"], list):
            for e in manifest["files"]:
                items.append((e.get("path"), e.get("sha256")))
        else:
            items = list(manifest.items())
    elif isinstance(manifest, list):
        for e in manifest:
            items.append((e.get("path"), e.get("sha256")))
    for path, expected in items:
        if not path or not expected:
            continue
        if not os.path.exists(path):
            return True
        h = hashlib.sha256(open(path, "rb").read()).hexdigest()
        if h != expected:
            return True
    return False


def _config_tamper(conn) -> bool:
    # Simple: recompute a checksum of allowlist and compare to stored meta
    try:
        rows = conn.execute("SELECT address, label FROM allowlist ORDER BY address").fetchall()
        blob = "".join(f"{r[0]}{r[1]}" for r in rows).encode()
        cur = hashlib.sha256(blob).hexdigest()
        stored = conn.execute("SELECT value FROM meta WHERE key='allowlist_checksum'").fetchone()
        if stored is None:
            conn.execute("INSERT INTO meta (key, value) VALUES ('allowlist_checksum', ?)", (cur,))
            conn.commit()
            return False
        return stored[0] != cur
    except Exception:
        return False


def _clock_sanity(conn) -> bool:
    try:
        from core.state import StateMachine
        sm = StateMachine(conn)
        last = sm._last_audit_ts()
        if last is None:
            return True
        return datetime.now(timezone.utc) >= last
    except Exception:
        return True


def run_host_checks(conn=None) -> dict:
    env_vars = _env_check()
    hc = {
        "debugger": {"tracer_pid": _tracer_pid()},
        "env_injection": {"env": env_vars},
        "suspicious_maps": {"writable_so": _suspicious_maps()},
        "app_tamper": {"tampered": _app_tamper()},
        "config_tamper": {"tampered": _config_tamper(conn) if conn is not None else False},
    }
    if conn is not None:
        hc["clock_ok"] = _clock_sanity(conn)
    return hc


# Backwards compat alias
def host_checks(conn=None) -> dict:
    return run_host_checks(conn)