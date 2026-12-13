"""WG-021: PQ witness missing while the caller requires one.

Classical-only signing when ``require_pq`` is set. LOW severity: it is a
capability gap, not an active attack.
"""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-021", version=1, pq=True)
def rule_pq_witness(tx: dict, ctx: dict) -> list[Finding]:
    if ctx.get("require_pq") is not True or ctx.get("pq_scheme"):
        return []
    return [Finding(
        rule_id="WG-021",
        rule_version=1,
        severity="LOW",
        message="PQ witness missing: classical-only signing while require_pq is set",
        evidence={"require_pq": True, "pq_scheme": ctx.get("pq_scheme")},
    )]
