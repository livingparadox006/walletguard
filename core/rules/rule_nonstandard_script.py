"""WG-007: Non-standard script."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register
from core.script import is_standard


@register("WG-007", version=1)
def rule_nonstandard_script(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    for i, out in enumerate(tx.get("outputs", [])):
        st = out.get("script_type", "unknown")
        if st == "unknown" or not is_standard(st):
            findings.append(Finding(
                rule_id="WG-007",
                rule_version=1,
                severity="HIGH",
                message=f"Non-standard script at output {i}: {st}",
                evidence={"output_index": i, "script_type": st},
            ))
    # inputs p2sh redeem script unverifiable: if script_sig present and p2sh input without witness? heuristic
    for i, inp in enumerate(tx.get("inputs", [])):
        ss = inp.get("script_sig", "")
        # p2sh input: script_sig non-empty but no redeem script verification possible
        # Flag if input has script_sig longer than typical and no witness? Keep simple: flag p2sh inputs with empty witness in segwit? 
        pass
    # p2sh unverifiable redeem script: detect input spending p2sh where redeem script cannot be verified
    # We'll flag if ctx indicates
    if ctx.get("unverifiable_redeem_scripts"):
        findings.append(Finding(
            rule_id="WG-007",
            rule_version=1,
            severity="HIGH",
            message="P2SH input with unverifiable redeem script",
            evidence={},
        ))
    return findings
