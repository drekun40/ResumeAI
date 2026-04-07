"""Canonical resume schema — the single source of truth for all resume data."""

from __future__ import annotations

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Sub-models
# ---------------------------------------------------------------------------

class ContactInfo(BaseModel):
    """Contact / header block."""
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    links: list[str] = Field(default_factory=list)


class Education(BaseModel):
    school: str = ""
    degree: str = ""
    major: str = ""
    minor: str = ""
    gpa: str = ""
    grad_date: str = ""
    honors: list[str] = Field(default_factory=list)


class Experience(BaseModel):
    company: str = ""
    title: str = ""
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    is_current: bool = False
    bullets: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class Project(BaseModel):
    name: str = ""
    role: str = ""
    date: str = ""
    description: str = ""
    bullets: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)


class Certification(BaseModel):
    name: str = ""
    issuer: str = ""
    date: str = ""
    expires: str = ""
    credential_id: str = ""


class SkillsBlock(BaseModel):
    technical: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    soft: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)


class Extracurricular(BaseModel):
    organization: str = ""
    role: str = ""
    date: str = ""
    bullets: list[str] = Field(default_factory=list)


class ResumeMeta(BaseModel):
    source_filename: str = ""
    parse_warnings: list[str] = Field(default_factory=list)
    section_order: list[str] = Field(default_factory=list)
    confidence_notes: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Root model
# ---------------------------------------------------------------------------

class ResumeSchema(BaseModel):
    """Complete canonical representation of a parsed resume."""

    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = ""
    education: list[Education] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    skills: SkillsBlock = Field(default_factory=SkillsBlock)
    extracurriculars: list[Extracurricular] = Field(default_factory=list)
    meta: ResumeMeta = Field(default_factory=ResumeMeta)
