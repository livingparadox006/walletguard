"""WG-019: PQ one-time signature key reuse detected.

WOTS keys are one-time: a second signature with the same key index leaks the
private chains. Reuse is normally refused in sign_tx (OTSReuseError); this rule
catches the condition when it is reported by a caller or the state layer.
"""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-019", version=1, pq=True)
def rule_pq_ots_reuse(tx: dict, ctx: dict) -> list[Finding]:
    if not ctx.get("pq_key_reused"):
        return []
    evidence = {"pq_key_reused": True}
    for key in ("pq_key_id", "pq_key_index"):
        if key in ctx:
            evidence[key] = ctx[key]
    return [Finding(
        rule_id="WG-019",
        rule_version=1,
        severity="CRITICAL",
        message="PQ one-time signature key reuse detected; WOTS keys must never sign twice",
        evidence=evidence,
    )]
