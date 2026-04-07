"""Pipeline orchestrator — runs the full ingestion → render flow."""

from __future__ import annotations

import logging

from app.models.api import PipelineConfig, PipelineResult
from app.models.job_description import JDMatchResult
from app.models.rewrite import RewriteResult
from app.services.ingestion import ingest_bytes
from app.services.jd_matcher import match_resume_to_jd, parse_job_description
from app.services.renderer import render
from app.services.rewrite import rewrite_resume
from app.services.rule_engine import run_rules
from app.services.understanding import understand

logger = logging.getLogger(__name__)


def run_pipeline(
    filename: str,
    file_bytes: bytes,
    config: PipelineConfig | None = None,
) -> PipelineResult:
    """Execute the full resume processing pipeline.

    Parameters
    ----------
    filename:
        Original filename of the uploaded .docx.
    file_bytes:
        Raw bytes of the .docx document.
    config:
        Pipeline configuration (profile, template, etc.).
    """
    cfg = config or PipelineConfig()
    logger.info("Pipeline start — file=%s profile=%s template=%s", filename, cfg.rule_profile, cfg.template_name)

    # Layer A — Ingestion
    raw = ingest_bytes(filename, file_bytes)
    logger.info("Ingestion complete: %d elements", len(raw.elements))

    # Layer B — Understanding
    resume = understand(raw)
    logger.info("Understanding complete: %d experience, %d education", len(resume.experience), len(resume.education))

    # Layer C — Rule Engine
    report = run_rules(resume, cfg.rule_profile)
    logger.info("Rules complete: score=%.0f grade=%s issues=%d", report.overall_score, report.grade, len(report.results))

    # Layer D — Rewrite (optional)
    rewrite_result: RewriteResult | None = None
    final_resume = resume
    if cfg.enable_rewrite:
        rewrite_result = rewrite_resume(resume, report)
        final_resume = rewrite_result.resume
        logger.info("Rewrite complete: %d changes, %d unchanged", rewrite_result.fields_rewritten, rewrite_result.fields_unchanged)
        if rewrite_result.fabrication_flags:
            logger.warning("Fabrication flags: %s", rewrite_result.fabrication_flags)

    # JD Match (optional)
    jd_match: JDMatchResult | None = None
    if cfg.job_description:
        jd = parse_job_description(cfg.job_description)
        jd_match = match_resume_to_jd(final_resume, jd)
        logger.info("JD match: score=%.1f covered=%d missing=%d", jd_match.match_score, len(jd_match.covered_skills), len(jd_match.missing_skills))

    # Layer E — Rendering
    output_path = ""
    try:
        output_path = render(final_resume, cfg.template_name)
        logger.info("Rendering complete → %s", output_path)
    except FileNotFoundError:
        logger.warning("Template not found — skipping rendering. Run `python scripts/seed_templates.py`.")

    return PipelineResult(
        raw_document=raw,
        parsed_resume=resume,
        rule_report=report,
        rewrite_result=rewrite_result,
        jd_match=jd_match,
        output_docx_path=output_path,
        change_report=rewrite_result.changes if rewrite_result else [],
    )
