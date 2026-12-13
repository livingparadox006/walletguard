"""PSBT building from the send form: validation, funds, and real PSBT output."""
import hashlib
import tempfile
import unittest
from datetime import datetime, timezone

from app.db import init_db
from core.address import bech32_encode
from core.psbt import decode_psbt
from wallet.build import build_psbt
from wallet.keys import create_wallet

RECIPIENT = bech32_encode("bcrt", bytes.fromhex("11" * 20), "bech32")
MAINNET = bech32_encode("bc", bytes.fromhex("11" * 20), "bech32")
CHANGE = bech32_encode("bcrt", bytes.fromhex("22" * 20), "bech32")


class TestBuild(unittest.TestCase):
    def setUp(self):
        self.conn = init_db(":memory:")
        self.tmp = tempfile.mkdtemp(prefix="walletguard-build-")
        wallet = create_wallet(self.conn, network="regtest", store_dir=self.tmp)
        self.wallet_id = wallet["wallet_id"]
        self.conn.execute(
            "INSERT INTO addresses (wallet_id, address, script_type, derivation_path, "
            "is_change, created_at) VALUES (?,?,?,?,1,?)",
            (self.wallet_id, CHANGE, "p2wpkh", "m/84'/0'/0'/1/0",
             datetime.now(timezone.utc).isoformat()),
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_wallet_not_found(self):
        with self.assertRaises(ValueError):
            build_psbt(self.conn, 999, RECIPIENT, 100_000, 1_000)

    def test_mainnet_recipient_refused(self):
        with self.assertRaises(ValueError):
            build_psbt(self.conn, self.wallet_id, MAINNET, 100_000, 1_000)

    def test_undecodable_recipient_refused(self):
        for recipient in ("not-an-address", "", "tb1qbroken"):
            with self.subTest(recipient=recipient):
                with self.assertRaises(ValueError):
                    build_psbt(self.conn, self.wallet_id, recipient, 100_000, 1_000)

    def test_nonpositive_amount_refused(self):
        for amount in (0, -1):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    build_psbt(self.conn, self.wallet_id, RECIPIENT, amount, 1_000)

    def test_negative_fee_refused(self):
        with self.assertRaises(ValueError):
            build_psbt(self.conn, self.wallet_id, RECIPIENT, 100_000, -1)

    def test_insufficient_funds_refused(self):
        with self.assertRaises(ValueError) as ctx:
            build_psbt(self.conn, self.wallet_id, RECIPIENT, 2_000_000_000, 0)
        self.assertIn("insufficient funds", str(ctx.exception))
        # amount + fee just over the balance
        with self.assertRaises(ValueError):
            build_psbt(self.conn, self.wallet_id, RECIPIENT, 1_000_000_000, 1)

    def test_successful_psbt_decodes(self):
        result = build_psbt(self.conn, self.wallet_id, RECIPIENT, 100_000, 1_000)
        row = self.conn.execute("SELECT * FROM txs WHERE id=?",
                               (result["tx_id"],)).fetchone()
        raw = bytes.fromhex(row["raw_hex"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), result["psbt_sha256"])
        self.assertEqual(row["nonce"], result["nonce"])
        self.assertEqual(len(result["nonce"]), 32)
        int(result["nonce"], 16)
        expires = datetime.fromisoformat(result["nonce_expires_at"])
        self.assertGreater(expires, datetime.now(timezone.utc))

        psbt = decode_psbt(raw)
        self.assertTrue(psbt["is_psbt"])
        self.assertEqual(len(psbt["inputs"]), 1)  # one mock-chain UTXO
        self.assertEqual(len(psbt["outputs"]), 2)  # payment + change
        self.assertEqual(psbt["outputs"][0]["value"], 100_000)
        self.assertEqual(psbt["outputs"][1]["value"], 1_000_000_000 - 100_000 - 1_000)
        self.assertEqual(result["preview"]["change_address"], CHANGE)
        self.assertEqual(result["preview"]["total_input_sats"], 1_000_000_000)

    def test_exact_spend_has_no_change_output(self):
        amount = 1_000_000_000 - 1_000
        result = build_psbt(self.conn, self.wallet_id, RECIPIENT, amount, 1_000)
        self.assertEqual(result["preview"]["change_sats"], 0)
        row = self.conn.execute("SELECT raw_hex FROM txs WHERE id=?",
                               (result["tx_id"],)).fetchone()
        psbt = decode_psbt(bytes.fromhex(row["raw_hex"]))
        self.assertEqual(len(psbt["outputs"]), 1)
        self.assertEqual(psbt["outputs"][0]["value"], amount)


if __name__ == "__main__":
    unittest.main()
