"""WG-013: Library injection."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-013", version=1)
def rule_library_injection(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    hc = ctx.get("host_checks", {}) or {}
    env_inj = hc.get("env_injection", {}) or {}
    # env vars
    env_vars = env_inj.get("env", {}) if isinstance(env_inj, dict) else {}
    if env_vars.get("LD_PRELOAD") or env_vars.get("LD_AUDIT"):
        findings.append(Finding(
            rule_id="WG-013",
            rule_version=1,
            severity="CRITICAL",
            message="Library injection: LD_PRELOAD/LD_AUDIT set",
            evidence={"env": {k: env_vars.get(k) for k in ("LD_PRELOAD", "LD_AUDIT")}},
        ))
    # suspicious maps / writable .so
    suspicious = hc.get("suspicious_maps", {}) or {}
    so_files = suspicious.get("writable_so", []) if isinstance(suspicious, dict) else []
    if so_files:
        findings.append(Finding(
            rule_id="WG-013",
            rule_version=1,
            severity="CRITICAL",
            message="Library injection: writable .so from /tmp or /dev/shm",
            evidence={"files": so_files},
        ))
    # also direct ctx flags
    if ctx.get("ld_preload") or ctx.get("ld_audit"):
        findings.append(Finding(
            rule_id="WG-013",
            rule_version=1,
            severity="CRITICAL",
            message="Library injection: LD_PRELOAD/LD_AUDIT set",
            evidence={},
        ))
    return findings
