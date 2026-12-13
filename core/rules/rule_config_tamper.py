"""WG-015: Config tamper."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-015", version=1)
def rule_config_tamper(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    hc = ctx.get("host_checks", {}) or {}
    cfg = hc.get("config_tamper", {}) or {}
    tampered = False
    if isinstance(cfg, dict):
        tampered = bool(cfg.get("tampered") or cfg.get("mismatch"))
    if ctx.get("config_tampered"):
        tampered = True
    if tampered:
        findings.append(Finding(
            rule_id="WG-015",
            rule_version=1,
            severity="CRITICAL",
            message="Config tamper: allowlist/threshold checksum mismatch",
            evidence={"config": cfg},
        ))
    return findings
