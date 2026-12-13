import json, os, unittest
from core.rules import registry  # noqa
import core.rules  # noqa
from core.rules.registry import evaluate

BASE = os.path.join(os.path.dirname(__file__), "..", "data", "fixtures")

def load(name):
    with open(os.path.join(BASE, name)) as f:
        return json.load(f)

class TestRules(unittest.TestCase):
    def test_clean_no_critical(self):
        d = load("clean.json")
        findings = evaluate(d["tx"], d["context"])
        sevs = [f.severity for f in findings]
        self.assertNotIn("CRITICAL", sevs)
        self.assertNotIn("HIGH", sevs)

    def test_large_outflow(self):
        d = load("large_outflow.json")
        findings = evaluate(d["tx"], d["context"])
        ids = [f.rule_id for f in findings]
        self.assertIn("WG-001", ids)

    def test_clipboard_swap(self):
        d = load("clipboard_swap.json")
        findings = evaluate(d["tx"], d["context"])
        ids = [f.rule_id for f in findings]
        self.assertIn("WG-003", ids)

    def test_injection(self):
        d = load("injection.json")
        findings = evaluate(d["tx"], d["context"])
        ids = [f.rule_id for f in findings]
        for r in ["WG-011","WG-012","WG-013","WG-014","WG-015","WG-017"]:
            self.assertIn(r, ids)

    def test_rule_count(self):
        self.assertEqual(len(registry.RULES), 18)

if __name__ == "__main__":
    unittest.main()
