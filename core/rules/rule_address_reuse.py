"""WG-009: Address reuse."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-009", version=1)
def rule_address_reuse(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    history = set(ctx.get("address_history", []) or [])
    recent = set(ctx.get("recent_tx_recipients", []) or [])
    used = history | recent
    for out in tx.get("outputs", []):
        addr = out.get("address")
        if not addr or out.get("is_change"):
            continue
        if addr in used:
            findings.append(Finding(
                rule_id="WG-009",
                rule_version=1,
                severity="LOW",
                message=f"Address reuse: {addr} used before",
                evidence={"address": addr},
            ))
    return findings
