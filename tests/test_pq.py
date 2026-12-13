"""Plan A post-quantum witness: WOTS round-trip, one-time handling, signing
integration, and the WG-019..WG-021 rules. stdlib only (unittest)."""
import unittest
from datetime import datetime, timedelta, timezone

from app.db import init_db
from core.address import bech32_encode
from core.rules import registry  # noqa: F401  (registers every rule module)
import core.rules  # noqa: F401
from core.rules.registry import evaluate
from wallet.keys import (
    DEMO_PQ_KEY_ID,
    derive_pq_seed,
    fingerprint_of,
    pq_seed_for_wallet,
    store_secret,
)
from wallet.pq import (
    LEN,
    N,
    OTSReuseError,
    PK_LEN,
    SIG_LEN,
    next_index,
    pq_address,
    reserve_index,
    reserve_next_index,
    seed_for_index,
    used_indices,
    wots_keygen,
    wots_sign,
    wots_verify,
)
from wallet.sign import sign_tx

RECIPIENT = bech32_encode("bcrt", bytes.fromhex("11" * 20), "bech32")
SEED = bytes(range(32))
MESSAGE = b"walletguard post-quantum witness test"


def _iso(delta_seconds: int = 90) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=delta_seconds)).isoformat()


class TestWots(unittest.TestCase):
    def test_roundtrip(self):
        pk = wots_keygen(SEED)
        sig = wots_sign(SEED, MESSAGE)
        self.assertEqual(len(pk), PK_LEN)
        self.assertEqual(len(sig), SIG_LEN)
        self.assertEqual(PK_LEN, LEN * N)
        self.assertTrue(wots_verify(pk, MESSAGE, sig))

    def test_tampered_message_rejected(self):
        pk = wots_keygen(SEED)
        sig = wots_sign(SEED, MESSAGE)
        self.assertFalse(wots_verify(pk, MESSAGE + b"!", sig))

    def test_tampered_signature_digit_rejected(self):
        pk = wots_keygen(SEED)
        sig = bytearray(wots_sign(SEED, MESSAGE))
        sig[N] ^= 0x01  # flip a bit in the second chain
        self.assertFalse(wots_verify(pk, MESSAGE, bytes(sig)))

    def test_wrong_pk_rejected(self):
        sig = wots_sign(SEED, MESSAGE)
        wrong_pk = wots_keygen(bytes([0xFF]) * 32)
        self.assertFalse(wots_verify(wrong_pk, MESSAGE, sig))

    def test_keygen_is_deterministic(self):
        self.assertEqual(wots_keygen(SEED), wots_keygen(SEED))
        self.assertNotEqual(wots_keygen(SEED), wots_keygen(bytes(32)))

    def test_malformed_inputs_return_false(self):
        pk = wots_keygen(SEED)
        sig = wots_sign(SEED, MESSAGE)
        self.assertFalse(wots_verify(b"", MESSAGE, sig))
        self.assertFalse(wots_verify(pk, MESSAGE, b""))
        self.assertFalse(wots_verify(pk, MESSAGE, sig[:-1]))
        self.assertFalse(wots_verify(pk, MESSAGE, sig + b"\x00"))
        self.assertFalse(wots_verify(None, MESSAGE, sig))
        self.assertFalse(wots_verify(pk, "not-bytes", sig))

    def test_seed_required(self):
        with self.assertRaises(ValueError):
            wots_keygen(b"")
        with self.assertRaises(ValueError):
            wots_sign(b"", MESSAGE)

    def test_index_seeds_are_distinct(self):
        seeds = {seed_for_index(SEED, i) for i in range(4)}
        self.assertEqual(len(seeds), 4)
        self.assertEqual(seed_for_index(SEED, 0), seed_for_index(SEED, 0))
        with self.assertRaises(ValueError):
            seed_for_index(SEED, -1)

    def test_pq_address_is_demo_format(self):
        pk = wots_keygen(SEED)
        addr = pq_address(pk)
        self.assertTrue(addr.startswith("pq1"))
        self.assertEqual(len(addr), 3 + 40)
        self.assertEqual(addr, pq_address(pk))
        self.assertNotEqual(addr, pq_address(wots_keygen(bytes(32))))


