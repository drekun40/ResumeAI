"""Rewrite-layer result models."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.resume import ResumeSchema


class RewriteFieldChange(BaseModel):
    """A single before/after field change applied by the rewrite layer."""

    path: str                  # JSON path, e.g. "experience[0].bullets[1]"
    original: str
    rewritten: str
    rule_justification: str = ""
    change_type: str = ""      # "rephrase" | "shorten" | "strengthen"


class RewriteResult(BaseModel):
    """Full output of the controlled rewrite layer."""

    resume: ResumeSchema
    changes: list[RewriteFieldChange] = Field(default_factory=list)
    fields_unchanged: int = 0
    fields_rewritten: int = 0
    fabrication_flags: list[str] = Field(default_factory=list)
