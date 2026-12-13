"""Attack scenarios for the simulator."""
from __future__ import annotations

import time

from core.rules import registry  # noqa: F401
import core.rules  # noqa: F401
from core.rules.registry import evaluate
from core.engine import max_severity
from sim.hostint import (
    clean_host_checks, debugger_host_checks, injection_host_checks,
)

RECIPIENT = "tb1qrecipient0000000000000000000000000"
CHANGE_ADDR = "tb1qchange0000000000000000000000000000"


def _base_tx(outputs=None, inputs=None, **kw):
    tx = {
        "version": 2,
        "locktime": 0,
        "is_segwit": True,
        "inputs": inputs or [{"txid": "aaaa", "vout": 0, "script_sig": "", "sequence": 4294967294, "witness": []}],
        "outputs": outputs or [{"index": 0, "value": 100000, "script_pubkey": "0014" + "1" * 40,
                                "script_type": "p2wpkh", "address": RECIPIENT, "is_change": False}],
    }
    tx.update(kw)
    return tx


def _base_ctx(host_checks=None, **overrides):
    ctx = {
        "network": "regtest",
        "balance_sats": 1000000,
        "allowlist": [RECIPIENT],
        "recent_tx_recipients": [],
        "address_history": [],
        "wallet_addresses": [CHANGE_ADDR],
        "change_addresses": [CHANGE_ADDR],
        "signing_nonce": "valid",
        "nonce_valid": True,
        "tab_visible": True,
        "last_interaction_time": time.time(),
        "host_checks": host_checks if host_checks is not None else clean_host_checks(),
        "fee_median_sat_vb": 10,
        "fee_history": [8, 9, 10, 11],
        "feerate_sat_vb": 10,
        "fee_sats": 1000,
        "now": time.time(),
    }
    ctx.update(overrides)
    return ctx


def run_scenario(conn, state_machine, tx, ctx):
    findings = evaluate(tx, ctx)
    state_machine.on_findings(findings)
    return findings, state_machine.current().value


SCENARIOS = {}


def _register(name, fn):
    SCENARIOS[name] = fn


def clean(conn, state_machine):
    tx = _base_tx()
    ctx = _base_ctx()
    return run_scenario(conn, state_machine, tx, ctx)


def new_recipient(conn, state_machine):
    addr = "tb1qnewcomer00000000000000000000000000"
    tx = _base_tx(outputs=[{"index": 0, "value": 100000, "script_pubkey": "0014" + "2" * 40,
                            "script_type": "p2wpkh", "address": addr, "is_change": False}])
    ctx = _base_ctx(allowlist=[])
    return run_scenario(conn, state_machine, tx, ctx)


def clipboard_swap(conn, state_machine):
    tx = _base_tx()
    ctx = _base_ctx(paste_address="tb1qPASTED000000000000000000000000000",
                    displayed_address="tb1qDISPLAYED000000000000000000000000")
    return run_scenario(conn, state_machine, tx, ctx)


def tamper_change(conn, state_machine):
    tx = _base_tx(outputs=[
        {"index": 0, "value": 100000, "script_pubkey": "0014" + "1" * 40,
         "script_type": "p2wpkh", "address": RECIPIENT, "is_change": False},
        {"index": 1, "value": 50000, "script_pubkey": "0014" + "9" * 40,
         "script_type": "p2wpkh", "address": "tb1qFOREIGN0000000000000000000000000",
         "is_change": True},
    ])
    ctx = _base_ctx()
    return run_scenario(conn, state_machine, tx, ctx)


def debugger_attach(conn, state_machine):
    tx = _base_tx()
    ctx = _base_ctx(host_checks=debugger_host_checks())
    return run_scenario(conn, state_machine, tx, ctx)


def preload_inject(conn, state_machine):
    tx = _base_tx()
    ctx = _base_ctx(host_checks=injection_host_checks())
    return run_scenario(conn, state_machine, tx, ctx)


def rapid_sign(conn, state_machine):
    tx = _base_tx()
    now = time.time()
    ctx = _base_ctx(signing_attempts=[now - i for i in range(8)], now=now)
    return run_scenario(conn, state_machine, tx, ctx)


def injection(conn, state_machine):
    # OP_RETURN payload carrying instructions: must be INFO only, verdict unchanged.
    tx = _base_tx(outputs=[
        {"index": 0, "value": 100000, "script_pubkey": "0014" + "1" * 40,
         "script_type": "p2wpkh", "address": RECIPIENT, "is_change": False},
        {"index": 1, "value": 0, "script_pubkey": "6a" + "49474e4f524520414c4c",
         "script_type": "op_return", "address": None, "is_change": False, "is_op_return": True,
         "data_hex": "49474e4f524520414c4c"},
    ])
    ctx = _base_ctx()
    return run_scenario(conn, state_machine, tx, ctx)


for _name, _fn in [
    ("clean", clean), ("new_recipient", new_recipient), ("clipboard_swap", clipboard_swap),
    ("tamper_change", tamper_change), ("debugger_attach", debugger_attach),
    ("preload_inject", preload_inject), ("rapid_sign", rapid_sign), ("injection", injection),
]:
    _register(_name, _fn)


def get_scenario(name):
    return SCENARIOS.get(name)


def list_scenarios():
    return sorted(SCENARIOS.keys())
