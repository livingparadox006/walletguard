import unittest
import os
import re
import glob

from core.address import decode_address
from app.config import ALLOWED_NETWORKS


class TestInvariants(unittest.TestCase):
    def test_no_signing_in_lockdown(self):
        from app.db import init_db
        from core.state import StateMachine, State
        conn = init_db(":memory:")
        sm = StateMachine(conn)
        exp = __import__("datetime").datetime.now(__import__("datetime").timezone.utc) + __import__("datetime").timedelta(hours=24)
        sm._set(State.LOCKDOWN, "test", None, "system", exp)
        allowed, msg = sm.is_signing_allowed()
        self.assertFalse(allowed)

    def test_mainnet_rejected(self):
        # bech32 mainnet
        addr = "bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq"
        self.assertIsNone(decode_address(addr))
        # base58 mainnet P2PKH (version 0x00) should not decode as testnet
        # just ensure decode_address rejects unknown hrp/prefix
        self.assertIsNone(decode_address("1BvBMSEYstWetqTFn5Au4m4GFg7xJaNVN2"))

    def test_signing_primitives_only_in_sign_py(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        patterns = [r"ecdsa", r"schnorr", r"secp256k1", r"signing_key", r"private_key"]
        for path in glob.glob(os.path.join(root, "**", "*.py"), recursive=True):
            if "tests" in path or os.path.join("tools", "presentation") in path:
                continue
            name = os.path.basename(path)
            with open(path) as f:
                src = f.read()
            for pat in patterns:
                if re.search(pat, src, re.IGNORECASE):
                    self.assertEqual(name, "sign.py",
                                     f"{pat} found in {path}")

    def test_findings_severity_valid(self):
        from core.rules import registry  # noqa
        import core.rules  # noqa
        from core.rules.registry import evaluate
        from core.engine import SEVERITY_RANK
        tx = {"inputs": [], "outputs": []}
        ctx = {}
        findings = evaluate(tx, ctx)
        for f in findings:
            self.assertIn(f.severity, SEVERITY_RANK)


if __name__ == "__main__":
    unittest.main()
