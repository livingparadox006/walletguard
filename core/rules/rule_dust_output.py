"""WG-008: Dust output."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register
from core.sats import is_dust


@register("WG-008", version=1)
def rule_dust_output(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    for i, out in enumerate(tx.get("outputs", [])):
        val = out.get("value", 0)
        st = out.get("script_type", "p2pkh")
        if is_dust(val, st):
            findings.append(Finding(
                rule_id="WG-008",
                rule_version=1,
                severity="LOW",
                message=f"Dust output at index {i}: {val} sat",
                evidence={"output_index": i, "value": val, "script_type": st},
            ))
    return findings
