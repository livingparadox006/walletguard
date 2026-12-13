"""WG-016: Opaque payload (OP_RETURN) detection."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-016", version=1)
def rule_opaque_payload(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    outputs = tx.get("outputs", [])
    for i, out in enumerate(outputs):
        if out.get("script_type") == "op_return" or out.get("is_op_return"):
            findings.append(Finding(
                rule_id="WG-016",
                rule_version=1,
                severity="INFO",
                message=f"OP_RETURN output at index {i} (treated as untrusted data)",
                evidence={"output_index": i, "data_hex": out.get("data_hex", "")},
            ))
    return findings
