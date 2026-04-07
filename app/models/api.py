"""API request / response envelope models."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.job_description import JDMatchResult
from app.models.resume import ResumeSchema
from app.models.rewrite import RewriteFieldChange, RewriteResult
from app.models.rules import RuleReport


# ---------------------------------------------------------------------------
# Intermediate document model (output of ingestion layer)
# ---------------------------------------------------------------------------

class DocumentElement(BaseModel):
    """A single element extracted from a .docx file."""

    type: str = "paragraph"      # heading | paragraph | bullet | table_row | blank
    text: str = ""
    style_name: str = ""
    level: int = 0               # heading level or indent depth
    is_bold: bool = False
    is_italic: bool = False
    font_size: float | None = None


class RawDocument(BaseModel):
    """Raw structural representation straight from the .docx reader."""

    filename: str = ""
    elements: list[DocumentElement] = Field(default_factory=list)
    tables: list[list[list[str]]] = Field(default_factory=list)
    total_paragraphs: int = 0
    total_tables: int = 0


# ---------------------------------------------------------------------------
# API envelopes
# ---------------------------------------------------------------------------

class PipelineConfig(BaseModel):
    """User-supplied options for a pipeline run."""

    rule_profile: str = "clean_rewrite"
    template_name: str = "ats_friendly"
    enable_rewrite: bool = True
    job_description: str | None = None


class AnalyzeResponse(BaseModel):
    resume: ResumeSchema
    rule_report: RuleReport


class RewriteResponse(BaseModel):
    job_id: str = ""
    resume_original: ResumeSchema
    resume_rewritten: ResumeSchema
    rule_report: RuleReport
    changes: list[RewriteFieldChange] = Field(default_factory=list)
    jd_match: JDMatchResult | None = None
    download_url: str = ""


class PipelineResult(BaseModel):
    """Everything produced by a full pipeline run."""

    raw_document: RawDocument
    parsed_resume: ResumeSchema
    rule_report: RuleReport
    rewrite_result: RewriteResult | None = None
    jd_match: JDMatchResult | None = None
    output_docx_path: str = ""
    change_report: list[RewriteFieldChange] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    error_code: str
    message: str
    details: dict | None = None
