"""Job-description analysis API routes."""

from __future__ import annotations

from fastapi import APIRouter

from app.models.job_description import JDMatchResult, ParsedJD
from app.models.resume import ResumeSchema
from app.services.jd_matcher import match_resume_to_jd, parse_job_description

router = APIRouter(prefix="/api", tags=["job-description"])


class JDMatchRequest(ParsedJD):
    """Wraps a parsed JD with a resume for matching — not used in route body, see below."""
    pass


class AnalyzeJDRequest(ParsedJD):
    pass


@router.post("/analyze-job-description", response_model=JDMatchResult)
async def analyze_jd(
    jd_text: str,
    resume: ResumeSchema,
):
    """Parse a job description and match it against a resume."""
    jd = parse_job_description(jd_text)
    return match_resume_to_jd(resume, jd)


@router.post("/parse-job-description", response_model=ParsedJD)
async def parse_jd(jd_text: str):
    """Parse a job description into structured form."""
    return parse_job_description(jd_text)
