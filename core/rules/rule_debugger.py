"""WG-012: Debugger attached."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-012", version=1)
def rule_debugger(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    hc = ctx.get("host_checks", {}) or {}
    debugger = hc.get("debugger", {})
    tracer = None
    if isinstance(debugger, dict):
        tracer = debugger.get("tracer_pid", debugger.get("TracerPid"))
    if tracer is None:
        tracer = ctx.get("tracer_pid")
    try:
        if tracer is not None and int(tracer) != 0:
            findings.append(Finding(
                rule_id="WG-012",
                rule_version=1,
                severity="CRITICAL",
                message=f"Debugger attached (TracerPid={tracer})",
                evidence={"tracer_pid": tracer},
            ))
    except Exception:
        pass
    return findings
