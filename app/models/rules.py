"""Rule-engine result models."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Severity(str, Enum):
    critical = "critical"
    warning = "warning"
    suggestion = "suggestion"
    info = "info"


class RuleResult(BaseModel):
    """A single finding produced by a resume rule."""

    rule_id: str
    title: str = ""
    severity: Severity
    section: str = ""          # e.g. "experience[0].bullets[2]"
    message: str = ""
    evidence: str = ""
    recommendation: str = ""
    triggered: bool = True


class RuleReport(BaseModel):
    """Aggregated output of all rules for a single resume."""

    overall_score: float = Field(default=100.0, ge=0.0, le=100.0)
    grade: str = "A"
    results: list[RuleResult] = Field(default_factory=list)
    profile_used: str = "clean_rewrite"
    summary: str = ""
