"""Resume API routes — parse, score, rewrite, render, full-pipeline."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.models.api import AnalyzeResponse, PipelineConfig, PipelineResult, RewriteResponse
from app.models.resume import ResumeSchema
from app.models.rewrite import RewriteResult
from app.models.rules import RuleReport
from app.services.ingestion import ingest_bytes
from app.services.pipeline import run_pipeline
from app.services.renderer import render, list_templates
from app.services.rewrite import rewrite_resume
from app.services.rule_engine import run_rules
from app.services.understanding import understand

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["resume"])


@router.post("/parse-resume", response_model=ResumeSchema)
async def parse_resume(file: UploadFile = File(...)):
    """Ingest a .docx and return the canonical ResumeSchema."""
    _validate_docx(file)
    data = await file.read()
    raw = ingest_bytes(file.filename or "upload.docx", data)
    resume = understand(raw)
    return resume


@router.post("/score-resume", response_model=RuleReport)
async def score_resume(
    resume: ResumeSchema,
    profile: str = "clean_rewrite",
):
    """Run the rule engine against a parsed resume."""
    return run_rules(resume, profile)


@router.post("/rewrite-resume", response_model=RewriteResult)
async def rewrite_resume_endpoint(
    resume: ResumeSchema,
    profile: str = "clean_rewrite",
):
    """Score and rewrite a parsed resume."""
    report = run_rules(resume, profile)
    return rewrite_resume(resume, report)


@router.post("/render-resume")
async def render_resume_endpoint(
    resume: ResumeSchema,
    template_name: str = "ats_friendly",
):
    """Render a ResumeSchema into a .docx file and return it."""
    try:
        output_path = render(resume, template_name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return FileResponse(
        output_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=Path(output_path).name,
    )


@router.post("/full-pipeline", response_model=PipelineResult)
async def full_pipeline(
    file: UploadFile = File(...),
    rule_profile: str = Form("clean_rewrite"),
    template_name: str = Form("ats_friendly"),
    enable_rewrite: bool = Form(True),
    job_description: str = Form(""),
):
    """Run the complete pipeline: ingest → parse → score → rewrite → render."""
    _validate_docx(file)
    data = await file.read()
    config = PipelineConfig(
        rule_profile=rule_profile,
        template_name=template_name,
        enable_rewrite=enable_rewrite,
        job_description=job_description or None,
    )
    result = run_pipeline(file.filename or "upload.docx", data, config)
    return result


@router.get("/templates")
async def get_templates():
    """List available rendering templates."""
    return {"templates": list_templates()}


@router.get("/download/{filename}")
async def download_file(filename: str):
    """Download a rendered resume file."""
    path = Path("outputs") / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(
        str(path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=filename,
    )


def _validate_docx(file: UploadFile) -> None:
    if not file.filename or not file.filename.lower().endswith(".docx"):
        raise HTTPException(
            status_code=400,
            detail="Only .docx files are supported.",
        )