class TestOneTimeIndex(unittest.TestCase):
    def setUp(self):
        self.conn = init_db(":memory:")

    def tearDown(self):
        self.conn.close()

    def test_reserve_next_increments_per_key(self):
        self.assertEqual(reserve_next_index(self.conn, "k1"), 0)
        self.assertEqual(reserve_next_index(self.conn, "k1"), 1)
        self.assertEqual(reserve_next_index(self.conn, "k2"), 0)
        self.assertEqual(used_indices(self.conn, "k1"), [0, 1])
        self.assertEqual(next_index(self.conn, "k1"), 2)

    def test_reuse_raises_and_persists_nothing(self):
        reserve_index(self.conn, "k1", 0)
        before = self.conn.execute("SELECT COUNT(*) FROM pq_ots").fetchone()[0]
        with self.assertRaises(OTSReuseError) as ctx:
            reserve_index(self.conn, "k1", 0)
        self.assertIn("already used", str(ctx.exception))
        after = self.conn.execute("SELECT COUNT(*) FROM pq_ots").fetchone()[0]
        self.assertEqual(before, after)
        # the failed attempt must not advance the next index either
        self.assertEqual(reserve_next_index(self.conn, "k1"), 1)


class TestPqKeys(unittest.TestCase):
    def setUp(self):
        self.conn = init_db(":memory:")
        self.tmp = None

    def tearDown(self):
        self.conn.close()
        if self.tmp:
            import shutil
            shutil.rmtree(self.tmp, ignore_errors=True)

    def test_no_wallet_uses_public_demo_seed(self):
        key_id, seed = pq_seed_for_wallet(self.conn)
        self.assertEqual(key_id, DEMO_PQ_KEY_ID)
        self.assertEqual(len(seed), 32)
        self.assertEqual(seed, pq_seed_for_wallet(self.conn)[1])  # deterministic

    def test_seed_is_derived_from_stored_wallet_secret(self):
        import tempfile
        self.tmp = tempfile.mkdtemp(prefix="walletguard-pq-")
        secret = bytes([7]) * 32
        fp = fingerprint_of(secret)
        store_secret(secret, fp, self.tmp)
        self.conn.execute(
            "INSERT INTO wallets (label, network, fingerprint, created_at) VALUES (?,?,?,?)",
            ("pq", "regtest", fp, datetime.now(timezone.utc).isoformat()),
        )
        self.conn.commit()
        key_id, seed = pq_seed_for_wallet(self.conn, self.tmp)
        self.assertEqual(key_id, fp)
        self.assertEqual(seed, derive_pq_seed(secret))
        self.assertNotEqual(seed, derive_pq_seed(bytes([7]) * 31 + bytes([8])))


class TestSignTxPQ(unittest.TestCase):
    def setUp(self):
        self.conn = init_db(":memory:")

    def tearDown(self):
        self.conn.close()

    def _tx(self, nonce="nonce-1", expires=None, recipient=RECIPIENT):
        cur = self.conn.execute(
            "INSERT INTO txs (wallet_id, psbt_sha256, raw_hex, direction, amount_sats, "
            "fee_sats, recipient, nonce, nonce_expires_at, created_at, signed_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (None, "ab" * 32, "00", "out", 100_000, 100, recipient, nonce,
             expires or _iso(), datetime.now(timezone.utc).isoformat(), None),
        )
        self.conn.commit()
        return cur.lastrowid

    def test_clean_signing_returns_verifiable_pq_witness(self):
        tx_id = self._tx()
        result = sign_tx(self.conn, tx_id, "nonce-1", context={"allowlist": [RECIPIENT]})
        self.assertEqual(result["status"], "signed")
        self.assertEqual(result["pq_scheme"], "wots-sha256-w8")
        self.assertEqual(result["pq_key_index"], 0)
        self.assertEqual(result["pq_key_id"], DEMO_PQ_KEY_ID)
        pk = bytes.fromhex(result["pq_pubkey"])
        sig = bytes.fromhex(result["pq_signature"])
        payload = ("ab" * 32).encode()
        self.assertTrue(wots_verify(pk, payload, sig))
        self.assertFalse(wots_verify(pk, payload + b"x", sig))
        self.assertEqual(result["pq_address"], pq_address(pk))
        # the classical mock witness is unchanged and still what gets stored
        self.assertEqual(len(result["signature"]), 64)
        row = self.conn.execute("SELECT * FROM txs WHERE id=?", (tx_id,)).fetchone()
        self.assertEqual(row["raw_hex"], result["signature"])

    def test_each_signature_consumes_a_fresh_one_time_key(self):
        first = sign_tx(self.conn, self._tx(), "nonce-1",
                        context={"allowlist": [RECIPIENT]})
        second = sign_tx(self.conn, self._tx(nonce="nonce-2"), "nonce-2",
                         context={"allowlist": [RECIPIENT]})
        self.assertEqual(first["pq_key_index"], 0)
        self.assertEqual(second["pq_key_index"], 1)
        self.assertNotEqual(first["pq_pubkey"], second["pq_pubkey"])
        self.assertEqual(used_indices(self.conn, DEMO_PQ_KEY_ID), [0, 1])

    def test_acknowledgement_path_consumes_no_one_time_key(self):
        result = sign_tx(self.conn, self._tx(), "nonce-1", context={})
        self.assertEqual(result["status"], "needs_acknowledgement")
        self.assertEqual(used_indices(self.conn, DEMO_PQ_KEY_ID), [])
        acked = sign_tx(self.conn, self._tx(nonce="nonce-2"), "nonce-2",
                        context={}, acknowledged=True)
        self.assertEqual(acked["status"], "signed")
        self.assertEqual(acked["pq_key_index"], 0)

    def test_blocked_signing_consumes_no_one_time_key(self):
        tx_id = self._tx()
        from wallet.sign import SigningNotAllowed
        with self.assertRaises(SigningNotAllowed):
            sign_tx(self.conn, tx_id, "nonce-1",
                    context={"allowlist": [RECIPIENT], "balance_sats": 1000})
        self.assertEqual(used_indices(self.conn, DEMO_PQ_KEY_ID), [])


