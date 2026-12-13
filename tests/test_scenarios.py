"""The eight simulator attack scenarios on a fresh in-memory DB."""
import unittest

from app.db import init_db
from core.engine import SEVERITY_RANK
from core.state import StateMachine
from sim.scenarios import SCENARIOS, list_scenarios

# scenario -> (expected state, rules that must fire, severities that must not)
EXPECTED = {
    "clean": ("NORMAL", set(), {"MEDIUM", "HIGH", "CRITICAL"}),
    "new_recipient": ("SUSPICIOUS", {"WG-002"}, set()),
    "clipboard_swap": ("LOCKDOWN", {"WG-003"}, set()),
    "tamper_change": ("LOCKDOWN", {"WG-004"}, set()),
    "debugger_attach": ("LOCKDOWN", {"WG-012"}, set()),
    "preload_inject": ("LOCKDOWN", {"WG-013"}, set()),
    "rapid_sign": ("LOCKDOWN", {"WG-010"}, set()),
    "injection": ("NORMAL", {"WG-016"}, {"MEDIUM", "HIGH", "CRITICAL"}),
}


class TestScenarios(unittest.TestCase):
    def test_all_eight_scenarios_registered(self):
        self.assertEqual(sorted(SCENARIOS), sorted(EXPECTED))
        self.assertEqual(len(list_scenarios()), 8)

    def test_scenario_verdicts(self):
        for name, (state, required_rules, forbidden_severities) in EXPECTED.items():
            with self.subTest(scenario=name):
                conn = init_db(":memory:")
                try:
                    sm = StateMachine(conn)
                    findings, result_state = SCENARIOS[name](conn, sm)
                finally:
                    conn.close()
                self.assertEqual(result_state, state)
                ids = {f.rule_id for f in findings}
                self.assertTrue(required_rules <= ids,
                                f"{name}: missing {required_rules - ids}, got {ids}")
                self.assertFalse(
                    [f for f in findings if f.message.startswith("Rule error")],
                    f"{name}: rule crashed")
                for finding in findings:
                    self.assertNotIn(finding.severity, forbidden_severities,
                                     f"{name}: unexpected {finding.severity} "
                                     f"from {finding.rule_id}")
                    self.assertIn(finding.severity, SEVERITY_RANK)


if __name__ == "__main__":
    unittest.main()
