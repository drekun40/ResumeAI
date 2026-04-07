"""Job-description parsing and matching models."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ParsedJD(BaseModel):
    """Structured representation of a job description."""

    title: str = ""
    company: str = ""
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    qualifications: list[str] = Field(default_factory=list)
    experience_years: str = ""
    raw_text: str = ""


class JDMatchResult(BaseModel):
    """Result of comparing a resume against a job description."""

    covered_skills: list[str] = Field(default_factory=list)
    implied_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    do_not_claim: list[str] = Field(default_factory=list)
    match_score: float = Field(default=0.0, ge=0.0, le=100.0)
    tailored_summary_suggestions: list[str] = Field(default_factory=list)
    bullet_emphasis_suggestions: list[str] = Field(default_factory=list)
    interview_focus_areas: list[str] = Field(default_factory=list)
