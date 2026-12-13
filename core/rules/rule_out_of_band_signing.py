"""WG-011: Out-of-band signing."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-011", version=1)
def rule_out_of_band_signing(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    nonce = ctx.get("signing_nonce", None)
    # valid nonce could be a truthy token or ctx flag
    valid = ctx.get("nonce_valid", None)
    if valid is None:
        valid = bool(nonce)
    if not valid:
        findings.append(Finding(
            rule_id="WG-011",
            rule_version=1,
            severity="CRITICAL",
            message="Sign request without valid UI nonce (out-of-band signing)",
            evidence={"nonce": nonce},
        ))
    return findings
