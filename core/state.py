"""Lockdown state machine: NORMAL -> SUSPICIOUS -> LOCKDOWN."""
from __future__ import annotations

import hmac
import secrets
import sqlite3
import hashlib
from collections import deque
from datetime import datetime, timedelta, timezone
from enum import Enum

from core.audit import AuditChain


class State(Enum):
    NORMAL = "NORMAL"
    SUSPICIOUS = "SUSPICIOUS"
    LOCKDOWN = "LOCKDOWN"


LOCKDOWN_HOURS = 24
CLEARANCE_MINUTES = 15
SUSPICIOUS_AUTO_RECOVER_MINUTES = 30
REPEATED_LOW_THRESHOLD = 3
REPEATED_LOW_WINDOW_MINUTES = 10

# Clearance attempt limiting: the first N failures are free, then the
# lockout doubles from CLEARANCE_LOCK_BASE_SECONDS up to the max.
CLEARANCE_MAX_FREE_ATTEMPTS = 5
CLEARANCE_LOCK_BASE_SECONDS = 30
CLEARANCE_LOCK_MAX_SECONDS = 3600

# Salt used by releases before per-installation salts; kept only to
# migrate an existing recovery-code hash on first use.
LEGACY_RECOVERY_SALT = b"walletguard"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_iso(s: str | None) -> datetime | None:
    if s is None:
        return None
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        return None


