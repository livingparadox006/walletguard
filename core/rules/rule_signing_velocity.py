"""WG-010: Signing velocity."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-010", version=1)
def rule_signing_velocity(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    attempts = ctx.get("signing_attempts", []) or ctx.get("signing_velocity", []) or []
    now = ctx.get("now", None)
    if now is None:
        import time
        now = time.time()
    last60 = [t for t in attempts if now - t <= 60]
    last300 = [t for t in attempts if now - t <= 300]
    if len(last60) > 3 or len(last300) > 5:
        sev = "CRITICAL" if len(last300) > 5 else "HIGH"
        findings.append(Finding(
            rule_id="WG-010",
            rule_version=1,
            severity=sev,
            message=f"Signing velocity: {len(last60)} in 60s, {len(last300)} in 5min",
            evidence={"in_60s": len(last60), "in_5min": len(last300)},
        ))
    return findings
