"""Persistent alert feed backed by SQLite."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone


def _row_to_dict(row):
    d = dict(row)
    # parse evidence if stored in body? keep as-is
    ch = d.get("channel") or ""
    d["channels"] = [c for c in ch.split(",") if c]
    # evidence not in alerts table; default empty
    if "evidence" not in d:
        d["evidence"] = {}
    if "rule" not in d:
        d["rule"] = None
    return d


def list_alerts(conn, limit=200, unread_only=False, status=None):
    sql = "SELECT * FROM alerts"
    params = []
    conds = []
    if unread_only:
        conds.append("status='unread'")
    if status:
        conds.append("status=?")
        params.append(status)
    if conds:
        sql += " WHERE " + " AND ".join(conds)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()
    return [_row_to_dict(r) for r in rows]


def unread_count(conn):
    row = conn.execute("SELECT COUNT(*) FROM alerts WHERE status='unread'").fetchone()
    return int(row[0]) if row else 0


def ack_alert(conn, alert_id):
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        "UPDATE alerts SET status='acknowledged', ack_at=? WHERE id=?",
        (now, alert_id),
    )
    conn.commit()
    return cur.rowcount > 0


def get_alert(conn, alert_id):
    row = conn.execute("SELECT * FROM alerts WHERE id=?", (alert_id,)).fetchone()
    return _row_to_dict(row) if row else None


class Dashboard:
    def __init__(self, conn):
        self.conn = conn

    def feed(self, limit=200, unread_only=False):
        return list_alerts(self.conn, limit, unread_only)

    def unread_count(self):
        return unread_count(self.conn)

    def ack(self, alert_id):
        return ack_alert(self.conn, alert_id)
