"""Bullet-quality rules for experience and project sections."""

from __future__ import annotations

from app.models.resume import ResumeSchema
from app.models.rules import RuleResult, Severity
from app.rules.base import ResumeRule, register_rule
from app.utils.text import (
    contains_metrics,
    has_weak_phrasing,
    starts_with_action_verb,
    word_count,
)


@register_rule
class BulletNoActionVerb(ResumeRule):
    rule_id = "BULLET_NO_ACTION_VERB"
    title = "Bullet missing action verb"
    severity = Severity.warning
    profiles = ["all", "stronger_bullets"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        results: list[RuleResult] = []
        for i, exp in enumerate(resume.experience):
            for j, bullet in enumerate(exp.bullets):
                if bullet and not starts_with_action_verb(bullet):
                    results.append(self._make(
                        section=f"experience[{i}].bullets[{j}]",
                        message="Bullet does not start with a strong action verb.",
                        evidence=bullet[:80],
                        recommendation="Begin with a past-tense action verb (e.g. Developed, Led, Designed).",
                    ))
        for i, proj in enumerate(resume.projects):
            for j, bullet in enumerate(proj.bullets):
                if bullet and not starts_with_action_verb(bullet):
                    results.append(self._make(
                        section=f"projects[{i}].bullets[{j}]",
                        message="Project bullet does not start with a strong action verb.",
                        evidence=bullet[:80],
                        recommendation="Begin with a past-tense action verb.",
                    ))
        return results


@register_rule
class BulletNoMetrics(ResumeRule):
    rule_id = "BULLET_NO_METRICS"
    title = "Bullet missing measurable outcome"
    severity = Severity.suggestion
    profiles = ["all", "stronger_bullets"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        results: list[RuleResult] = []
        for i, exp in enumerate(resume.experience):
            for j, bullet in enumerate(exp.bullets):
                if bullet and not contains_metrics(bullet):
                    results.append(self._make(
                        section=f"experience[{i}].bullets[{j}]",
                        message="No quantifiable outcome detected.",
                        evidence=bullet[:80],
                        recommendation="Add numbers, percentages, or dollar amounts where possible.",
                    ))
        return results


@register_rule
class BulletTooLong(ResumeRule):
    rule_id = "BULLET_TOO_LONG"
    title = "Bullet too long"
    severity = Severity.warning
    profiles = ["all", "shorten_one_page"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        results: list[RuleResult] = []
        for i, exp in enumerate(resume.experience):
            for j, bullet in enumerate(exp.bullets):
                wc = word_count(bullet)
                if wc > 25:
                    results.append(self._make(
                        section=f"experience[{i}].bullets[{j}]",
                        message=f"Bullet is {wc} words — aim for ≤ 20.",
                        evidence=bullet[:80],
                        recommendation="Tighten to one concise line.",
                    ))
        return results


@register_rule
class BulletWeakPhrasing(ResumeRule):
    rule_id = "BULLET_WEAK_PHRASING"
    title = "Weak phrasing detected"
    severity = Severity.suggestion
    profiles = ["all", "stronger_bullets"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        results: list[RuleResult] = []
        for i, exp in enumerate(resume.experience):
            for j, bullet in enumerate(exp.bullets):
                weak = has_weak_phrasing(bullet)
                if weak:
                    results.append(self._make(
                        section=f"experience[{i}].bullets[{j}]",
                        message=f'Contains weak phrase: "{weak}".',
                        evidence=bullet[:80],
                        recommendation="Replace with a direct action verb.",
                    ))
        return results
