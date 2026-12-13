import unittest
import sqlite3
from datetime import datetime, timezone, timedelta

from app.db import init_db
from core.state import StateMachine, State
from core.engine import Finding


def _sm(db_path=":memory:"):
    conn = init_db(db_path)
    return conn, StateMachine(conn)


class TestState(unittest.TestCase):
    def test_expiry_unlocks(self):
        conn, sm = _sm()
        # force lockdown with expired expiry
        exp = datetime.now(timezone.utc) - timedelta(hours=1)
        sm._set(State.LOCKDOWN, "test", None, "system", exp)
        self.assertTrue(sm.is_signing_allowed()[0])
        self.assertEqual(sm.current(), State.NORMAL)

    def test_early_release_requires_code_and_cooldown(self):
        conn, sm = _sm()
        sm.set_recovery_code("secret")
        exp = datetime.now(timezone.utc) + timedelta(hours=24)
        sm._set(State.LOCKDOWN, "test", None, "system", exp)
        # cool-down not met
        ok, msg = sm.request_clearance("secret", "reason")
        self.assertFalse(ok)
        self.assertIn("cool-down", msg)
        # satisfy cool-down by backdating since
        conn.execute("UPDATE state SET since=? WHERE id=1",
                     ((datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat(),))
        conn.commit()
        ok, msg = sm.request_clearance("wrong", "reason")
        self.assertFalse(ok)
        ok, msg = sm.request_clearance("secret", "reason")
        self.assertTrue(ok)
        self.assertEqual(sm.current(), State.NORMAL)

    def test_clock_rollback_detected(self):
        conn, sm = _sm()
        # insert an audit entry with future created_at to simulate rollback
        future = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        conn.execute(
            "INSERT INTO state_transitions (from_state,to_state,reason,trigger_rule,actor,created_at,expires_at,prev_hash,entry_hash) VALUES (?,?,?,?,?,?,?,?,?)",
            ("NORMAL", "NORMAL", "x", None, "system", future, None, "0" * 64, "0" * 64),
        )
        conn.commit()
        sm.on_findings([])
        self.assertEqual(sm.current(), State.LOCKDOWN)

    def test_transitions_produce_audit_entries(self):
        conn, sm = _sm()
        before = conn.execute("SELECT COUNT(*) FROM state_transitions").fetchone()[0]
        sm.on_findings([Finding("R", 1, "CRITICAL", "m")])
        after = conn.execute("SELECT COUNT(*) FROM state_transitions").fetchone()[0]
        self.assertGreater(after, before)

    def test_audit_chain_breaks_on_tamper(self):
        conn, sm = _sm()
        sm.on_findings([Finding("R", 1, "HIGH", "m")])
        # tamper
        conn.execute("UPDATE state_transitions SET reason='tampered' WHERE id=1")
        conn.commit()
        from core.audit import AuditChain
        ok, bad = AuditChain(conn).verify()
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
