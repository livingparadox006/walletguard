"""WG-014: App tamper."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-014", version=1)
def rule_app_tamper(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    hc = ctx.get("host_checks", {}) or {}
    app = hc.get("app_tamper", {}) or {}
    tampered = False
    if isinstance(app, dict):
        tampered = bool(app.get("tampered") or app.get("mismatch"))
    if ctx.get("app_tampered"):
        tampered = True
    if tampered:
        findings.append(Finding(
            rule_id="WG-014",
            rule_version=1,
            severity="CRITICAL",
            message="App tamper: file hash mismatch vs manifest",
            evidence={"app": app},
        ))
    return findings
