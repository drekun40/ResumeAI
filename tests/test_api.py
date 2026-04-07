"""Integration tests for the FastAPI API endpoints."""

import pytest
from fastapi.testclient import TestClient
from io import BytesIO

from docx import Document

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def docx_upload_file() -> tuple[str, bytes]:
    """Create a minimal .docx file for upload testing."""
    doc = Document()
    p = doc.add_paragraph()
    r = p.add_run("John Smith")
    r.bold = True
    doc.add_paragraph("john@email.com | (555) 999-0000")
    doc.add_heading("Experience", level=1)
    p2 = doc.add_paragraph()
    r2 = p2.add_run("Software Engineer — Acme Corp")
    r2.bold = True
    doc.add_paragraph("Jan 2020 – Present")
    doc.add_paragraph("• Built web applications using React and Node.js", style="List Bullet")
    doc.add_heading("Education", level=1)
    p3 = doc.add_paragraph()
    r3 = p3.add_run("BS Computer Science — MIT")
    r3.bold = True
    doc.add_paragraph("May 2019")
    buf = BytesIO()
    doc.save(buf)
    return "test.docx", buf.getvalue()


class TestHealthEndpoint:
    def test_health(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestParseEndpoint:
    def test_parse_resume(self, client, docx_upload_file):
        name, data = docx_upload_file
        resp = client.post(
            "/api/parse-resume",
            files={"file": (name, data, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "contact" in body
        assert "experience" in body

    def test_reject_non_docx(self, client):
        resp = client.post(
            "/api/parse-resume",
            files={"file": ("test.pdf", b"fake", "application/pdf")},
        )
        assert resp.status_code == 400


class TestFullPipeline:
    def test_full_pipeline(self, client, docx_upload_file):
        name, data = docx_upload_file
        resp = client.post(
            "/api/full-pipeline",
            files={"file": (name, data, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            data={
                "rule_profile": "clean_rewrite",
                "template_name": "ats_friendly",
                "enable_rewrite": "true",
                "job_description": "",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "parsed_resume" in body
        assert "rule_report" in body


class TestTemplatesEndpoint:
    def test_list_templates(self, client):
        resp = client.get("/api/templates")
        assert resp.status_code == 200
        assert "templates" in resp.json()
