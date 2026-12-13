"""WG-005: Risky sighash."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register

RISKY = {0x00000002, 0x00000003, 0x80000001, 0x80000002, 0x80000003}  # NONE, SINGLE, ANYONECANPAY variants
# SIGHASH_ALL = 0x01; default 0x01


@register("WG-005", version=1)
def rule_risky_sighash(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    sh = tx.get("sighash_type")
    if sh is None:
        sh = ctx.get("sighash_type")
    if sh is None:
        return findings
    # normalize: low byte
    low = sh & 0x1F
    anyone = bool(sh & 0x80)
    risky = low in (2, 3) or anyone
    if risky:
        findings.append(Finding(
            rule_id="WG-005",
            rule_version=1,
            severity="HIGH",
            message=f"Risky sighash type: 0x{sh:08x}",
            evidence={"sighash_type": sh},
        ))
    return findings
