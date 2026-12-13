"""Rule registry: maps rule IDs to evaluation functions.

``RULES`` holds the frozen classical set (WG-001..WG-018); ``PQ_RULES`` holds
the post-quantum rules (WG-019..WG-021).  They are kept as separate mappings so
the existing WG-001..WG-018 contract -- including its exact-count assertions --
stays stable, while :func:`evaluate` runs both sets on every transaction.
"""
from __future__ import annotations

from typing import Callable

RULES: dict[str, Callable] = {}
PQ_RULES: dict[str, Callable] = {}
RULE_VERSIONS: dict[str, int] = {}


def register(rule_id: str, version: int = 1, pq: bool = False):
    target = PQ_RULES if pq else RULES

    def decorator(fn):
        target[rule_id] = fn
        RULE_VERSIONS[rule_id] = version
        return fn
    return decorator


def evaluate(tx: dict, context: dict) -> list:
    """Run all registered rules against (tx, context). Return list of Findings."""
    from core.engine import Finding
    findings = []
    for rid, fn in list(RULES.items()) + list(PQ_RULES.items()):
        try:
            result = fn(tx, context)
            if result:
                for f in result:
                    f.rule_version = RULE_VERSIONS.get(rid, 1)
                    findings.append(f)
        except Exception as e:
            # Fail closed: a crashing rule must never silently lower the
            # verdict. HIGH blocks signing (CRITICAL would also lock down).
            findings.append(Finding(
                rule_id=rid, rule_version=RULE_VERSIONS.get(rid, 1),
                severity="HIGH",
                message=f"Rule error (evaluation failed closed): {type(e).__name__}: {e}",
                evidence={"rule_id": rid, "error": repr(e)},
            ))
    return findings


# Import the PQ rule modules so any ``import core.rules`` (or direct registry
# import) registers them. Kept at the bottom: ``register`` is already defined,
# which keeps the package's partial-initialisation import cycle safe.
from core.rules import rule_pq_legacy_address  # noqa: E402,F401
from core.rules import rule_pq_ots_reuse  # noqa: E402,F401
from core.rules import rule_pq_witness  # noqa: E402,F401
