"""WG-001: Large outflow detection."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register
from app.config import OUTFLOW_PCT, OUTFLOW_ABS_SATS


@register("WG-001", version=1)
def rule_large_outflow(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    amount = tx.get("amount_sats", 0)
    if not amount:
        outs = [o for o in tx.get("outputs", []) if not o.get("is_change")]
        if outs:
            amount = sum(o.get("value", 0) for o in outs)
        else:
            amount = max((o.get("value", 0) for o in tx.get("outputs", [])), default=0)
    balance = ctx.get("balance_sats", 0)
    if balance > 0 and amount > 0:
        pct = (amount / balance) * 100
        if pct > OUTFLOW_PCT or amount > OUTFLOW_ABS_SATS:
            sev = "HIGH" if (pct > 50 or amount > OUTFLOW_ABS_SATS * 2) else "MEDIUM"
            findings.append(Finding(
                rule_id="WG-001",
                rule_version=1,
                severity=sev,
                message=f"Large outflow: {amount} sat ({pct:.1f}% of balance)",
                evidence={"amount_sats": amount, "balance_sats": balance,
                          "pct": round(pct, 2), "threshold_pct": OUTFLOW_PCT},
            ))
    return findings
