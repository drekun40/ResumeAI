"""Section classifier — maps heading text to a SectionType enum."""

from __future__ import annotations

from enum import Enum


class SectionType(str, Enum):
    CONTACT = "contact"
    SUMMARY = "summary"
    EXPERIENCE = "experience"
    EDUCATION = "education"
    PROJECTS = "projects"
    CERTIFICATIONS = "certifications"
    SKILLS = "skills"
    EXTRACURRICULARS = "extracurriculars"
    LINKS = "links"
    UNKNOWN = "unknown"


# Keyword → section-type mapping (longest-match first within each key)
SECTION_KEYWORDS: dict[str, list[str]] = {
    "experience": [
        "professional experience", "work experience", "experience",
        "work history", "employment history", "employment",
        "relevant experience", "career history",
    ],
    "education": [
        "education", "academic background", "academic history",
    ],
    "skills": [
        "technical skills", "skills & tools", "skills and tools",
        "core competencies", "competencies", "proficiencies",
        "technologies", "skills", "tech stack",
    ],
    "projects": [
        "personal projects", "academic projects", "side projects",
        "projects", "portfolio",
    ],
    "certifications": [
        "certifications & licenses", "certifications and licenses",
        "professional certifications", "certifications",
        "licenses", "credentials",
    ],
    "summary": [
        "professional summary", "executive summary", "career objective",
        "summary of qualifications", "summary", "objective",
        "profile", "about me", "career summary",
    ],
    "extracurriculars": [
        "extracurricular activities", "activities & involvement",
        "activities and involvement", "campus involvement",
        "volunteer experience", "volunteering", "community involvement",
        "leadership experience", "leadership", "activities",
        "involvement",
    ],
    "links": [
        "links", "online presence", "websites", "portfolio links",
    ],
}


def classify_heading(heading: str) -> tuple[SectionType, float]:
    """Return ``(SectionType, confidence)`` for *heading*.

    Confidence is 1.0 for exact keyword matches, 0.85 for substring matches,
    and 0.3 for unknown headings.
    """
    normalised = heading.lower().strip().rstrip(":").strip()

    for section_key, keywords in SECTION_KEYWORDS.items():
        for kw in keywords:
            if normalised == kw:
                return SectionType(section_key), 1.0
            if kw in normalised or normalised in kw:
                return SectionType(section_key), 0.85

    return SectionType.UNKNOWN, 0.3
