"""WG-003: Recipient mismatch."""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register


@register("WG-003", version=1)
def rule_recipient_mismatch(tx: dict, ctx: dict) -> list[Finding]:
    findings = []
    paste = ctx.get("paste_address")
    displayed = ctx.get("displayed_address")
    encoded = ctx.get("encoded_address")
    # encoded can also be derived from tx outputs
    if encoded is None:
        outs = [o.get("address") for o in tx.get("outputs", []) if not o.get("is_change")]
        if outs:
            encoded = outs[0]
    addrs = [a for a in (paste, displayed, encoded) if a]
    if len(set(addrs)) > 1:
        findings.append(Finding(
            rule_id="WG-003",
            rule_version=1,
            severity="CRITICAL",
            message="Recipient mismatch: pasted/displayed/encoded addresses differ",
            evidence={"pasted": paste, "displayed": displayed, "encoded": encoded},
        ))
    return findings