class StateMachine:
    def __init__(self, conn: sqlite3.Connection, lockdown_hours: int = LOCKDOWN_HOURS):
        self.conn = conn
        self.audit = AuditChain(conn)
        self.lockdown_hours = lockdown_hours
        self._low_events: deque = deque()
        self._ensure_row()

    def _ensure_row(self):
        row = self.conn.execute("SELECT id FROM state WHERE id=1").fetchone()
        if row is None:
            self.conn.execute(
                "INSERT INTO state (id, current, reason, since) VALUES (1, 'NORMAL', 'init', ?)",
                (_now().isoformat(),),
            )
            self.conn.commit()

    # -- meta helpers -------------------------------------------------
    def _meta_get(self, key: str) -> str | None:
        row = self.conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def _meta_set(self, key: str, value: str):
        self.conn.execute(
            "INSERT INTO meta (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
        self.conn.commit()

    def _raw_current(self) -> State:
        row = self.conn.execute("SELECT current FROM state WHERE id=1").fetchone()
        return State(row[0])

    def _auto_expire(self):
        if self._raw_current() != State.LOCKDOWN:
            return
        row = self.conn.execute("SELECT expires_at FROM state WHERE id=1").fetchone()
        exp = _parse_iso(row[0] if row else None)
        if exp and _now() >= exp:
            old = State.LOCKDOWN
            reason = f"lockdown expired ({self.lockdown_hours}h)"
            self.conn.execute(
                "UPDATE state SET current='NORMAL', reason=?, trigger_rule=NULL, "
                "since=?, expires_at=NULL WHERE id=1",
                (reason, _now().isoformat()),
            )
            self.audit.append(old.value, State.NORMAL.value, reason, None, "system", None)
            self.conn.commit()

    def current(self) -> State:
        self._auto_expire()
        return self._raw_current()

    def _set(self, new_state: State, reason: str, trigger_rule: str | None = None,
             actor: str = "system", expires_at: datetime | None = None):
        old = self._raw_current()
        self.conn.execute(
            "UPDATE state SET current=?, reason=?, trigger_rule=?, since=?, expires_at=? WHERE id=1",
            (new_state.value, reason, trigger_rule, _now().isoformat(),
             expires_at.isoformat() if expires_at else None),
        )
        self.audit.append(old.value, new_state.value, reason, trigger_rule, actor,
                          expires_at.isoformat() if expires_at else None)
        self.conn.commit()

    def is_signing_allowed(self) -> tuple[bool, str]:
        st = self.current()
        if st == State.LOCKDOWN:
            # current() already auto-expired a past deadline, so reaching
            # here means the lockdown is still active (or has no deadline).
            return False, f"LOCKDOWN: signing frozen for {self.lockdown_hours} hours"
        return True, ""

    def _last_audit_ts(self) -> datetime | None:
        row = self.conn.execute(
            "SELECT created_at FROM state_transitions ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if not row or not row[0]:
            return None
        return _parse_iso(row[0])

    def _clock_rollback(self) -> bool:
        last = self._last_audit_ts()
        if last is None:
            return False
        return _now() < last

    def on_findings(self, findings: list, actor: str = "system"):
        if self._clock_rollback():
            st = self._raw_current()
            if st != State.LOCKDOWN:
                exp = _now() + timedelta(hours=self.lockdown_hours)
                self._set(State.LOCKDOWN, "clock rollback detected", "WG-CLOCK",
                          actor, exp)
            return

        if not findings:
            st = self.current()
            if st == State.SUSPICIOUS:
                row = self.conn.execute("SELECT since FROM state WHERE id=1").fetchone()
                since = _parse_iso(row[0] if row else None)
                if since and (_now() - since).total_seconds() >= SUSPICIOUS_AUTO_RECOVER_MINUTES * 60:
                    self._set(State.NORMAL, "no findings for 30min, auto-recover")
            return

        now = _now()
        for f in findings:
            if getattr(f, "severity", None) == "LOW":
                self._low_events.append(now)
        cutoff = now - timedelta(minutes=REPEATED_LOW_WINDOW_MINUTES)
        while self._low_events and self._low_events[0] < cutoff:
            self._low_events.popleft()
        if len(self._low_events) >= REPEATED_LOW_THRESHOLD:
            st = self.current()
            if st == State.NORMAL:
                self._set(State.SUSPICIOUS, "repeated LOW findings", None, actor)

        max_sev = max((f.severity for f in findings), key=lambda s: _sev_rank(s))
        st = self.current()

        if max_sev == "CRITICAL":
            if st != State.LOCKDOWN:
                exp = _now() + timedelta(hours=self.lockdown_hours)
                self._set(State.LOCKDOWN, "CRITICAL finding",
                          getattr(findings[0], "rule_id", None), actor, exp)
        elif max_sev in ("HIGH", "MEDIUM"):
            if st == State.NORMAL:
                self._set(State.SUSPICIOUS, f"{max_sev} finding", None, actor)

    # -- recovery code / clearance ------------------------------------
    def _recovery_salt(self) -> tuple[bytes, bool]:
        """Return (salt, created_now) for the recovery-code hash."""
        stored = self._meta_get("recovery_salt")
        if stored:
            try:
                return bytes.fromhex(stored), False
            except ValueError:
                pass
        salt = secrets.token_bytes(16)
        self._meta_set("recovery_salt", salt.hex())
        return salt, True

    @staticmethod
    def _hash_code(code: str, salt: bytes) -> str:
        return hashlib.scrypt(code.encode(), salt=salt, n=16384, r=8, p=1).hex()

    def _register_clearance_failure(self) -> str:
        try:
            count = int(self._meta_get("clearance_fail_count") or 0)
        except ValueError:
            count = 0
        count += 1
        self._meta_set("clearance_fail_count", str(count))
        if count <= CLEARANCE_MAX_FREE_ATTEMPTS:
            return "invalid recovery code"
        exponent = count - CLEARANCE_MAX_FREE_ATTEMPTS - 1
        delay = min(CLEARANCE_LOCK_BASE_SECONDS * (2 ** exponent),
                    CLEARANCE_LOCK_MAX_SECONDS)
        until = (_now() + timedelta(seconds=delay)).isoformat()
        self._meta_set("clearance_locked_until", until)
        return f"invalid recovery code; clearance locked for {delay}s"

    def _reset_clearance_failures(self):
        self.conn.execute(
            "DELETE FROM meta WHERE key IN ('clearance_fail_count', 'clearance_locked_until')")
        self.conn.commit()

    def request_clearance(self, code: str, reason: str) -> tuple[bool, str]:
        st = self.current()
        if st != State.LOCKDOWN:
            return False, "not in lockdown"
        now = _now()

        # attempt lockout (persisted across restarts)
        locked_until = _parse_iso(self._meta_get("clearance_locked_until"))
        if locked_until is not None and now < locked_until:
            remaining = int((locked_until - now).total_seconds()) + 1
            return False, f"clearance locked for {remaining}s after repeated failures"

        # fail closed: the cooldown can only be enforced with a valid timestamp
        row2 = self.conn.execute("SELECT since FROM state WHERE id=1").fetchone()
        since = _parse_iso(row2[0] if row2 else None)
        if since is None:
            return False, "clearance refused: lockdown timestamp missing or unparseable"
        if since > now:
            return False, "clearance refused: lockdown timestamp is in the future (clock rollback)"
        elapsed = (now - since).total_seconds()
        if elapsed < CLEARANCE_MINUTES * 60:
            remaining = CLEARANCE_MINUTES * 60 - elapsed
            return False, f"cool-down: {int(remaining)}s remaining"

        stored = self.conn.execute(
            "SELECT value FROM meta WHERE key='recovery_code_hash'").fetchone()
        if not stored:
            return False, "no recovery code configured"
        salt, salt_created = self._recovery_salt()
        code_hash = self._hash_code(code, salt)
        matched = hmac.compare_digest(code_hash, stored[0])
        if not matched and salt_created:
            # one-time upgrade of a hash made with the legacy fixed salt
            legacy_hash = self._hash_code(code, LEGACY_RECOVERY_SALT)
            if hmac.compare_digest(legacy_hash, stored[0]):
                self._meta_set("recovery_code_hash", code_hash)
                matched = True
        if not matched:
            return False, self._register_clearance_failure()
        self._reset_clearance_failures()
        self._set(State.NORMAL, f"early clearance: {reason}", actor="human")
        return True, "cleared"

    def set_recovery_code(self, code: str):
        salt, _ = self._recovery_salt()
        h = self._hash_code(code, salt)
        self.conn.execute(
            "INSERT INTO meta (key, value) VALUES ('recovery_code_hash', ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (h,))
        self.conn.commit()
        self._reset_clearance_failures()

    def advance_clock(self, hours: int) -> bool:
        """Dev-only: move the lockdown deadline closer by ``hours`` (0..24)."""
        try:
            hours = int(hours)
        except (TypeError, ValueError):
            raise ValueError(f"hours must be an integer, got {hours!r}")
        if hours < 0:
            raise ValueError("hours must be non-negative")
        hours = min(hours, 24)
        row = self.conn.execute("SELECT expires_at FROM state WHERE id=1").fetchone()
        exp = _parse_iso(row[0] if row else None)
        if exp is None:
            return False
        new_exp = exp - timedelta(hours=hours)
        self.conn.execute("UPDATE state SET expires_at=? WHERE id=1", (new_exp.isoformat(),))
        st = self._raw_current()
        self.audit.append(st.value, st.value,
                          f"dev advanced lockdown clock by {hours}h",
                          None, "dev", new_exp.isoformat())
        self.conn.commit()
        return True

    def expires_at(self) -> str | None:
        row = self.conn.execute("SELECT expires_at FROM state WHERE id=1").fetchone()
        return row[0] if row else None


def _sev_rank(sev: str) -> int:
    return {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}.get(sev, 0)
