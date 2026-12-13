"""Rule matrix: every registered rule has a positive and a near-miss case.

The registry must fail closed: a rule that raises becomes a HIGH
"Rule error" finding instead of silently disappearing.
"""
import time
import unittest
from unittest import mock

import core.rules  # noqa: F401  (registers every rule module)
from core.rules import registry
from core.rules.registry import evaluate

RECIPIENT = "tb1qrecipient0000000000000000000000000"
CHANGE = "tb1qchange0000000000000000000000000000"
FOREIGN = "tb1qforeign000000000000000000000000000"


def _out(**overrides):
    out = {
        "index": 0,
        "value": 100_000,
        "script_pubkey": "0014" + "11" * 20,
        "script_type": "p2wpkh",
        "address": RECIPIENT,
        "is_change": False,
    }
    out.update(overrides)
    return out


def base_tx():
    return {
        "version": 2,
        "locktime": 0,
        "is_segwit": True,
        "inputs": [{"txid": "aa", "vout": 0, "script_sig": "",
                    "sequence": 0xFFFFFFFF, "witness": []}],
        "outputs": [_out()],
    }


def base_ctx():
    now = time.time()
    return {
        "allowlist": [RECIPIENT],
        "wallet_addresses": [],
        "change_addresses": [],
        "signing_nonce": "nonce",
        "nonce_valid": True,
        "tab_visible": True,
        "last_interaction_time": now,
        "now": now,
        "host_checks": {},
        "fee_median_sat_vb": 10,
        "feerate_sat_vb": 10,
    }


def _case(rule_id, severity, pos_tx=None, pos_ctx=None, neg_tx=None, neg_ctx=None):
    return {
        "rule_id": rule_id,
        "severity": severity,
        "pos_tx": pos_tx or {},
        "pos_ctx": pos_ctx or {},
        "neg_tx": neg_tx or {},
        "neg_ctx": neg_ctx or {},
    }


CASES = [
    _case("WG-001", "HIGH",
          pos_tx={"amount_sats": 60_000}, pos_ctx={"balance_sats": 100_000},
          neg_ctx={"balance_sats": 10_000_000}),
    _case("WG-002", "MEDIUM", pos_ctx={"allowlist": []}),
    _case("WG-003", "CRITICAL",
          pos_ctx={"paste_address": "tb1qpaste", "displayed_address": "tb1qdisplay"},
          neg_ctx={"paste_address": RECIPIENT, "displayed_address": RECIPIENT}),
    _case("WG-004", "CRITICAL",
          pos_tx={"outputs": [_out(), _out(index=1, value=50_000, address=FOREIGN,
                                          is_change=True)]},
          pos_ctx={"change_addresses": [CHANGE], "wallet_addresses": [CHANGE]},
          neg_tx={"outputs": [_out(), _out(index=1, value=50_000, address=FOREIGN,
                                          is_change=True)]},
          neg_ctx={"change_addresses": [CHANGE, FOREIGN],
                   "wallet_addresses": [CHANGE]}),
    _case("WG-005", "HIGH", pos_tx={"sighash_type": 0x03},
          neg_tx={"sighash_type": 0x01}),
    _case("WG-006", "MEDIUM", pos_ctx={"feerate_sat_vb": 20},
          neg_ctx={"feerate_sat_vb": 12}),
    _case("WG-007", "HIGH", pos_tx={"outputs": [_out(script_type="unknown")]}),
    _case("WG-008", "LOW", pos_tx={"outputs": [_out(value=100)]},
          neg_tx={"outputs": [_out(value=100_000)]}),
    _case("WG-009", "LOW", pos_ctx={"address_history": [RECIPIENT]}),
    _case("WG-010", "HIGH",
          pos_ctx={"signing_attempts": lambda c: [c["now"] - i for i in range(4)]},
          neg_ctx={"signing_attempts": lambda c: [c["now"] - i for i in range(3)]}),
    _case("WG-011", "CRITICAL",
          pos_ctx={"nonce_valid": False, "signing_nonce": None}),
    _case("WG-012", "CRITICAL",
          pos_ctx={"host_checks": {"debugger": {"tracer_pid": 42}}},
          neg_ctx={"host_checks": {"debugger": {"tracer_pid": 0}}}),
    _case("WG-013", "CRITICAL",
          pos_ctx={"host_checks": {"env_injection": {"env": {"LD_PRELOAD": "/tmp/x.so"}}}},
          neg_ctx={"host_checks": {}}),
    _case("WG-014", "CRITICAL",
          pos_ctx={"host_checks": {"app_tamper": {"tampered": True}}},
          neg_ctx={"host_checks": {"app_tamper": {"tampered": False}}}),
    _case("WG-015", "CRITICAL",
          pos_ctx={"host_checks": {"config_tamper": {"tampered": True}}},
          neg_ctx={"host_checks": {"config_tamper": {"tampered": False}}}),
    _case("WG-016", "INFO",
          pos_tx={"outputs": [_out(index=1, value=0, script_pubkey="6a4947",
                                   script_type="op_return", address=None,
                                   data_hex="4947")]}),
    _case("WG-017", "HIGH", pos_ctx={"tab_visible": False}),
    _case("WG-018", "INFO",
          pos_tx={"inputs": [{"txid": "aa", "vout": 0, "script_sig": "",
                              "sequence": 0xFFFFFFFD, "witness": []}]}),
]


