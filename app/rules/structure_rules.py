"""Structural and section-level rules."""

from __future__ import annotations

from app.models.resume import ResumeSchema
from app.models.rules import RuleResult, Severity
from app.rules.base import ResumeRule, register_rule
from app.utils.text import GENERIC_SKILLS, word_count


@register_rule
class SummaryTooLong(ResumeRule):
    rule_id = "SUMMARY_TOO_LONG"
    title = "Summary too long"
    severity = Severity.warning
    profiles = ["all", "shorten_one_page"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        if resume.summary and word_count(resume.summary) > 60:
            return [self._make(
                section="summary",
                message=f"Summary is {word_count(resume.summary)} words — keep under 50.",
                evidence=resume.summary[:120],
                recommendation="Tighten to 2–3 impactful sentences.",
            )]
        return []


@register_rule
class SummaryMissing(ResumeRule):
    rule_id = "SUMMARY_MISSING"
    title = "No summary / objective"
    severity = Severity.suggestion
    profiles = ["all"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        if not resume.summary:
            return [self._make(
                section="summary",
                message="No professional summary detected.",
                recommendation="Add a concise 2–3 sentence summary highlighting your value proposition.",
            )]
        return []


@register_rule
class EducationTooVerbose(ResumeRule):
    rule_id = "EDUCATION_TOO_VERBOSE"
    title = "Education section too verbose"
    severity = Severity.suggestion
    profiles = ["all", "shorten_one_page"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        results: list[RuleResult] = []
        for i, edu in enumerate(resume.education):
            if len(edu.honors) > 4:
                results.append(self._make(
                    section=f"education[{i}]",
                    message=f"Education entry lists {len(edu.honors)} honors/details — consider trimming.",
                    recommendation="Keep only the most impactful 2–3 honors or coursework items.",
                ))
        return results


@register_rule
class SkillsTooGeneric(ResumeRule):
    rule_id = "SKILLS_TOO_GENERIC"
    title = "Generic skills detected"
    severity = Severity.suggestion
    profiles = ["all", "ats_format"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        all_skills = (
            resume.skills.technical
            + resume.skills.tools
            + resume.skills.soft
            + resume.skills.languages
        )
        generic_found = [s for s in all_skills if s.lower() in GENERIC_SKILLS]
        if generic_found:
            return [self._make(
                section="skills",
                message=f"Found {len(generic_found)} generic/overused skill(s).",
                evidence=", ".join(generic_found[:6]),
                recommendation="Replace with specific technologies or quantifiable competencies.",
            )]
        return []


@register_rule
class ResumeLikelyTooLong(ResumeRule):
    rule_id = "RESUME_TOO_LONG"
    title = "Resume likely too long"
    severity = Severity.warning
    profiles = ["all", "shorten_one_page"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        total_bullets = sum(len(e.bullets) for e in resume.experience)
        total_bullets += sum(len(p.bullets) for p in resume.projects)
        years_exp = len(resume.experience)

        # Heuristic: early-career (≤ 3 roles) with > 18 bullets is likely multi-page
        if years_exp <= 3 and total_bullets > 18:
            return [self._make(
                section="structure",
                message=f"{total_bullets} total bullets across {years_exp} roles — likely exceeds one page.",
                recommendation="Trim to 3–5 bullets per role, focusing on the most impactful.",
            )]
        return []


@register_rule
class ExperienceOrder(ResumeRule):
    rule_id = "EXPERIENCE_ORDER"
    title = "Experience not in reverse-chronological order"
    severity = Severity.suggestion
    profiles = ["all"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        if len(resume.experience) < 2:
            return []

        # Check if any "current" role is not first
        for i, exp in enumerate(resume.experience):
            if exp.is_current and i > 0:
                return [self._make(
                    section=f"experience[{i}]",
                    message=f'Current role "{exp.title}" at "{exp.company}" is not listed first.',
                    recommendation="Move your current role to the top of the experience section.",
                )]
        return []


@register_rule
class ExcessiveSoftSkills(ResumeRule):
    rule_id = "SKILLS_EXCESSIVE_SOFT"
    title = "Excessive soft skills"
    severity = Severity.suggestion
    profiles = ["all", "ats_format"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        if len(resume.skills.soft) > 5:
            return [self._make(
                section="skills.soft",
                message=f"Listed {len(resume.skills.soft)} soft skills — most ATS systems ignore these.",
                evidence=", ".join(resume.skills.soft[:6]),
                recommendation="Limit to 3–4 soft skills and demonstrate them through bullet points instead.",
            )]
        return []
