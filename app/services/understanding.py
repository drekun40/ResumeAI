"""Layer B — Resume Understanding Service.

Orchestrates section classification and field extraction to transform a
``RawDocument`` into the canonical ``ResumeSchema``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field as dc_field

from app.models.api import DocumentElement, RawDocument
from app.models.resume import (
    Certification,
    ContactInfo,
    Education,
    Experience,
    Extracurricular,
    Project,
    ResumeMeta,
    ResumeSchema,
    SkillsBlock,
)
from app.services.field_extractor import (
    extract_date_range,
    extract_email,
    extract_gpa,
    extract_phone,
    extract_urls,
    split_header_line,
    strip_dates,
)
from app.services.section_classifier import SectionType, classify_heading
from app.utils.text import has_date_pattern

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Internal grouping model
# ---------------------------------------------------------------------------

@dataclass
class SectionGroup:
    heading: str | None = None
    section_type: SectionType = SectionType.UNKNOWN
    elements: list[DocumentElement] = dc_field(default_factory=list)
    confidence: float = 1.0


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def understand(raw: RawDocument) -> ResumeSchema:
    """Transform a raw ingested document into a structured ResumeSchema."""
    groups = _split_into_sections(raw.elements)
    groups = _classify_groups(groups)
    return _build_resume(groups, raw.filename)


# ---------------------------------------------------------------------------
# Step 1 — Split elements into groups by heading boundaries
# ---------------------------------------------------------------------------

def _split_into_sections(elements: list[DocumentElement]) -> list[SectionGroup]:
    groups: list[SectionGroup] = []
    current = SectionGroup()

    for elem in elements:
        if elem.type == "blank":
            continue
        if elem.type == "heading":
            if current.elements or current.heading is not None:
                groups.append(current)
            current = SectionGroup(heading=elem.text, elements=[])
        else:
            current.elements.append(elem)

    if current.elements or current.heading is not None:
        groups.append(current)

    return groups


# ---------------------------------------------------------------------------
# Step 2 — Classify each group
# ---------------------------------------------------------------------------

def _classify_groups(groups: list[SectionGroup]) -> list[SectionGroup]:
    for i, g in enumerate(groups):
        if g.heading is None:
            g.section_type = SectionType.CONTACT
            g.confidence = 0.9
        else:
            g.section_type, g.confidence = classify_heading(g.heading)

        # If unknown, try to salvage from content heuristics
        if g.section_type == SectionType.UNKNOWN and g.elements:
            g.section_type = _guess_from_content(g.elements)
            g.confidence = max(g.confidence, 0.5)

    return groups


def _guess_from_content(elements: list[DocumentElement]) -> SectionType:
    """Fallback heuristic when heading classification fails."""
    texts = " ".join(e.text for e in elements).lower()
    if any(kw in texts for kw in ("gpa", "degree", "bachelor", "master", "university", "college")):
        return SectionType.EDUCATION
    if any(kw in texts for kw in ("developed", "managed", "led", "responsible")):
        return SectionType.EXPERIENCE
    return SectionType.UNKNOWN


# ---------------------------------------------------------------------------
# Step 3 — Build the resume model
# ---------------------------------------------------------------------------

def _build_resume(groups: list[SectionGroup], filename: str) -> ResumeSchema:
    contact = ContactInfo()
    summary = ""
    experience: list[Experience] = []
    education: list[Education] = []
    projects: list[Project] = []
    certifications: list[Certification] = []
    skills = SkillsBlock()
    extracurriculars: list[Extracurricular] = []
    warnings: list[str] = []
    section_order: list[str] = []
    confidence_notes: list[str] = []

    for g in groups:
        section_order.append(g.section_type.value)
        if g.confidence < 0.7:
            confidence_notes.append(
                f"Section '{g.heading or '(header)'}' classified as "
                f"{g.section_type.value} with low confidence ({g.confidence:.2f})."
            )

        if g.section_type == SectionType.CONTACT:
            contact = _extract_contact(g.elements)
        elif g.section_type == SectionType.SUMMARY:
            summary = _extract_summary(g.elements)
        elif g.section_type == SectionType.EXPERIENCE:
            experience = _extract_experience(g.elements)
        elif g.section_type == SectionType.EDUCATION:
            education = _extract_education(g.elements)
        elif g.section_type == SectionType.PROJECTS:
            projects = _extract_projects(g.elements)
        elif g.section_type == SectionType.CERTIFICATIONS:
            certifications = _extract_certifications(g.elements)
        elif g.section_type == SectionType.SKILLS:
            skills = _extract_skills(g.elements)
        elif g.section_type == SectionType.EXTRACURRICULARS:
            extracurriculars = _extract_extracurriculars(g.elements)
        else:
            if g.heading:
                warnings.append(f"Unrecognised section: '{g.heading}'")

    return ResumeSchema(
        contact=contact,
        summary=summary,
        experience=experience,
        education=education,
        projects=projects,
        certifications=certifications,
        skills=skills,
        extracurriculars=extracurriculars,
        meta=ResumeMeta(
            source_filename=filename,
            parse_warnings=warnings,
            section_order=section_order,
            confidence_notes=confidence_notes,
        ),
    )


# ---------------------------------------------------------------------------
# Section-specific extractors
# ---------------------------------------------------------------------------

def _extract_contact(elements: list[DocumentElement]) -> ContactInfo:
    blob = "\n".join(e.text for e in elements)
    name = ""
    # Name heuristic: first non-empty, non-email, non-phone line — usually the largest/bold.
    for e in elements:
        if e.text and not extract_email(e.text) and not extract_phone(e.text):
            if e.is_bold or e.font_size and e.font_size > 13:
                name = e.text
                break
    if not name and elements:
        name = elements[0].text

    return ContactInfo(
        name=name.strip(),
        email=extract_email(blob),
        phone=extract_phone(blob),
        location=_guess_location(elements, name),
        links=extract_urls(blob),
    )


def _guess_location(elements: list[DocumentElement], name: str) -> str:
    """Try to find a city/state line among the header elements."""
    import re
    for e in elements:
        t = e.text.strip()
        if t == name:
            continue
        if extract_email(t) or extract_phone(t):
            continue
        # Heuristic: "City, ST" or "City, State"
        if re.search(r"[A-Z][a-z]+,\s*[A-Z]{2}\b", t):
            return t
    return ""


def _extract_summary(elements: list[DocumentElement]) -> str:
    return " ".join(e.text for e in elements if e.text).strip()


def _extract_experience(elements: list[DocumentElement]) -> list[Experience]:
    entries: list[Experience] = []
    current: dict | None = None

    for elem in elements:
        is_header = (
            (has_date_pattern(elem.text) and elem.type != "bullet")
            or (elem.is_bold and elem.type == "paragraph" and not has_date_pattern(elem.text) and current is None)
            or (elem.is_bold and elem.type == "paragraph" and has_date_pattern(elem.text))
        )

        if is_header and elem.type != "bullet":
            if current is not None:
                entries.append(_build_experience(current))
            current = {"header_lines": [elem.text], "bullets": []}
        elif current is None:
            # Before first entry; might be preamble text — start a new entry
            current = {"header_lines": [elem.text], "bullets": []}
        elif elem.type == "bullet":
            current["bullets"].append(elem.text.lstrip("•–—-▪◦➤›» ").strip())
        else:
            # Non-bullet paragraph inside an entry
            if not current["bullets"]:
                current["header_lines"].append(elem.text)
            else:
                current["bullets"].append(elem.text.strip())

    if current is not None:
        entries.append(_build_experience(current))

    return entries


def _build_experience(data: dict) -> Experience:
    """Parse header lines into structured Experience fields."""
    full_header = " ".join(data["header_lines"])
    start, end = extract_date_range(full_header)
    part_a, part_b, location = split_header_line(data["header_lines"][0])

    # Heuristic: if we have two header lines, second is often title or location
    title = part_b
    company = part_a
    if len(data["header_lines"]) > 1:
        second = strip_dates(data["header_lines"][1]).strip()
        if not title:
            title = second
        elif not location:
            location = second

    is_current = "present" in end.lower() if end else False
    confidence = 1.0 if (company and title and start) else 0.7

    return Experience(
        company=company,
        title=title,
        location=location,
        start_date=start,
        end_date=end,
        is_current=is_current,
        bullets=data["bullets"],
        confidence=confidence,
    )


def _extract_education(elements: list[DocumentElement]) -> list[Education]:
    entries: list[Education] = []
    current: dict | None = None

    for elem in elements:
        is_header = elem.is_bold or has_date_pattern(elem.text) and elem.type != "bullet"

        if is_header and elem.type != "bullet":
            if current is not None:
                entries.append(_build_education(current))
            current = {"header_lines": [elem.text], "extras": []}
        elif current is None:
            current = {"header_lines": [elem.text], "extras": []}
        elif elem.type == "bullet":
            current["extras"].append(elem.text.lstrip("•–—-▪◦➤›» ").strip())
        else:
            current["extras"].append(elem.text.strip())

    if current is not None:
        entries.append(_build_education(current))

    return entries


def _build_education(data: dict) -> Education:
    full_header = " ".join(data["header_lines"])
    start, end = extract_date_range(full_header)
    grad_date = end or start
    part_a, part_b, _ = split_header_line(data["header_lines"][0])

    # Try to detect degree vs school
    degree_keywords = ("bachelor", "master", "associate", "b.s", "b.a", "m.s", "m.a", "ph.d", "mba", "bs", "ba", "ms", "ma")
    school = part_a
    degree = part_b
    for header in data["header_lines"]:
        lower = header.lower()
        if any(kw in lower for kw in degree_keywords):
            degree = strip_dates(header).strip()
            break

    gpa = ""
    major = ""
    honors: list[str] = []
    for extra in data["extras"]:
        g = extract_gpa(extra)
        if g:
            gpa = g
        elif "major" in extra.lower() or "concentration" in extra.lower():
            major = extra
        else:
            honors.append(extra)

    return Education(
        school=school,
        degree=degree,
        major=major,
        gpa=gpa,
        grad_date=grad_date,
        honors=honors,
    )


def _extract_projects(elements: list[DocumentElement]) -> list[Project]:
    entries: list[Project] = []
    current: dict | None = None

    for elem in elements:
        if (elem.is_bold or elem.type == "paragraph") and elem.type != "bullet":
            if current is not None and (current["bullets"] or current["desc"]):
                entries.append(_build_project(current))
            current = {"name": elem.text, "bullets": [], "desc": ""}
        elif current is None:
            current = {"name": elem.text, "bullets": [], "desc": ""}
        elif elem.type == "bullet":
            current["bullets"].append(elem.text.lstrip("•–—-▪◦➤›» ").strip())
        else:
            if not current["desc"]:
                current["desc"] = elem.text.strip()
            else:
                current["bullets"].append(elem.text.strip())

    if current is not None and (current["name"] or current["bullets"]):
        entries.append(_build_project(current))

    return entries


def _build_project(data: dict) -> Project:
    name = strip_dates(data["name"]).strip()
    _, end = extract_date_range(data["name"])
    return Project(
        name=name,
        description=data["desc"],
        date=end,
        bullets=data["bullets"],
    )


def _extract_certifications(elements: list[DocumentElement]) -> list[Certification]:
    certs: list[Certification] = []
    for elem in elements:
        if not elem.text:
            continue
        text = elem.text.strip()
        _, end = extract_date_range(text)
        name = strip_dates(text).strip()
        # Try to split "Cert Name — Issuer"
        parts = [p.strip() for p in name.replace("–", "—").split("—") if p.strip()]
        cert_name = parts[0] if parts else name
        issuer = parts[1] if len(parts) > 1 else ""
        certs.append(Certification(name=cert_name, issuer=issuer, date=end))
    return certs


def _extract_skills(elements: list[DocumentElement]) -> SkillsBlock:
    technical: list[str] = []
    tools: list[str] = []
    soft: list[str] = []
    languages: list[str] = []

    current_category = "technical"

    for elem in elements:
        text = elem.text.strip()
        if not text:
            continue

        lower = text.lower()
        # Detect category label
        if ":" in text:
            label, _, items = text.partition(":")
            label_l = label.lower().strip()
            if any(k in label_l for k in ("tool", "framework", "platform")):
                current_category = "tools"
            elif any(k in label_l for k in ("soft", "interpersonal", "communication")):
                current_category = "soft"
            elif any(k in label_l for k in ("language", "spoken")):
                current_category = "languages"
            else:
                current_category = "technical"
            skills_list = [s.strip() for s in items.split(",") if s.strip()]
        else:
            skills_list = [s.strip() for s in text.split(",") if s.strip()]
            # If single item, might be pipe or semicolon separated
            if len(skills_list) == 1:
                skills_list = [s.strip() for s in text.replace("|", ",").replace(";", ",").split(",") if s.strip()]

        target = {"technical": technical, "tools": tools, "soft": soft, "languages": languages}[current_category]
        target.extend(skills_list)

    return SkillsBlock(technical=technical, tools=tools, soft=soft, languages=languages)


def _extract_extracurriculars(elements: list[DocumentElement]) -> list[Extracurricular]:
    entries: list[Extracurricular] = []
    current: dict | None = None

    for elem in elements:
        if (elem.is_bold or elem.type == "paragraph") and elem.type != "bullet":
            if current is not None:
                entries.append(_build_extracurricular(current))
            current = {"header": elem.text, "bullets": []}
        elif current is None:
            current = {"header": elem.text, "bullets": []}
        elif elem.type == "bullet":
            current["bullets"].append(elem.text.lstrip("•–—-▪◦➤›» ").strip())
        else:
            current["bullets"].append(elem.text.strip())

    if current is not None:
        entries.append(_build_extracurricular(current))

    return entries


def _build_extracurricular(data: dict) -> Extracurricular:
    header = data["header"]
    _, end = extract_date_range(header)
    part_a, part_b, _ = split_header_line(header)
    return Extracurricular(
        organization=part_a,
        role=part_b,
        date=end,
        bullets=data["bullets"],
    )
