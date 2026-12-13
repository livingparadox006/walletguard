"""WG-006: Fee spike."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register
from app.config import FEE_SPIKE_SAT_VB


@register("WG-006", version=1)
def rule_fee_spike(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    feerate = tx.get("feerate_sat_vb", ctx.get("feerate_sat_vb", 0))
    # integer compare: convert to integer sat/vB scaled
    try:
        feerate_int = int(round(feerate))
    except Exception:
        feerate_int = 0
    median = ctx.get("fee_median_sat_vb", 0)
    try:
        median_int = int(round(median))
    except Exception:
        median_int = 0
    history = ctx.get("fee_history", []) or []
    trailing_median = 0
    if history:
        s = sorted(history)
        n = len(s)
        trailing_median = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) // 2
    spike = False
    if median_int > 0 and feerate_int > median_int + FEE_SPIKE_SAT_VB:
        spike = True
    if trailing_median > 0 and feerate_int > 2 * trailing_median:
        spike = True
    # also if no median provided, use 5 default
    if median_int == 0 and trailing_median == 0:
        if feerate_int > FEE_SPIKE_SAT_VB:
            spike = True
    if spike:
        findings.append(Finding(
            rule_id="WG-006",
            rule_version=1,
            severity="MEDIUM",
            message=f"Fee spike: {feerate_int} sat/vB (median {median_int})",
            evidence={"feerate_sat_vb": feerate_int, "median": median_int,
                      "trailing_median": trailing_median},
        ))
    return findings
