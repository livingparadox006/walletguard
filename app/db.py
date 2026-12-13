"""SQLite database setup."""
from __future__ import annotations

import os
import sqlite3

from app.config import DB_PATH


SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS wallets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT NOT NULL,
    network TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS addresses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    wallet_id INTEGER NOT NULL REFERENCES wallets(id),
    address TEXT NOT NULL,
    script_type TEXT NOT NULL,
    derivation_path TEXT,
    is_change INTEGER DEFAULT 0,
    label TEXT,
    created_at TEXT NOT NULL,
    used_at TEXT
);

CREATE TABLE IF NOT EXISTS allowlist (
    address TEXT PRIMARY KEY,
    label TEXT,
    added_at TEXT NOT NULL,
    added_by TEXT,
    checksum TEXT
);

CREATE TABLE IF NOT EXISTS txs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    wallet_id INTEGER REFERENCES wallets(id),
    psbt_sha256 TEXT,
    raw_hex TEXT,
    direction TEXT,
    amount_sats INTEGER,
    fee_sats INTEGER,
    feerate_sat_vb REAL,
    recipient TEXT,
    verdict TEXT,
    severity TEXT,
    nonce TEXT,
    nonce_expires_at TEXT,
    created_at TEXT NOT NULL,
    signed_at TEXT,
    broadcast_at TEXT
);

CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tx_id INTEGER REFERENCES txs(id),
    rule_id TEXT NOT NULL,
    rule_version INTEGER DEFAULT 1,
    severity TEXT NOT NULL,
    message TEXT NOT NULL,
    evidence_json TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tx_id INTEGER REFERENCES txs(id),
    severity TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    channel TEXT NOT NULL,
    status TEXT DEFAULT 'unread',
    dedupe_key TEXT,
    created_at TEXT NOT NULL,
    sent_at TEXT,
    ack_at TEXT
);

CREATE TABLE IF NOT EXISTS state (
    id INTEGER PRIMARY KEY CHECK(id=1),
    current TEXT NOT NULL DEFAULT 'NORMAL',
    reason TEXT,
    trigger_rule TEXT,
    since TEXT,
    expires_at TEXT
);

CREATE TABLE IF NOT EXISTS state_transitions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_state TEXT NOT NULL,
    to_state TEXT NOT NULL,
    reason TEXT NOT NULL,
    trigger_rule TEXT,
    actor TEXT NOT NULL DEFAULT 'system',
    created_at TEXT NOT NULL,
    expires_at TEXT,
    prev_hash TEXT NOT NULL,
    entry_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS host_checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    check_id TEXT NOT NULL,
    result TEXT NOT NULL,
    evidence_json TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS clearance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    requested_at TEXT NOT NULL,
    eligible_at TEXT,
    code_hash TEXT,
    consumed_at TEXT
);
"""


def _chmod(path: str, mode: int) -> None:
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def tighten_permissions(db_path: str | None = None) -> None:
    """Best-effort 0600 on the SQLite DB (+ WAL/SHM) and 0700 on its data dir."""
    path = db_path or DB_PATH
    if not path or path == ":memory:" or path.startswith("file:"):
        return
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path)
    if parent and parent != os.getcwd():
        _chmod(parent, 0o700)
    for candidate in (abs_path, abs_path + "-wal", abs_path + "-shm"):
        if os.path.exists(candidate):
            _chmod(candidate, 0o600)


def get_conn(db_path: str | None = None,
             check_same_thread: bool = True) -> sqlite3.Connection:
    path = db_path or DB_PATH
    os.makedirs(os.path.dirname(path) if os.path.dirname(path) else ".", exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=check_same_thread)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    tighten_permissions(path)
    return conn


def init_db(db_path: str | None = None,
            check_same_thread: bool = True) -> sqlite3.Connection:
    conn = get_conn(db_path, check_same_thread=check_same_thread)
    conn.executescript(SCHEMA)
    conn.commit()
    # Ensure state row exists
    row = conn.execute("SELECT id FROM state WHERE id=1").fetchone()
    if row is None:
        from datetime import datetime, timezone
        conn.execute(
            "INSERT INTO state (id, current, reason, since) VALUES (1, 'NORMAL', 'init', ?)",
            (datetime.now(timezone.utc).isoformat(),),
        )
        conn.commit()
    # WAL/SHM sidecars appear after the first write; tighten them now.
    tighten_permissions(db_path)
    return conn
