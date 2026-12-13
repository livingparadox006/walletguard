"""WG-004: Foreign change output."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


def _claims_change(out: dict) -> bool:
    """True when an output asserts it is change (enrich_tx rewrites is_change)."""
    return bool(out.get("is_change") or out.get("claimed_change") or out.get("claims_change"))


def _expected_change(tx: dict, ctx: dict) -> int | None:
    """Change amount implied by known input values and fee, independent of is_change."""
    input_values = ctx.get("input_values") or []
    inputs = tx.get("inputs", []) or []
    if input_values and len(input_values) == len(inputs):
        total_in = sum(input_values)
    else:
        total_in = ctx.get("total_input_sats")
    fee = tx.get("fee_sats", ctx.get("fee_sats"))
    if total_in is None or fee is None:
        return None
    # Only subtract outputs we can positively identify as payments.
    known_recipients = set(ctx.get("allowlist", []) or [])
    if ctx.get("recipient"):
        known_recipients.add(ctx["recipient"])
    paid = sum(
        o.get("value", 0) for o in tx.get("outputs", [])
        if o.get("address") in known_recipients and not _claims_change(o)
    )
    expected = int(total_in) - int(fee) - paid
    return expected if expected > 0 else None


@register("WG-004", version=1)
def rule_foreign_change(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    change_addrs = set(ctx.get("change_addresses", []) or [])
    wallet_addrs = set(ctx.get("wallet_addresses", []) or [])
    owned = change_addrs | wallet_addrs
    expected_change = _expected_change(tx, ctx)

    def _flag(i: int, out: dict, addr, reason: str):
        findings.append(Finding(
            rule_id="WG-004",
            rule_version=1,
            severity="CRITICAL",
            message=f"Foreign change output at index {i}: {addr} not derived from this wallet ({reason})",
            evidence={"output_index": i, "address": addr, "value": out.get("value"),
                      "reason": reason},
        ))

    for i, out in enumerate(tx.get("outputs", [])):
        if out.get("script_type") == "op_return" or out.get("is_op_return"):
            continue
        addr = out.get("address")
        # A change output must derive from the wallet's change branch. Compare
        # against change_addresses directly: enrich_tx rewrites is_change from
        # that same set, so is_change alone can never prove an output foreign.
        if _claims_change(out):
            allowed = change_addrs or owned
            if addr is None or (allowed and addr not in allowed):
                _flag(i, out, addr, "claims change but not in wallet change set")
            continue
        if addr is None or addr in owned:
            continue
        # Independent of is_change: an unowned output whose value equals the
        # implied change amount is a redirected change output. A change output
        # only exists when the tx has at least two outputs.
        if (expected_change is not None and len(tx.get("outputs", [])) >= 2
                and out.get("value") == expected_change):
            _flag(i, out, addr, "value matches implied change")
    return findings
