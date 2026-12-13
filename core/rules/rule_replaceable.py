"""WG-018: Replaceable transaction (RBF)."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-018", version=1)
def rule_replaceable(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    for inp in tx.get("inputs", []):
        seq = inp.get("sequence", 0xFFFFFFFF)
        if seq < 0xFFFFFFFE:
            findings.append(Finding(
                rule_id="WG-018",
                rule_version=1,
                severity="INFO",
                message="Replaceable transaction (RBF enabled)",
                evidence={"sequence": seq},
            ))
            break
    return findings
