"""Layer C — Rule Engine.

Runs all registered rules against a ``ResumeSchema`` under a chosen profile
and produces a ``RuleReport`` with score, grade, and detailed findings.
"""

from __future__ import annotations

import logging

from app.models.resume import ResumeSchema
from app.models.rules import RuleReport, RuleResult, Severity

# Importing the rules package triggers @register_rule for every rule module
import app.rules  # noqa: F401
from app.rules.base import RULE_REGISTRY
from app.rules.profiles import matches_profile

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Scoring constants
# ---------------------------------------------------------------------------

_DEDUCTION: dict[Severity, int] = {
    Severity.critical: 10,
    Severity.warning: 5,
    Severity.suggestion: 2,
    Severity.info: 0,
}

_GRADE_BRACKETS: list[tuple[float, str]] = [
    (90, "A"),
    (80, "B"),
    (70, "C"),
    (60, "D"),
]


def _score_to_grade(score: float) -> str:
    for threshold, grade in _GRADE_BRACKETS:
        if score >= threshold:
            return grade
    return "F"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_rules(resume: ResumeSchema, profile: str = "clean_rewrite") -> RuleReport:
    """Evaluate *resume* against all rules matching *profile*."""
    results: list[RuleResult] = []

    for rule_cls in RULE_REGISTRY:
        rule = rule_cls()
        if not matches_profile(rule.rule_id, rule.profiles, profile):
            continue
        try:
            findings = rule.evaluate(resume)
            results.extend(findings)
        except Exception:
            logger.exception("Rule %s raised an exception", rule.rule_id)

    score = _compute_score(results)
    grade = _score_to_grade(score)

    return RuleReport(
        overall_score=score,
        grade=grade,
        results=results,
        profile_used=profile,
        summary=_build_summary(results, score, grade),
    )


# ---------------------------------------------------------------------------
# Internals
# ---------------------------------------------------------------------------

def _compute_score(results: list[RuleResult]) -> float:
    total_deduction = sum(_DEDUCTION.get(r.severity, 0) for r in results)
    return max(0.0, 100.0 - total_deduction)


def _build_summary(results: list[RuleResult], score: float, grade: str) -> str:
    counts = {s: 0 for s in Severity}
    for r in results:
        counts[r.severity] += 1

    parts: list[str] = [f"Overall score: {score:.0f}/100 (Grade {grade})."]
    if counts[Severity.critical]:
        parts.append(f"{counts[Severity.critical]} critical issue(s).")
    if counts[Severity.warning]:
        parts.append(f"{counts[Severity.warning]} warning(s).")
    if counts[Severity.suggestion]:
        parts.append(f"{counts[Severity.suggestion]} suggestion(s).")
    if not results:
        parts.append("No issues found — great resume!")
    return " ".join(parts)