class TestPQRules(unittest.TestCase):
    def _findings(self, ctx):
        return evaluate({"inputs": [], "outputs": []}, ctx)

    def _ids(self, ctx):
        return [f.rule_id for f in self._findings(ctx)]

    def test_pq_rules_registered_alongside_classical_set(self):
        self.assertEqual(set(registry.PQ_RULES), {"WG-019", "WG-020", "WG-021"})
        self.assertEqual(len(registry.RULES), 18)

    def test_wg019_fires_on_key_reuse(self):
        findings = self._findings({"pq_key_reused": True, "pq_key_id": "k",
                                   "pq_key_index": 3})
        hits = [f for f in findings if f.rule_id == "WG-019"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].severity, "CRITICAL")
        self.assertEqual(hits[0].evidence["pq_key_index"], 3)

    def test_wg019_quiet_on_clean_context(self):
        self.assertNotIn("WG-019", self._ids({}))
        self.assertNotIn("WG-019", self._ids({"pq_key_reused": False}))

    def test_wg020_fires_for_exposed_legacy_key(self):
        for script_type in ("p2pkh", "p2pk"):
            hits = [f for f in self._findings({"recipient_script_type": script_type})
                    if f.rule_id == "WG-020"]
            self.assertEqual(len(hits), 1, script_type)
            self.assertEqual(hits[0].severity, "MEDIUM")
            self.assertEqual(hits[0].evidence["recipient_script_type"], script_type)

    def test_wg020_quiet_for_segwit_and_missing(self):
        for ctx in ({}, {"recipient_script_type": "p2wpkh"},
                    {"recipient_script_type": "p2tr"},
                    {"recipient_script_type": None}):
            self.assertNotIn("WG-020", self._ids(ctx))

    def test_wg021_fires_when_pq_required_but_missing(self):
        hits = [f for f in self._findings({"require_pq": True})
                if f.rule_id == "WG-021"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].severity, "LOW")

    def test_wg021_quiet_when_satisfied_or_not_required(self):
        for ctx in ({}, {"require_pq": False},
                    {"require_pq": True, "pq_scheme": "wots-sha256-w8"},
                    {"require_pq": "yes"}):
            self.assertNotIn("WG-021", self._ids(ctx))

    def test_pq_rules_never_crash_on_odd_context(self):
        findings = self._findings({
            "pq_key_reused": None,
            "recipient_script_type": object(),
            "require_pq": None,
            "pq_scheme": 0,
        })
        self.assertEqual([f for f in findings if f.message.startswith("Rule error")], [])


if __name__ == "__main__":
    unittest.main()
