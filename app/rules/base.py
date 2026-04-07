"""Abstract base class for resume rules and the global rule registry."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.models.resume import ResumeSchema
from app.models.rules import RuleResult, Severity


# ---------------------------------------------------------------------------
# Global registry — rules self-register via the @register_rule decorator
# ---------------------------------------------------------------------------

RULE_REGISTRY: list[type[ResumeRule]] = []


def register_rule(cls: type[ResumeRule]) -> type[ResumeRule]:
    """Class decorator that adds *cls* to the global rule registry."""
    RULE_REGISTRY.append(cls)
    return cls


# ---------------------------------------------------------------------------
# Base class
# ---------------------------------------------------------------------------

class ResumeRule(ABC):
    """Every concrete rule must subclass this and implement ``evaluate``."""

    rule_id: str = ""
    title: str = ""
    description: str = ""
    severity: Severity = Severity.suggestion
    profiles: list[str] = ["all"]  # which profiles activate this rule

    @abstractmethod
    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        """Return a (possibly empty) list of findings for *resume*."""
        ...

    # Convenience helper used by most concrete rules
    def _make(
        self,
        *,
        section: str = "",
        message: str = "",
        evidence: str = "",
        recommendation: str = "",
    ) -> RuleResult:
        return RuleResult(
            rule_id=self.rule_id,
            title=self.title,
            severity=self.severity,
            section=section,
            message=message,
            evidence=evidence,
            recommendation=recommendation,
            triggered=True,
        )
