#!/usr/bin/env python3
"""Generate starter .docx templates for the Resume Rewrite Agent.

Each template is a real .docx file with Jinja2 / docxtpl placeholders.
Run this once before using the renderer:

    python scripts/seed_templates.py
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor


TEMPLATE_DIR = Path("app/templates")


def _add_heading(doc: Document, text: str, level: int = 1, color: RGBColor | None = None):
    h = doc.add_heading(text, level=level)
    if color:
        for run in h.runs:
            run.font.color.rgb = color


def _add_para(doc: Document, text: str, bold: bool = False, size: int = 11, alignment=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold
    if alignment:
        p.alignment = alignment
    return p


def _add_jinja_block(doc: Document, text: str, size: int = 11):
    """Add a paragraph containing a Jinja2 tag — docxtpl will process it."""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    return p


def create_ats_friendly():
    """ATS-friendly template — minimal formatting, standard fonts."""
    doc = Document()

    # Set default font
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Calibri"
    font.size = Pt(11)
    font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    # Header — name
    name_p = doc.add_paragraph()
    name_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name_run = name_p.add_run("{{ contact.name }}")
    name_run.bold = True
    name_run.font.size = Pt(22)
    name_run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)

    # Contact line
    contact_p = doc.add_paragraph()
    contact_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact_run = contact_p.add_run(
        "{{ contact.email }}{% if contact.phone %} | {{ contact.phone }}{% endif %}"
        "{% if contact.location %} | {{ contact.location }}{% endif %}"
    )
    contact_run.font.size = Pt(10)
    contact_run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    # Links
    links_p = doc.add_paragraph()
    links_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    lr = links_p.add_run("{% if contact_links_str %}{{ contact_links_str }}{% endif %}")
    lr.font.size = Pt(9)
    lr.font.color.rgb = RGBColor(0x44, 0x66, 0x99)

    # Horizontal rule
    doc.add_paragraph("─" * 72)

    # Summary
    _add_jinja_block(doc, "{% if has_summary %}")
    _add_heading(doc, "PROFESSIONAL SUMMARY", level=2)
    _add_jinja_block(doc, "{{ summary }}")
    _add_jinja_block(doc, "{% endif %}")

    # Experience
    _add_jinja_block(doc, "{% if has_experience %}")
    _add_heading(doc, "EXPERIENCE", level=2)
    _add_jinja_block(doc, "{% for exp in experience %}")
    p = doc.add_paragraph()
    r1 = p.add_run("{{ exp.title }}")
    r1.bold = True
    r1.font.size = Pt(11)
    r2 = p.add_run(" — {{ exp.company }}")
    r2.font.size = Pt(11)

    date_p = doc.add_paragraph()
    dr = date_p.add_run("{{ exp.start_date }}{% if exp.end_date %} – {{ exp.end_date }}{% endif %}{% if exp.location %}  |  {{ exp.location }}{% endif %}")
    dr.font.size = Pt(10)
    dr.font.color.rgb = RGBColor(0x77, 0x77, 0x77)

    _add_jinja_block(doc, "{% for bullet in exp.bullets %}")
    bullet_p = doc.add_paragraph(style="List Bullet")
    br = bullet_p.add_run("{{ bullet }}")
    br.font.size = Pt(10)
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endif %}")

    # Education
    _add_jinja_block(doc, "{% if has_education %}")
    _add_heading(doc, "EDUCATION", level=2)
    _add_jinja_block(doc, "{% for edu in education %}")
    p = doc.add_paragraph()
    r1 = p.add_run("{{ edu.degree }}{% if edu.major %} in {{ edu.major }}{% endif %}")
    r1.bold = True
    r2 = p.add_run(" — {{ edu.school }}")
    date_p = doc.add_paragraph()
    dr = date_p.add_run("{{ edu.grad_date }}{% if edu.gpa %}  |  GPA: {{ edu.gpa }}{% endif %}")
    dr.font.size = Pt(10)
    dr.font.color.rgb = RGBColor(0x77, 0x77, 0x77)
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endif %}")

    # Projects
    _add_jinja_block(doc, "{% if has_projects %}")
    _add_heading(doc, "PROJECTS", level=2)
    _add_jinja_block(doc, "{% for proj in projects %}")
    p = doc.add_paragraph()
    r1 = p.add_run("{{ proj.name }}")
    r1.bold = True
    _add_jinja_block(doc, "{% if proj.description %}")
    _add_jinja_block(doc, "{{ proj.description }}")
    _add_jinja_block(doc, "{% endif %}")
    _add_jinja_block(doc, "{% for bullet in proj.bullets %}")
    bp = doc.add_paragraph(style="List Bullet")
    bp.add_run("{{ bullet }}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endif %}")

    # Certifications
    _add_jinja_block(doc, "{% if has_certifications %}")
    _add_heading(doc, "CERTIFICATIONS", level=2)
    _add_jinja_block(doc, "{% for cert in certifications %}")
    _add_jinja_block(doc, "{{ cert.name }}{% if cert.issuer %} — {{ cert.issuer }}{% endif %}{% if cert.date %}  ({{ cert.date }}){% endif %}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endif %}")

    # Skills
    _add_jinja_block(doc, "{% if has_skills %}")
    _add_heading(doc, "SKILLS", level=2)
    _add_jinja_block(doc, "{% if skills_technical_str %}Technical: {{ skills_technical_str }}{% endif %}")
    _add_jinja_block(doc, "{% if skills_tools_str %}Tools: {{ skills_tools_str }}{% endif %}")
    _add_jinja_block(doc, "{% if skills_languages_str %}Languages: {{ skills_languages_str }}{% endif %}")
    _add_jinja_block(doc, "{% endif %}")

    # Extracurriculars
    _add_jinja_block(doc, "{% if has_extracurriculars %}")
    _add_heading(doc, "ACTIVITIES & INVOLVEMENT", level=2)
    _add_jinja_block(doc, "{% for ext in extracurriculars %}")
    p = doc.add_paragraph()
    r1 = p.add_run("{{ ext.organization }}")
    r1.bold = True
    r2 = p.add_run("{% if ext.role %} — {{ ext.role }}{% endif %}")
    _add_jinja_block(doc, "{% for bullet in ext.bullets %}")
    bp = doc.add_paragraph(style="List Bullet")
    bp.add_run("{{ bullet }}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endif %}")

    # Save
    out = TEMPLATE_DIR / "ats_friendly.docx"
    doc.save(str(out))
    print(f"✓ Created {out}")


def create_modern_professional():
    """Modern professional template — cleaner typography, subtle colour accents."""
    doc = Document()

    style = doc.styles["Normal"]
    font = style.font
    font.name = "Arial"
    font.size = Pt(10)
    font.color.rgb = RGBColor(0x2D, 0x2D, 0x2D)

    accent = RGBColor(0x1B, 0x5E, 0x83)

    name_p = doc.add_paragraph()
    name_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    name_run = name_p.add_run("{{ contact.name }}")
    name_run.bold = True
    name_run.font.size = Pt(26)
    name_run.font.color.rgb = accent

    contact_p = doc.add_paragraph()
    cr = contact_p.add_run(
        "{{ contact.email }}{% if contact.phone %}  ·  {{ contact.phone }}{% endif %}"
        "{% if contact.location %}  ·  {{ contact.location }}{% endif %}"
    )
    cr.font.size = Pt(9)
    cr.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

    lp = doc.add_paragraph()
    lr = lp.add_run("{% if contact_links_str %}{{ contact_links_str }}{% endif %}")
    lr.font.size = Pt(9)
    lr.font.color.rgb = accent

    # Summary
    _add_jinja_block(doc, "{% if has_summary %}")
    h = doc.add_heading("Summary", level=2)
    for run in h.runs:
        run.font.color.rgb = accent
    _add_jinja_block(doc, "{{ summary }}")
    _add_jinja_block(doc, "{% endif %}")

    # Experience
    _add_jinja_block(doc, "{% if has_experience %}")
    h = doc.add_heading("Experience", level=2)
    for run in h.runs:
        run.font.color.rgb = accent
    _add_jinja_block(doc, "{% for exp in experience %}")
    p = doc.add_paragraph()
    r1 = p.add_run("{{ exp.title }}")
    r1.bold = True
    r1.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    r2 = p.add_run("  |  {{ exp.company }}")
    r3 = p.add_run("  |  {{ exp.start_date }} – {{ exp.end_date }}")
    r3.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
    _add_jinja_block(doc, "{% for bullet in exp.bullets %}")
    bp = doc.add_paragraph(style="List Bullet")
    bp.add_run("{{ bullet }}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endif %}")

    # Education
    _add_jinja_block(doc, "{% if has_education %}")
    h = doc.add_heading("Education", level=2)
    for run in h.runs:
        run.font.color.rgb = accent
    _add_jinja_block(doc, "{% for edu in education %}")
    p = doc.add_paragraph()
    r1 = p.add_run("{{ edu.degree }}{% if edu.major %} in {{ edu.major }}{% endif %}")
    r1.bold = True
    r2 = p.add_run("  —  {{ edu.school }}  ({{ edu.grad_date }})")
    _add_jinja_block(doc, "{% if edu.gpa %}")
    _add_jinja_block(doc, "GPA: {{ edu.gpa }}")
    _add_jinja_block(doc, "{% endif %}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endif %}")

    # Skills
    _add_jinja_block(doc, "{% if has_skills %}")
    h = doc.add_heading("Skills", level=2)
    for run in h.runs:
        run.font.color.rgb = accent
    _add_jinja_block(doc, "{% if skills_technical_str %}Technical: {{ skills_technical_str }}{% endif %}")
    _add_jinja_block(doc, "{% if skills_tools_str %}Tools & Frameworks: {{ skills_tools_str }}{% endif %}")
    _add_jinja_block(doc, "{% if skills_languages_str %}Languages: {{ skills_languages_str }}{% endif %}")
    _add_jinja_block(doc, "{% endif %}")

    # Projects
    _add_jinja_block(doc, "{% if has_projects %}")
    h = doc.add_heading("Projects", level=2)
    for run in h.runs:
        run.font.color.rgb = accent
    _add_jinja_block(doc, "{% for proj in projects %}")
    p = doc.add_paragraph()
    r1 = p.add_run("{{ proj.name }}")
    r1.bold = True
    _add_jinja_block(doc, "{% if proj.description %}")
    _add_jinja_block(doc, "{{ proj.description }}")
    _add_jinja_block(doc, "{% endif %}")
    _add_jinja_block(doc, "{% for bullet in proj.bullets %}")
    bp = doc.add_paragraph(style="List Bullet")
    bp.add_run("{{ bullet }}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endif %}")

    # Certifications
    _add_jinja_block(doc, "{% if has_certifications %}")
    h = doc.add_heading("Certifications", level=2)
    for run in h.runs:
        run.font.color.rgb = accent
    _add_jinja_block(doc, "{% for cert in certifications %}")
    _add_jinja_block(doc, "{{ cert.name }}{% if cert.issuer %} — {{ cert.issuer }}{% endif %}")
    _add_jinja_block(doc, "{% endfor %}")
    _add_jinja_block(doc, "{% endif %}")

    out = TEMPLATE_DIR / "modern_professional.docx"
    doc.save(str(out))
    print(f"✓ Created {out}")


if __name__ == "__main__":
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
    create_ats_friendly()
    create_modern_professional()
    print("\nDone — templates generated in", TEMPLATE_DIR)
