"""Convenience re-exports for the models package."""

from app.models.resume import (
    ResumeSchema,
    ContactInfo,
    Education,
    Experience,
    Project,
    Certification,
    SkillsBlock,
    Extracurricular,
    ResumeMeta,
)
from app.models.rules import RuleReport, RuleResult, Severity
from app.models.rewrite import RewriteResult, RewriteFieldChange
from app.models.job_description import JDMatchResult, ParsedJD
from app.models.api import (
    DocumentElement,
    RawDocument,
    PipelineConfig,
    PipelineResult,
    AnalyzeResponse,
    RewriteResponse,
    ErrorResponse,
)

__all__ = [
    "ResumeSchema", "ContactInfo", "Education", "Experience", "Project",
    "Certification", "SkillsBlock", "Extracurricular", "ResumeMeta",
    "RuleReport", "RuleResult", "Severity",
    "RewriteResult", "RewriteFieldChange",
    "JDMatchResult", "ParsedJD",
    "DocumentElement", "RawDocument",
    "PipelineConfig", "PipelineResult",
    "AnalyzeResponse", "RewriteResponse", "ErrorResponse",
]
