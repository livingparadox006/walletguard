"""Wallet key storage: network refusal, authenticated blob round-trip,
tamper detection, legacy migration, and private file permissions."""
import hashlib
import os
import stat
import tempfile
import unittest

from app.db import init_db
from wallet.keys import (
    MIN_BLOB_LEN,
    derive_address,
    fingerprint_of,
    generate_secret,
    load_secret,
    store_secret,
    create_wallet,
)

LEGACY_PASSPHRASE = b"walletguard"


class TestWallet(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="walletguard-keys-")
        self.secret = generate_secret()
        self.fp = fingerprint_of(self.secret)

    def _path(self):
        return os.path.join(self.tmp, f"{self.fp}.key")

    def test_mainnet_refused_by_derive_address(self):
        with self.assertRaises(ValueError):
            derive_address(self.secret, "mainnet")

    def test_mainnet_refused_by_create_wallet(self):
        conn = init_db(":memory:")
        try:
            with self.assertRaises(ValueError):
                create_wallet(conn, network="mainnet", store_dir=self.tmp)
        finally:
            conn.close()

    def test_store_load_roundtrip(self):
        store_secret(self.secret, self.fp, self.tmp, passphrase="hunter2")
        self.assertEqual(load_secret(self.fp, self.tmp, "hunter2"), self.secret)
        self.assertEqual(stat.S_IMODE(os.stat(self._path()).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(self.tmp).st_mode), 0o700)

    def test_wrong_passphrase_rejected(self):
        store_secret(self.secret, self.fp, self.tmp, passphrase="right")
        with self.assertRaises(ValueError) as ctx:
            load_secret(self.fp, self.tmp, "wrong")
        self.assertIn("authentication failed", str(ctx.exception))

    def test_tampered_blob_detected(self):
        store_secret(self.secret, self.fp, self.tmp, passphrase="pw")
        with open(self._path(), "rb") as fh:
            blob = bytearray(fh.read())
        blob[-1] ^= 0xFF  # corrupt the HMAC tag
        with open(self._path(), "wb") as fh:
            fh.write(blob)
        with self.assertRaises(ValueError):
            load_secret(self.fp, self.tmp, "pw")

    def test_truncated_blob_rejected(self):
        store_secret(self.secret, self.fp, self.tmp, passphrase="pw")
        with open(self._path(), "rb") as fh:
            blob = fh.read()
        with open(self._path(), "wb") as fh:
            fh.write(blob[:10])
        with self.assertRaises(ValueError):
            load_secret(self.fp, self.tmp, "pw")

    def test_legacy_blob_migrates_on_load(self):
        salt = os.urandom(16)
        key = hashlib.scrypt(LEGACY_PASSPHRASE, salt=salt, n=16384, r=8, p=1, dklen=32)
        keystream = (key * (len(self.secret) // len(key) + 1))[:len(self.secret)]
        legacy = salt + bytes(a ^ b for a, b in zip(self.secret, keystream))
        with open(self._path(), "wb") as fh:
            fh.write(legacy)

        self.assertEqual(load_secret(self.fp, self.tmp), self.secret)
        with open(self._path(), "rb") as fh:
            migrated = fh.read()
        self.assertEqual(migrated[0], 0x02)
        self.assertGreaterEqual(len(migrated), MIN_BLOB_LEN)
        self.assertNotEqual(migrated, legacy)
        # the migrated blob loads again with the same per-install passphrase
        self.assertEqual(load_secret(self.fp, self.tmp), self.secret)

    def test_install_passphrase_file_is_private(self):
        store_secret(self.secret, self.fp, self.tmp)
        passphrase_path = os.path.join(self.tmp, ".passphrase")
        self.assertTrue(os.path.exists(passphrase_path))
        self.assertEqual(stat.S_IMODE(os.stat(passphrase_path).st_mode), 0o600)
        self.assertEqual(load_secret(self.fp, self.tmp), self.secret)

    def test_two_installs_use_different_passphrases(self):
        other = tempfile.mkdtemp(prefix="walletguard-keys2-")
        store_secret(self.secret, self.fp, self.tmp)
        # initialize a second install with its own passphrase
        other_secret = generate_secret()
        store_secret(other_secret, fingerprint_of(other_secret), other)
        with open(os.path.join(self.tmp, ".passphrase"), "rb") as fh:
            first = fh.read()
        with open(os.path.join(other, ".passphrase"), "rb") as fh:
            second = fh.read()
        self.assertNotEqual(first, second)
        # a blob from one install must not decrypt in the other
        with open(self._path(), "rb") as fh:
            blob = fh.read()
        with open(os.path.join(other, f"{self.fp}.key"), "wb") as fh:
            fh.write(blob)
        with self.assertRaises(ValueError):
            load_secret(self.fp, other)


if __name__ == "__main__":
    unittest.main()
