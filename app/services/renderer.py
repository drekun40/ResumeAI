"""Layer E — Document Rendering.

Renders a ``ResumeSchema`` into a polished .docx using ``docxtpl`` templates.
"""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

from docxtpl import DocxTemplate

from app.core.config import settings
from app.models.resume import ResumeSchema

logger = logging.getLogger(__name__)


AVAILABLE_TEMPLATES = ["ats_friendly", "modern_professional"]


def list_templates() -> list[str]:
    """Return names of available templates."""
    return AVAILABLE_TEMPLATES


def render(resume: ResumeSchema, template_name: str = "ats_friendly") -> str:
    """Render *resume* into a .docx file, return the output file path."""
    template_path = settings.template_path / f"{template_name}.docx"
    if not template_path.exists():
        raise FileNotFoundError(
            f"Template '{template_name}' not found at {template_path}. "
            "Run `python scripts/seed_templates.py` to generate templates."
        )

    doc = DocxTemplate(str(template_path))
    context = _build_context(resume)
    doc.render(context)

    output_dir = settings.output_path
    job_id = uuid.uuid4().hex[:12]
    output_file = output_dir / f"resume_{template_name}_{job_id}.docx"
    doc.save(str(output_file))

    logger.info("Rendered resume → %s", output_file)
    return str(output_file)


def _build_context(resume: ResumeSchema) -> dict:
    """Build the Jinja2 template context from the ResumeSchema."""
    return {
        "contact": resume.contact.model_dump(),
        "summary": resume.summary,
        "education": [e.model_dump() for e in resume.education],
        "experience": [e.model_dump() for e in resume.experience],
        "projects": [p.model_dump() for p in resume.projects],
        "certifications": [c.model_dump() for c in resume.certifications],
        "skills": resume.skills.model_dump(),
        "extracurriculars": [e.model_dump() for e in resume.extracurriculars],
        # Boolean flags for conditional sections
        "has_summary": bool(resume.summary),
        "has_education": bool(resume.education),
        "has_experience": bool(resume.experience),
        "has_projects": bool(resume.projects),
        "has_certifications": bool(resume.certifications),
        "has_skills": bool(
            resume.skills.technical
            or resume.skills.tools
            or resume.skills.soft
            or resume.skills.languages
        ),
        "has_extracurriculars": bool(resume.extracurriculars),
        # Pre-joined skill strings for simple templates
        "skills_technical_str": ", ".join(resume.skills.technical),
        "skills_tools_str": ", ".join(resume.skills.tools),
        "skills_soft_str": ", ".join(resume.skills.soft),
        "skills_languages_str": ", ".join(resume.skills.languages),
        "contact_links_str": " | ".join(resume.contact.links),
    }
