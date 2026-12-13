"""WG-020: Legacy address type with an exposed public key.

p2pkh reveals the public key when spent and p2pk embeds it outright, so a
quantum adversary could derive the private key. This is a migration warning,
not a block: the recipient is still valid today.
"""
from __future__ import annotations

from core.engine import Finding
from core.rules.registry import register

EXPOSED_KEY_SCRIPT_TYPES = ("p2pkh", "p2pk")


@register("WG-020", version=1, pq=True)
def rule_pq_legacy_address(tx: dict, ctx: dict) -> list[Finding]:
    script_type = ctx.get("recipient_script_type")
    if script_type not in EXPOSED_KEY_SCRIPT_TYPES:
        return []
    return [Finding(
        rule_id="WG-020",
        rule_version=1,
        severity="MEDIUM",
        message=(
            f"Legacy {script_type} recipient exposes a public key; "
            "plan migration to a post-quantum-aware address scheme"
        ),
        evidence={"recipient_script_type": script_type},
    )]
