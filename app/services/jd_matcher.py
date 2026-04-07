"""Job Description Matcher.

Parses a pasted job description, extracts skill requirements, and compares
them against a parsed resume to produce a ``JDMatchResult``.
"""

from __future__ import annotations

import logging
import re

from app.models.job_description import JDMatchResult, ParsedJD
from app.models.resume import ResumeSchema
from app.utils.text import normalize_skill

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_job_description(text: str) -> ParsedJD:
    """Extract structured information from raw JD text."""
    lines = text.strip().splitlines()
    title = _guess_title(lines)
    company = _guess_company(lines)

    sections = _split_jd_sections(text)

    required: list[str] = []
    preferred: list[str] = []
    responsibilities: list[str] = []
    qualifications: list[str] = []

    for heading, body in sections:
        lower_heading = heading.lower()
        items = _extract_items(body)
        if any(k in lower_heading for k in ("required", "must have", "minimum")):
            required.extend(items)
        elif any(k in lower_heading for k in ("preferred", "nice to have", "bonus", "plus")):
            preferred.extend(items)
        elif any(k in lower_heading for k in ("responsibilit", "duties", "role")):
            responsibilities.extend(items)
        elif any(k in lower_heading for k in ("qualif", "requirement", "skill")):
            qualifications.extend(items)
        else:
            # Default: treat as qualifications
            qualifications.extend(items)

    # Extract skills from all collected text
    all_text = " ".join(required + preferred + qualifications)
    skill_phrases = _extract_skill_phrases(all_text)
    required_skills = list(set(normalize_skill(s) for s in (required + skill_phrases)))
    preferred_skills = list(set(normalize_skill(s) for s in preferred))

    exp_years = _extract_experience_years(text)

    return ParsedJD(
        title=title,
        company=company,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        responsibilities=responsibilities,
        qualifications=qualifications,
        experience_years=exp_years,
        raw_text=text,
    )


def match_resume_to_jd(resume: ResumeSchema, jd: ParsedJD) -> JDMatchResult:
    """Compare *resume* against *jd* and produce a match result."""
    # Build the resume's skill set
    resume_skills: set[str] = set()
    for s in resume.skills.technical + resume.skills.tools + resume.skills.languages:
        resume_skills.add(normalize_skill(s))

    # Also extract skills mentioned in bullets
    for exp in resume.experience:
        for bullet in exp.bullets:
            resume_skills.update(_extract_skill_phrases(bullet))
        for tech in exp.technologies:
            resume_skills.add(normalize_skill(tech))
    for proj in resume.projects:
        for tech in proj.technologies:
            resume_skills.add(normalize_skill(tech))

    jd_skills = set(jd.required_skills + jd.preferred_skills)

    covered = sorted(resume_skills & jd_skills)
    missing = sorted(jd_skills - resume_skills)

    # Implied skills — things the resume mentions in context but not in skills list
    implied: list[str] = []
    do_not_claim: list[str] = []
    for skill in missing:
        if _skill_implied_in_text(skill, resume):
            implied.append(skill)
        else:
            do_not_claim.append(skill)

    # Score
    total = len(jd_skills) or 1
    match_score = round((len(covered) + 0.5 * len(implied)) / total * 100, 1)
    match_score = min(match_score, 100.0)

    # Suggestions
    summary_suggestions = _generate_summary_suggestions(resume, jd, missing)
    bullet_suggestions = _generate_bullet_suggestions(covered, missing)
    interview_areas = missing[:5] if missing else []

    return JDMatchResult(
        covered_skills=covered,
        implied_skills=implied,
        missing_skills=sorted(set(missing) - set(implied)),
        do_not_claim=do_not_claim,
        match_score=match_score,
        tailored_summary_suggestions=summary_suggestions,
        bullet_emphasis_suggestions=bullet_suggestions,
        interview_focus_areas=interview_areas,
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _guess_title(lines: list[str]) -> str:
    if lines:
        return lines[0].strip()
    return ""


def _guess_company(lines: list[str]) -> str:
    for line in lines[:5]:
        lower = line.lower()
        if any(k in lower for k in ("company", "organization", "inc", "llc", "corp")):
            return line.strip()
    if len(lines) > 1:
        return lines[1].strip()
    return ""


def _split_jd_sections(text: str) -> list[tuple[str, str]]:
    """Split JD text into (heading, body) tuples."""
    # Match lines that look like section headings (bold-style or ending with colon)
    heading_re = re.compile(r"^(?:[A-Z][A-Za-z &/]+:?|[A-Z ]{3,}:?)$", re.MULTILINE)
    parts: list[tuple[str, str]] = []
    splits = heading_re.split(text)
    headings = heading_re.findall(text)

    if splits and splits[0].strip():
        parts.append(("intro", splits[0]))

    for i, heading in enumerate(headings):
        body = splits[i + 1] if i + 1 < len(splits) else ""
        parts.append((heading.strip().rstrip(":"), body))

    if not parts:
        parts.append(("general", text))

    return parts


def _extract_items(text: str) -> list[str]:
    """Extract bullet-like items from text."""
    items: list[str] = []
    for line in text.strip().splitlines():
        line = line.strip().lstrip("•–—-▪◦➤›»*·0123456789.) ")
        if line:
            items.append(line)
    return items


def _extract_skill_phrases(text: str) -> list[str]:
    """Pull out probable skill / technology names from text."""
    # Match capitalised words or known tech patterns
    skills: list[str] = []
    # Technology patterns: e.g., Python, React, AWS, CI/CD, Node.js
    tech_re = re.compile(r"\b[A-Z][a-zA-Z+#.]*(?:\.js)?\b")
    matches = tech_re.findall(text)
    for m in matches:
        normalised = normalize_skill(m)
        if len(normalised) > 1:
            skills.append(normalised)
    return skills


def _extract_experience_years(text: str) -> str:
    m = re.search(r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s+)?(?:experience)?", text, re.IGNORECASE)
    return m.group(0) if m else ""


def _skill_implied_in_text(skill: str, resume: ResumeSchema) -> bool:
    """Check if *skill* is mentioned anywhere in the resume text."""
    blob = " ".join(
        b for exp in resume.experience for b in exp.bullets
    ) + " " + " ".join(
        b for proj in resume.projects for b in proj.bullets
    ) + " " + resume.summary
    return skill.lower() in blob.lower()


def _generate_summary_suggestions(resume: ResumeSchema, jd: ParsedJD, missing: list[str]) -> list[str]:
    suggestions: list[str] = []
    if jd.title:
        suggestions.append(f"Consider tailoring your summary to highlight relevance to the '{jd.title}' role.")
    if missing:
        top_missing = ", ".join(missing[:3])
        suggestions.append(
            f"If you have exposure to {top_missing}, consider mentioning them in your summary."
        )
    return suggestions


def _generate_bullet_suggestions(covered: list[str], missing: list[str]) -> list[str]:
    suggestions: list[str] = []
    if covered:
        suggestions.append(
            f"Emphasise your experience with: {', '.join(covered[:5])} — these match the JD."
        )
    if missing:
        suggestions.append(
            f"Consider adding context around: {', '.join(missing[:3])} if applicable."
        )
    return suggestions
