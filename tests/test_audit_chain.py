"""Hash-chained audit log: integrity, tamper/delete detection, head."""
import unittest

from app.db import init_db
from core.audit import GENESIS_HASH, AuditChain


class TestAuditChain(unittest.TestCase):
    def setUp(self):
        self.conn = init_db(":memory:")
        self.chain = AuditChain(self.conn)

    def tearDown(self):
        self.conn.close()

    def _append_three(self):
        ids = [
            self.chain.append("NORMAL", "SUSPICIOUS", "first", "WG-002", "system"),
            self.chain.append("SUSPICIOUS", "LOCKDOWN", "second", "WG-004", "system"),
            self.chain.append("LOCKDOWN", "NORMAL", "third", None, "human"),
        ]
        return ids

    def test_empty_chain_verifies(self):
        self.assertEqual(self.chain.verify(), (True, None))
        self.assertEqual(self.chain.head(), GENESIS_HASH)

    def test_head_matches_last_entry_hash(self):
        hashes = self._append_three()
        self.assertEqual(self.chain.head(), hashes[-1])
        self.assertEqual(self.chain.verify(), (True, None))
        first = self.conn.execute(
            "SELECT prev_hash FROM state_transitions ORDER BY id LIMIT 1").fetchone()
        self.assertEqual(first["prev_hash"], GENESIS_HASH)

    def test_edited_reason_detected(self):
        self._append_three()
        self.conn.execute("UPDATE state_transitions SET reason='tampered' WHERE id=2")
        self.conn.commit()
        ok, bad = self.chain.verify()
        self.assertFalse(ok)
        self.assertEqual(bad, 2)

    def test_edited_entry_hash_detected(self):
        self._append_three()
        self.conn.execute("UPDATE state_transitions SET entry_hash=? WHERE id=3",
                          ("f" * 64,))
        self.conn.commit()
        ok, bad = self.chain.verify()
        self.assertFalse(ok)
        self.assertEqual(bad, 3)

    def test_deleted_middle_row_detected(self):
        self._append_three()
        self.conn.execute("DELETE FROM state_transitions WHERE id=2")
        self.conn.commit()
        ok, bad = self.chain.verify()
        self.assertFalse(ok)
        self.assertEqual(bad, 3)

    def test_deleted_first_row_detected(self):
        self._append_three()
        self.conn.execute("DELETE FROM state_transitions WHERE id=1")
        self.conn.commit()
        ok, bad = self.chain.verify()
        self.assertFalse(ok)
        self.assertEqual(bad, 2)

    def test_deleted_last_row_is_detected_by_head_change(self):
        hashes = self._append_three()
        self.conn.execute("DELETE FROM state_transitions WHERE id=3")
        self.conn.commit()
        # verify() alone cannot see a truncation, but head() exposes it
        self.assertNotEqual(self.chain.head(), hashes[-1])
        self.assertEqual(self.chain.verify(), (True, None))


if __name__ == "__main__":
    unittest.main()
