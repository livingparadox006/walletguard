"""sign_tx: the single signing entry point and its gates.

Covers: LOCKDOWN refusal with nothing persisted, clean signing with the
nonce cleared atomically, nonce validation (expired/malformed/missing/NULL/
mismatch), replay rejection, the private capability primitive, and the
MEDIUM/HIGH/CRITICAL severity gates.
"""
import unittest
from datetime import datetime, timedelta, timezone

from app.db import init_db
from core.address import bech32_encode
from core.state import State, StateMachine
from wallet import sign as sign_module
from wallet.sign import (
    NonceInvalid,
    SigningNotAllowed,
    _produce_signature,
    _SigningCapability,
    sign_tx,
)

RECIPIENT = bech32_encode("bcrt", bytes.fromhex("11" * 20), "bech32")


def _iso(delta_seconds: int = 90) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=delta_seconds)).isoformat()


class TestSign(unittest.TestCase):
    def setUp(self):
        self.conn = init_db(":memory:")

    def tearDown(self):
        self.conn.close()

    # -- helpers ------------------------------------------------------
    def _tx(self, nonce="nonce-1", expires=_iso(), signed_at=None,
            recipient=RECIPIENT, amount=100_000, fee=100):
        cur = self.conn.execute(
            "INSERT INTO txs (wallet_id, psbt_sha256, raw_hex, direction, amount_sats, "
            "fee_sats, recipient, nonce, nonce_expires_at, created_at, signed_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (None, "ab" * 32, "00", "out", amount, fee, recipient, nonce, expires,
             datetime.now(timezone.utc).isoformat(), signed_at),
        )
        self.conn.commit()
        return cur.lastrowid

    def _row(self, tx_id):
        return self.conn.execute("SELECT * FROM txs WHERE id=?", (tx_id,)).fetchone()

    def _lockdown(self):
        sm = StateMachine(self.conn)
        sm._set(State.LOCKDOWN, "test lockdown", None, "system",
                datetime.now(timezone.utc) + timedelta(hours=24))
        return sm

    # -- state machine gate -------------------------------------------
    def test_lockdown_refuses_and_persists_nothing(self):
        tx_id = self._tx()
        self._lockdown()
        with self.assertRaises(SigningNotAllowed):
            sign_tx(self.conn, tx_id, "nonce-1", context={"allowlist": [RECIPIENT]})
        row = self._row(tx_id)
        self.assertIsNone(row["signed_at"])
        self.assertEqual(row["nonce"], "nonce-1")
        self.assertIsNone(row["verdict"])
        self.assertEqual(
            self.conn.execute("SELECT COUNT(*) FROM findings").fetchone()[0], 0)

    # -- happy path ----------------------------------------------------
    def test_clean_tx_signs_and_clears_nonce(self):
        tx_id = self._tx()
        result = sign_tx(self.conn, tx_id, "nonce-1",
                         context={"allowlist": [RECIPIENT]})
        self.assertEqual(result["status"], "signed")
        self.assertEqual(result["tx_id"], tx_id)
        self.assertEqual(len(result["signature"]), 64)
        int(result["signature"], 16)  # hex encoded
        row = self._row(tx_id)
        self.assertIsNotNone(row["signed_at"])
        self.assertIsNone(row["nonce"])
        self.assertIsNone(row["nonce_expires_at"])
        self.assertEqual(row["raw_hex"], result["signature"])

    def test_replay_of_signed_tx_rejected(self):
        tx_id = self._tx()
        sign_tx(self.conn, tx_id, "nonce-1", context={"allowlist": [RECIPIENT]})
        with self.assertRaises(SigningNotAllowed) as ctx:
            sign_tx(self.conn, tx_id, "nonce-1", context={"allowlist": [RECIPIENT]})
        self.assertIn("already signed", str(ctx.exception))

    def test_unknown_tx_rejected(self):
        with self.assertRaises(ValueError):
            sign_tx(self.conn, 999, "nonce-1")

    # -- nonce validation ---------------------------------------------
    def test_expired_nonce_rejected(self):
        tx_id = self._tx(expires=_iso(-60))
        with self.assertRaises(NonceInvalid):
            sign_tx(self.conn, tx_id, "nonce-1", context={"allowlist": [RECIPIENT]})
        row = self._row(tx_id)
        self.assertIsNone(row["signed_at"])
        self.assertEqual(row["nonce"], "nonce-1")

    def test_malformed_nonce_expiry_rejected(self):
        tx_id = self._tx(expires="not-a-date")
        with self.assertRaises(NonceInvalid) as ctx:
            sign_tx(self.conn, tx_id, "nonce-1", context={"allowlist": [RECIPIENT]})
        self.assertIn("expiry", str(ctx.exception))

    def test_wrong_nonce_rejected(self):
        tx_id = self._tx(nonce="stored")
        with self.assertRaises(NonceInvalid):
            sign_tx(self.conn, tx_id, "different")
        self.assertIsNone(self._row(tx_id)["signed_at"])

    def test_missing_stored_nonce_rejected(self):
        tx_id = self._tx(nonce=None)
        with self.assertRaises(NonceInvalid):
            sign_tx(self.conn, tx_id, "nonce-1")

    def test_null_nonce_does_not_match_null(self):
        # None == None must never pass nonce validation.
        tx_id = self._tx(nonce=None)
        with self.assertRaises(NonceInvalid):
            sign_tx(self.conn, tx_id, None)

    def test_caller_nonce_none_rejected(self):
        tx_id = self._tx(nonce="stored")
        with self.assertRaises(NonceInvalid):
            sign_tx(self.conn, tx_id, None)

    # -- capability primitive -----------------------------------------
    def test_capability_is_not_public(self):
        self.assertFalse(hasattr(sign_module, "produce_signature"))
        with self.assertRaises(SigningNotAllowed):
            _produce_signature("not a capability")
        with self.assertRaises(SigningNotAllowed):
            _produce_signature(None)
        forged = _SigningCapability(1, "payload", object())
        with self.assertRaises(SigningNotAllowed):
            _produce_signature(forged)

    def test_capability_is_single_use(self):
        cap = sign_module._mint_capability(1, "payload")
        sig = _produce_signature(cap)
        self.assertEqual(len(sig), 64)
        with self.assertRaises(SigningNotAllowed):
            _produce_signature(cap)

    # -- severity gates -----------------------------------------------
    def test_medium_finding_requires_acknowledgement(self):
        # Valid recipient that is not allowlisted -> WG-002 MEDIUM.
        tx_id = self._tx(recipient=RECIPIENT)
        result = sign_tx(self.conn, tx_id, "nonce-1", context={})
        self.assertEqual(result["status"], "needs_acknowledgement")
        self.assertEqual(result["severity"], "MEDIUM")
        self.assertIn("WG-002", {f["rule_id"] for f in result["findings"]})
        # nonce must survive the acknowledgement round-trip
        self.assertEqual(self._row(tx_id)["nonce"], "nonce-1")
        acked = sign_tx(self.conn, tx_id, "nonce-1", context={}, acknowledged=True)
        self.assertEqual(acked["status"], "signed")
        self.assertIsNone(self._row(tx_id)["nonce"])

    def test_high_finding_blocks_signing(self):
        tx_id = self._tx()
        # Tiny balance makes the outflow HIGH.
        with self.assertRaises(SigningNotAllowed) as ctx:
            sign_tx(self.conn, tx_id, "nonce-1",
                    context={"allowlist": [RECIPIENT], "balance_sats": 1000})
        self.assertIn("HIGH", str(ctx.exception))
        self.assertEqual(self._row(tx_id)["nonce"], "nonce-1")
        self.assertIsNone(self._row(tx_id)["signed_at"])

    def test_critical_finding_locks_down_and_blocks(self):
        tx_id = self._tx()
        with self.assertRaises(SigningNotAllowed):
            sign_tx(self.conn, tx_id, "nonce-1",
                    context={"allowlist": [RECIPIENT],
                             "host_checks": {"app_tamper": {"tampered": True}}})
        sm = StateMachine(self.conn)
        self.assertEqual(sm.current(), State.LOCKDOWN)
        self.assertIsNone(self._row(tx_id)["signed_at"])


if __name__ == "__main__":
    unittest.main()