def _resolve(overrides, ctx):
    """Apply overrides; callables receive the base ctx for time-relative cases."""
    resolved = {}
    for key, value in overrides.items():
        resolved[key] = value(ctx) if callable(value) else value
    return resolved


class TestRulesMatrix(unittest.TestCase):
    def _no_rule_errors(self, findings):
        errors = [f for f in findings if f.message.startswith("Rule error")]
        self.assertEqual(errors, [], f"rule crashed: {[f.to_dict() for f in errors]}")

    def test_every_rule_positive_and_near_miss(self):
        for case in CASES:
            with self.subTest(rule=case["rule_id"], kind="positive"):
                tx = base_tx()
                tx.update(case["pos_tx"])
                ctx = base_ctx()
                ctx.update(_resolve(case["pos_ctx"], base_ctx()))
                findings = evaluate(tx, ctx)
                self._no_rule_errors(findings)
                hits = [f for f in findings if f.rule_id == case["rule_id"]]
                self.assertEqual(len(hits), 1,
                                 f"{case['rule_id']} fired {len(hits)} times: "
                                 f"{[f.to_dict() for f in findings]}")
                self.assertEqual(hits[0].severity, case["severity"])
            with self.subTest(rule=case["rule_id"], kind="near-miss"):
                tx = base_tx()
                tx.update(case["neg_tx"])
                ctx = base_ctx()
                ctx.update(_resolve(case["neg_ctx"], base_ctx()))
                findings = evaluate(tx, ctx)
                self._no_rule_errors(findings)
                self.assertEqual(
                    [f for f in findings if f.rule_id == case["rule_id"]], [])

    def test_matrix_covers_every_registered_rule(self):
        self.assertEqual(len(registry.RULES), 18)
        self.assertEqual({c["rule_id"] for c in CASES}, set(registry.RULES))
        self.assertEqual(set(registry.RULES),
                         {f"WG-{i:03d}" for i in range(1, 19)})

    def test_registry_fails_closed_on_crashing_rule(self):
        def boom(tx, ctx):
            raise RuntimeError("exploded on purpose")

        with mock.patch.dict(registry.RULES, {"WG-999": boom}):
            findings = evaluate(base_tx(), base_ctx())
        errors = [f for f in findings if f.rule_id == "WG-999"]
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].severity, "HIGH")
        self.assertIn("Rule error", errors[0].message)
        self.assertIn("RuntimeError", errors[0].message)


if __name__ == "__main__":
    unittest.main()
