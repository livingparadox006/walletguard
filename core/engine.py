"""Transaction finding model."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Finding:
    rule_id: str
    rule_version: int
    severity: str
    message: str
    evidence: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "rule_version": self.rule_version,
            "severity": self.severity,
            "message": self.message,
            "evidence": self.evidence,
        }


SEVERITY_RANK = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def max_severity(findings: list[Finding]) -> str:
    if not findings:
        return "INFO"
    return max((f.severity for f in findings), key=lambda s: SEVERITY_RANK.get(s, 0))
