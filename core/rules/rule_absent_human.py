"""WG-017: Absent human."""
from __future__ import annotations

import time

from core.engine import Finding
from core.rules.registry import register


@register("WG-017", version=1)
def rule_absent_human(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    tab_visible = ctx.get("tab_visible", True)
    last_interaction = ctx.get("last_interaction_time", None)
    now = ctx.get("now", time.time())
    absent = False
    if tab_visible is False:
        absent = True
    if last_interaction is not None and (now - last_interaction) > 300:
        absent = True
    if absent:
        findings.append(Finding(
            rule_id="WG-017",
            rule_version=1,
            severity="HIGH",
            message="Absent human: tab hidden or no interaction in 5min",
            evidence={"tab_visible": tab_visible, "idle_seconds": (now - last_interaction) if last_interaction else None},
        ))
    return findings
