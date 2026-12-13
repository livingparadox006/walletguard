"""Emergency clearance: fail-closed lockdown timestamps, cooldown,
per-install salt, lockout backoff and the dev clock control."""
import hashlib
import unittest
from datetime import datetime, timedelta, timezone

from app.db import init_db
from core.state import (
    CLEARANCE_LOCK_BASE_SECONDS,
    LEGACY_RECOVERY_SALT,
    State,
    StateMachine,
    _parse_iso,
)

CODE = "correct horse battery staple"


def _now():
    return datetime.now(timezone.utc)


class TestClearance(unittest.TestCase):
    def setUp(self):
        self.conn = init_db(":memory:")
        self.sm = StateMachine(self.conn)

    def tearDown(self):
        self.conn.close()

    # -- helpers ------------------------------------------------------
    def _lockdown(self, set_code=True):
        if set_code:
            self.sm.set_recovery_code(CODE)
        self.sm._set(State.LOCKDOWN, "test lockdown", None, "system",
                     _now() + timedelta(hours=24))

    def _backdate(self, minutes=20):
        self.conn.execute(
            "UPDATE state SET since=? WHERE id=1",
            ((_now() - timedelta(minutes=minutes)).isoformat(),))
        self.conn.commit()

    def _set_since(self, value):
        self.conn.execute("UPDATE state SET since=? WHERE id=1", (value,))
        self.conn.commit()

    def _meta(self, key):
        return self.sm._meta_get(key)

    def _expire_lockout(self):
        self.sm._meta_set(
            "clearance_locked_until", (_now() - timedelta(seconds=1)).isoformat())

    # -- gates ---------------------------------------------------------
    def test_not_in_lockdown(self):
        ok, msg = self.sm.request_clearance(CODE, "reason")
        self.assertFalse(ok)
        self.assertIn("not in lockdown", msg)

    def test_cooldown_enforced(self):
        self._lockdown()
        ok, msg = self.sm.request_clearance(CODE, "reason")
        self.assertFalse(ok)
        self.assertIn("cool-down", msg)

    def test_corrupt_since_fails_closed(self):
        self._lockdown()
        self._set_since("not-a-date")
        ok, msg = self.sm.request_clearance(CODE, "reason")
        self.assertFalse(ok)
        self.assertIn("unparseable", msg)
        self.assertEqual(self.sm.current(), State.LOCKDOWN)

    def test_missing_since_fails_closed(self):
        self._lockdown()
        self._set_since(None)
        ok, msg = self.sm.request_clearance(CODE, "reason")
        self.assertFalse(ok)
        self.assertIn("unparseable", msg)

    def test_future_since_fails_closed(self):
        self._lockdown()
        self._set_since((_now() + timedelta(hours=1)).isoformat())
        ok, msg = self.sm.request_clearance(CODE, "reason")
        self.assertFalse(ok)
        self.assertIn("future", msg)

    def test_no_recovery_code_configured(self):
        self._lockdown(set_code=False)
        self._backdate()
        ok, msg = self.sm.request_clearance(CODE, "reason")
        self.assertFalse(ok)
        self.assertIn("no recovery code", msg)

    def test_wrong_code_refused_and_counted(self):
        self._lockdown()
        self._backdate()
        ok, msg = self.sm.request_clearance("wrong", "reason")
        self.assertFalse(ok)
        self.assertIn("invalid recovery code", msg)
        self.assertEqual(self._meta("clearance_fail_count"), "1")
        self.assertEqual(self.sm.current(), State.LOCKDOWN)

    def test_success_clears_and_resets_failures(self):
        self._lockdown()
        self._backdate()
        self.sm.request_clearance("wrong", "reason")
        ok, msg = self.sm.request_clearance(CODE, "reason")
        self.assertTrue(ok)
        self.assertEqual(msg, "cleared")
        self.assertEqual(self.sm.current(), State.NORMAL)
        self.assertIsNone(self._meta("clearance_fail_count"))
        self.assertIsNone(self._meta("clearance_locked_until"))

    def test_five_failures_then_lockout_with_exponential_backoff(self):
        self._lockdown()
        self._backdate()
        for i in range(5):
            ok, msg = self.sm.request_clearance("wrong", "reason")
            self.assertFalse(ok)
            self.assertEqual(msg, "invalid recovery code")
        self.assertIsNone(self._meta("clearance_locked_until"))

        ok, msg = self.sm.request_clearance("wrong", "reason")
        self.assertIn(f"locked for {CLEARANCE_LOCK_BASE_SECONDS}s", msg)
        remaining = _parse_iso(self._meta("clearance_locked_until")) - _now()
        self.assertGreater(remaining.total_seconds(), 20)

        # locked out even with the correct code
        ok, msg = self.sm.request_clearance(CODE, "reason")
        self.assertFalse(ok)
        self.assertIn("locked for", msg)

        # simulate expiry: the next failure doubles the delay
        self._expire_lockout()
        self.sm.request_clearance("wrong", "reason")
        remaining = _parse_iso(self._meta("clearance_locked_until")) - _now()
        self.assertGreater(remaining.total_seconds(), 50)
        self.assertLessEqual(remaining.total_seconds(), 61)

        self._expire_lockout()
        self.sm.request_clearance("wrong", "reason")
        remaining = _parse_iso(self._meta("clearance_locked_until")) - _now()
        self.assertGreater(remaining.total_seconds(), 110)

        # after the final lockout expires a correct code still works
        self._expire_lockout()
        ok, _ = self.sm.request_clearance(CODE, "reason")
        self.assertTrue(ok)

    def test_per_install_salt(self):
        other_conn = init_db(":memory:")
        other = StateMachine(other_conn)
        try:
            self.sm.set_recovery_code(CODE)
            other.set_recovery_code(CODE)
            salt_a = self._meta("recovery_salt")
            salt_b = other._meta_get("recovery_salt")
            self.assertIsNotNone(salt_a)
            self.assertIsNotNone(salt_b)
            self.assertNotEqual(salt_a, salt_b)
            hash_a = self._meta("recovery_code_hash")
            hash_b = other._meta_get("recovery_code_hash")
            self.assertNotEqual(hash_a, hash_b)
        finally:
            other_conn.close()

    def test_legacy_fixed_salt_hash_is_upgraded(self):
        legacy_hash = hashlib.scrypt(CODE.encode(), salt=LEGACY_RECOVERY_SALT,
                                    n=16384, r=8, p=1).hex()
        self.conn.execute(
            "INSERT INTO meta (key, value) VALUES ('recovery_code_hash', ?)",
            (legacy_hash,))
        self.conn.commit()
        self.sm._set(State.LOCKDOWN, "test lockdown", None, "system",
                     _now() + timedelta(hours=24))
        self._backdate()
        ok, _ = self.sm.request_clearance(CODE, "reason")
        self.assertTrue(ok)
        self.assertIsNotNone(self._meta("recovery_salt"))
        self.assertNotEqual(self._meta("recovery_code_hash"), legacy_hash)

    def test_advance_clock(self):
        self._lockdown()
        before = _parse_iso(self.sm.expires_at())
        self.assertTrue(self.sm.advance_clock(1))
        after = _parse_iso(self.sm.expires_at())
        self.assertAlmostEqual((before - after).total_seconds(), 3600, delta=5)
        last = self.conn.execute(
            "SELECT actor, reason FROM state_transitions ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(last["actor"], "dev")
        self.assertIn("advanced lockdown clock", last["reason"])

        # clamps to 24h
        self.assertTrue(self.sm.advance_clock(25))
        clamped = _parse_iso(self.sm.expires_at())
        self.assertAlmostEqual((after - clamped).total_seconds(), 24 * 3600, delta=5)

        with self.assertRaises(ValueError):
            self.sm.advance_clock(-1)
        with self.assertRaises(ValueError):
            self.sm.advance_clock("nope")

    def test_advance_clock_without_expiry(self):
        self.assertFalse(self.sm.advance_clock(1))


if __name__ == "__main__":
    unittest.main()
