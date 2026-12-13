"""WG-002: Unknown counterparty."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-002", version=1)
def rule_unknown_counterparty(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    allowlist = set(ctx.get("allowlist", []) or [])
    recent = set(ctx.get("recent_tx_recipients", []) or [])
    addr_history = set(ctx.get("address_history", []) or [])
    for out in tx.get("outputs", []):
        addr = out.get("address")
        if not addr or out.get("is_change"):
            continue
        if addr in allowlist:
            continue
        if addr in recent or addr in addr_history:
            continue
        findings.append(Finding(
            rule_id="WG-002",
            rule_version=1,
            severity="MEDIUM",
            message=f"Unknown counterparty: {addr} not allowlisted and never transacted",
            evidence={"address": addr},
        ))
    return findings
