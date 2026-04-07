"""Formatting consistency rules."""

from __future__ import annotations

import re

from app.models.resume import ResumeSchema
from app.models.rules import RuleResult, Severity
from app.rules.base import ResumeRule, register_rule
from app.utils.text import ends_with_period


@register_rule
class InconsistentDates(ResumeRule):
    rule_id = "DATE_INCONSISTENT"
    title = "Inconsistent date formatting"
    severity = Severity.warning
    profiles = ["all", "ats_format"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        date_strings: list[str] = []
        for exp in resume.experience:
            if exp.start_date:
                date_strings.append(exp.start_date)
            if exp.end_date:
                date_strings.append(exp.end_date)
        for edu in resume.education:
            if edu.grad_date:
                date_strings.append(edu.grad_date)

        if not date_strings:
            return []

        # Heuristic: count how many distinct "shapes" exist
        shapes: set[str] = set()
        for d in date_strings:
            shape = re.sub(r"[A-Za-z]+", "WORD", d)
            shape = re.sub(r"\d+", "NUM", shape)
            shapes.add(shape)

        if len(shapes) > 1:
            return [self._make(
                section="dates",
                message=f"Found {len(shapes)} different date formats across the resume.",
                evidence=", ".join(date_strings[:6]),
                recommendation="Use a single format such as 'Mon YYYY' everywhere.",
            )]
        return []


@register_rule
class InconsistentPunctuation(ResumeRule):
    rule_id = "PUNCTUATION_INCONSISTENT"
    title = "Inconsistent bullet punctuation"
    severity = Severity.suggestion
    profiles = ["all", "ats_format"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        all_bullets: list[str] = []
        for exp in resume.experience:
            all_bullets.extend(exp.bullets)
        for proj in resume.projects:
            all_bullets.extend(proj.bullets)

        if len(all_bullets) < 2:
            return []

        with_period = sum(1 for b in all_bullets if ends_with_period(b))
        without_period = len(all_bullets) - with_period

        if with_period > 0 and without_period > 0:
            return [self._make(
                section="bullets",
                message=f"{with_period} bullets end with a period, {without_period} do not.",
                recommendation="Pick one style and apply it consistently.",
            )]
        return []
