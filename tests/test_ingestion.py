"""Tests for Layer A — Document Ingestion."""

from app.services.ingestion import ingest_bytes


class TestIngestion:
    def test_ingest_returns_raw_document(self, sample_docx_bytes):
        filename, data = sample_docx_bytes
        raw = ingest_bytes(filename, data)
        assert raw.filename == filename
        assert raw.total_paragraphs > 0
        assert len(raw.elements) > 0

    def test_elements_include_headings(self, sample_docx_bytes):
        filename, data = sample_docx_bytes
        raw = ingest_bytes(filename, data)
        headings = [e for e in raw.elements if e.type == "heading"]
        assert len(headings) >= 2  # Experience, Education, Skills

    def test_elements_include_bullets(self, sample_docx_bytes):
        filename, data = sample_docx_bytes
        raw = ingest_bytes(filename, data)
        bullets = [e for e in raw.elements if e.type == "bullet"]
        assert len(bullets) >= 2

    def test_bold_detection(self, sample_docx_bytes):
        filename, data = sample_docx_bytes
        raw = ingest_bytes(filename, data)
        bold_elements = [e for e in raw.elements if e.is_bold]
        assert len(bold_elements) >= 1  # At least the name

    def test_reject_non_docx(self):
        import pytest
        from zipfile import BadZipFile
        with pytest.raises((ValueError, BadZipFile)):
            ingest_bytes("test.docx", b"this is not a docx file")

    def test_stores_filename(self, sample_docx_bytes):
        filename, data = sample_docx_bytes
        raw = ingest_bytes(filename, data)
        assert raw.filename == "test_resume.docx"
