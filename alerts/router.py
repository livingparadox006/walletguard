"""Severity -> channel routing with deduplication."""
from __future__ import annotations

import threading
from datetime import datetime, timezone

from app.config import EMAIL_MIN_SEVERITY
from core.engine import SEVERITY_RANK

SEVERITY_ORDER = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def _rank(s):
    return SEVERITY_ORDER.get((s or "").upper(), 0)


CHANNELS_BY_SEVERITY = {
    "CRITICAL": ["dashboard", "desktop", "email"],
    "HIGH": ["dashboard", "desktop"],
    "MEDIUM": ["dashboard", "desktop"],
    "LOW": ["dashboard"],
    "INFO": ["dashboard"],
}


def channels_for(severity):
    sev = (severity or "").upper()
    base = list(CHANNELS_BY_SEVERITY.get(sev, ["dashboard"]))
    # email gating for HIGH/MEDIUM
    if sev in ("HIGH", "MEDIUM"):
        if _rank(sev) >= _rank(EMAIL_MIN_SEVERITY):
            if "email" not in base:
                base.append("email")
    return set(base)


def channels_for_severity(severity):
    return channels_for(severity)


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def _make_dedupe_key(rule_id, tx_id, severity):
    return f"{rule_id}|{tx_id}|{severity}"


class AlertRouter:
    def __init__(self, conn, second_email_delay=300):
        self.conn = conn
        self.second_email_delay = second_email_delay

    def route(self, severity, title, body, rule=None, rule_id=None, tx_id=None,
             evidence=None, audit_head=None, schedule_followup=True):
        return self.route_alert(severity, title, body, rule=rule, rule_id=rule_id,
                                tx_id=tx_id, evidence=evidence, audit_head=audit_head,
                                schedule_followup=schedule_followup)

    def route_alert(self, severity, title, body, rule=None, rule_id=None, tx_id=None,
                    evidence=None, audit_head=None, schedule_followup=True):
        rid = rule or rule_id
        sev = (severity or "").upper()
        channels = channels_for(sev)
        ch_list = sorted(channels)
        dedupe_key = _make_dedupe_key(rid, tx_id, sev)

        # dedupe check
        row = self.conn.execute(
            "SELECT id FROM alerts WHERE dedupe_key=?", (dedupe_key,)
        ).fetchone()
        if row:
            return {"status": "suppressed", "dedupe_key": dedupe_key, "alert_id": row[0]}

        now = _now_iso()
        ev_json = None
        try:
            import json
            ev_json = json.dumps(evidence or {})
        except Exception:
            ev_json = "{}"

        tx_db = tx_id
        if tx_id is not None:
            try:
                r = self.conn.execute("SELECT id FROM txs WHERE id=?", (tx_id,)).fetchone()
                if not r:
                    tx_db = None
            except Exception:
                tx_db = None
        cur = self.conn.execute(
            """INSERT INTO alerts (tx_id, severity, title, body, channel, status,
               dedupe_key, created_at, sent_at) VALUES (?,?,?,?,?,?,?,?,?)""",
            (tx_db, sev, title, body, ",".join(ch_list), "unread", dedupe_key, now, now),
        )
        self.conn.commit()
        alert_id = cur.lastrowid

        alert = {
            "id": alert_id,
            "severity": sev,
            "title": title,
            "body": body,
            "rule": rid,
            "rule_id": rid,
            "tx_id": tx_id,
            "evidence": evidence or {},
            "audit_head": audit_head,
            "created_at": now,
            "channel": ",".join(ch_list),
            "channels": ch_list,
            "status": "unread",
            "dedupe_key": dedupe_key,
        }

        # dispatch desktop
        if "desktop" in channels:
            try:
                from alerts.desktop import notify
                notify(title, body)
            except Exception:
                pass

        # dispatch email
        if "email" in channels:
            try:
                from alerts import templates, smtp
                subject, text, html = templates.render_email(alert)
                smtp.send_email(subject, text, html)
            except Exception:
                pass

        # CRITICAL follow-up email
        if sev == "CRITICAL" and schedule_followup:
            def _followup():
                try:
                    import time
                    time.sleep(self.second_email_delay)
                except Exception:
                    pass
                try:
                    r = self.conn.execute(
                        "SELECT status FROM alerts WHERE id=?", (alert_id,)
                    ).fetchone()
                    if r and r[0] != "acknowledged":
                        from alerts import templates, smtp
                        subject, text, html = templates.render_email(alert)
                        subject = "[FOLLOWUP] " + subject
                        smtp.send_email(subject, text, html)
                except Exception:
                    pass
            t = threading.Thread(target=_followup, daemon=True)
            t.start()

        return alert


# module-level helpers
def route_alert(conn, *a, **kw):
    return AlertRouter(conn).route_alert(*a, **kw)


def route(*a, **kw):
    # allow route(conn, ...) or route(severity,...) with conn in kw
    if a and hasattr(a[0], "execute"):
        conn = a[0]
        return AlertRouter(conn).route_alert(*a[1:], **kw)
    # no conn provided: cannot persist; return channels only
    sev = a[0] if a else kw.get("severity")
    return {"channels": sorted(channels_for(sev))}


# alias class names
Router = AlertRouter
AlertManager = AlertRouter
