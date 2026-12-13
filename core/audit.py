"""Append-only hash-chained audit log."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone

GENESIS_HASH = "0" * 64


def canonical_json(obj: dict) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_hash(prev_hash: str, entry: dict) -> str:
    payload = prev_hash + canonical_json(entry)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AuditChain:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def _last_hash(self) -> str:
        row = self.conn.execute(
            "SELECT entry_hash FROM state_transitions ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if row is None:
            return GENESIS_HASH
        return row[0]

    def append(self, from_state: str, to_state: str, reason: str,
               trigger_rule: str | None = None, actor: str = "system",
               expires_at: str | None = None) -> str:
        entry = {
            "from_state": from_state,
            "to_state": to_state,
            "reason": reason,
            "trigger_rule": trigger_rule,
            "actor": actor,
            "created_at": now_iso(),
            "expires_at": expires_at,
        }
        prev = self._last_hash()
        h = compute_hash(prev, entry)
        self.conn.execute(
            """INSERT INTO state_transitions
               (from_state, to_state, reason, trigger_rule, actor, created_at,
                expires_at, prev_hash, entry_hash)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (from_state, to_state, reason, trigger_rule, actor, entry["created_at"],
             expires_at, prev, h),
        )
        self.conn.commit()
        return h

    def verify(self) -> tuple[bool, int | None]:
        """Walk the chain. Returns (ok, first_bad_id or None)."""
        rows = self.conn.execute(
            "SELECT id, from_state, to_state, reason, trigger_rule, actor, "
            "created_at, expires_at, prev_hash, entry_hash FROM state_transitions "
            "ORDER BY id ASC"
        ).fetchall()
        prev = GENESIS_HASH
        for r in rows:
            (rid, fs, ts, reason, tr, actor, ca, ea, ph, eh) = r
            if ph != prev:
                return False, rid
            entry = {
                "from_state": fs, "to_state": ts, "reason": reason,
                "trigger_rule": tr, "actor": actor, "created_at": ca,
                "expires_at": ea,
            }
            expected = compute_hash(prev, entry)
            if expected != eh:
                return False, rid
            prev = eh
        return True, None

    def head(self) -> str:
        return self._last_hash()
