"""Tests for Layer E — Renderer."""

from pathlib import Path

import pytest

from app.core.config import Settings
from app.services.renderer import render, _build_context


class TestRenderer:
    def test_build_context_has_required_keys(self, sample_resume):
        ctx = _build_context(sample_resume)
        assert "contact" in ctx
        assert "experience" in ctx
        assert "education" in ctx
        assert "has_summary" in ctx
        assert "skills_technical_str" in ctx

    def test_build_context_flags(self, sample_resume):
        ctx = _build_context(sample_resume)
        assert ctx["has_summary"] is True
        assert ctx["has_experience"] is True

    def test_render_creates_file(self, sample_resume, tmp_path, monkeypatch):
        """Render only works if templates have been seeded."""
        template_dir = tmp_path / "templates"
        template_dir.mkdir()

        # Create a minimal template
        from docx import Document
        doc = Document()
        doc.add_paragraph("{{ contact.name }}")
        doc.add_paragraph("{% for exp in experience %}{{ exp.title }}{% endfor %}")
        template_file = template_dir / "ats_friendly.docx"
        doc.save(str(template_file))

        output_dir = tmp_path / "outputs"
        output_dir.mkdir()

        # Create a patched settings instance
        new_settings = Settings(template_dir=str(template_dir), output_dir=str(output_dir))
        monkeypatch.setattr("app.services.renderer.settings", new_settings)

        output = render(sample_resume, "ats_friendly")
        assert Path(output).exists()
        assert output.endswith(".docx")

    def test_render_missing_template_raises(self, sample_resume, tmp_path, monkeypatch):
        new_settings = Settings(template_dir=str(tmp_path), output_dir=str(tmp_path))
        monkeypatch.setattr("app.services.renderer.settings", new_settings)

        with pytest.raises(FileNotFoundError, match="Template"):
            render(sample_resume, "nonexistent_template")
