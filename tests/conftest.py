"""Shared test fixtures — sample resumes, documents, and mock clients."""

from __future__ import annotations

from pathlib import Path
from io import BytesIO

import pytest
from docx import Document

from app.models.api import DocumentElement, RawDocument
from app.models.resume import (
    ContactInfo,
    Education,
    Experience,
    Extracurricular,
    Project,
    Certification,
    ResumeMeta,
    ResumeSchema,
    SkillsBlock,
)
from app.services.llm_client import MockLLMClient


# ---------------------------------------------------------------------------
# Sample ResumeSchema — a well-formed resume for rule / rewrite tests
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_resume() -> ResumeSchema:
    return ResumeSchema(
        contact=ContactInfo(
            name="Jane Doe",
            email="jane.doe@email.com",
            phone="(555) 123-4567",
            location="San Francisco, CA",
            links=["https://linkedin.com/in/janedoe", "https://github.com/janedoe"],
        ),
        summary="Experienced software engineer with 5 years of experience building scalable web applications and data pipelines.",
        education=[
            Education(
                school="University of California, Berkeley",
                degree="Bachelor of Science",
                major="Computer Science",
                gpa="3.8",
                grad_date="May 2019",
            ),
        ],
        experience=[
            Experience(
                company="TechCorp Inc.",
                title="Senior Software Engineer",
                location="San Francisco, CA",
                start_date="Jan 2022",
                end_date="Present",
                is_current=True,
                bullets=[
                    "Led development of microservices architecture serving 10M+ users",
                    "Responsible for mentoring a team of 4 junior engineers",
                    "Worked on CI/CD pipeline improvements reducing deploy time by 40%",
                    "Built real-time analytics dashboard processing 1M events per day",
                ],
                confidence=1.0,
            ),
            Experience(
                company="StartupXYZ",
                title="Software Engineer",
                location="Palo Alto, CA",
                start_date="Jun 2019",
                end_date="Dec 2021",
                bullets=[
                    "Developed REST APIs using Python and FastAPI",
                    "Helped with database migration from MySQL to PostgreSQL",
                    "Implemented automated testing framework increasing coverage to 85%",
                ],
                confidence=1.0,
            ),
        ],
        projects=[
            Project(
                name="Open Source Contribution — DataPipe",
                description="A data pipeline framework",
                bullets=[
                    "Contributed core streaming module handling 500K records/sec",
                    "Wrote comprehensive documentation and tutorials",
                ],
            ),
        ],
        certifications=[
            Certification(name="AWS Solutions Architect", issuer="Amazon", date="2023"),
        ],
        skills=SkillsBlock(
            technical=["Python", "TypeScript", "Go", "SQL"],
            tools=["Docker", "Kubernetes", "AWS", "PostgreSQL", "Redis"],
            soft=["Leadership", "Communication"],
            languages=["English", "Spanish"],
        ),
        extracurriculars=[
            Extracurricular(
                organization="Code for America",
                role="Volunteer Developer",
                date="2020-2021",
                bullets=["Built civic tech tools for local government"],
            ),
        ],
        meta=ResumeMeta(
            source_filename="test_resume.docx",
            section_order=["contact", "summary", "experience", "education", "projects", "skills"],
        ),
    )


@pytest.fixture
def weak_resume() -> ResumeSchema:
    """A resume with many issues for rule testing."""
    return ResumeSchema(
        contact=ContactInfo(
            name="",
            email="",
            phone="",
            links=["link1", "link2", "link3", "link4", "link5"],
        ),
        summary="I am a hardworking and dedicated individual who is looking for a position where I can utilise my various skills and experience to contribute to the growth and success of the company in many different ways.",
        experience=[
            Experience(
                company="SomeCo",
                title="Developer",
                start_date="2020",
                end_date="present",
                is_current=True,
                bullets=[
                    "Was responsible for writing code for various features",
                    "Helped with testing some things in the application that needed to be tested to make sure they worked correctly",
                    "Did various tasks as assigned by the team lead",
                ],
                confidence=0.6,
            ),
        ],
        education=[
            Education(
                school="State University",
                degree="BS",
                major="CS",
                gpa="3.5",
                grad_date="2020",
                honors=["Dean's List", "Scholarship", "Honor Society", "Thesis Award", "Research Grant"],
            ),
        ],
        skills=SkillsBlock(
            technical=["Python"],
            soft=["communication", "teamwork", "leadership", "problem solving", "time management", "hard working"],
        ),
    )


@pytest.fixture
def mock_llm() -> MockLLMClient:
    return MockLLMClient()


# ---------------------------------------------------------------------------
# Sample .docx file as bytes — for ingestion tests
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_docx_bytes() -> tuple[str, bytes]:
    """Generate a minimal .docx resume as bytes."""
    doc = Document()

    # Header / contact
    p = doc.add_paragraph()
    run = p.add_run("Jane Doe")
    run.bold = True

    doc.add_paragraph("jane.doe@email.com | (555) 123-4567 | San Francisco, CA")
    doc.add_paragraph("https://linkedin.com/in/janedoe | https://github.com/janedoe")

    # Experience
    doc.add_heading("Experience", level=1)
    p = doc.add_paragraph()
    r = p.add_run("Senior Software Engineer — TechCorp Inc.")
    r.bold = True
    doc.add_paragraph("Jan 2022 – Present | San Francisco, CA")
    doc.add_paragraph("• Led development of microservices architecture serving 10M+ users", style="List Bullet")
    doc.add_paragraph("• Built real-time analytics dashboard processing 1M events per day", style="List Bullet")

    # Education
    doc.add_heading("Education", level=1)
    p = doc.add_paragraph()
    r = p.add_run("BS Computer Science — UC Berkeley")
    r.bold = True
    doc.add_paragraph("May 2019 | GPA: 3.8")

    # Skills
    doc.add_heading("Skills", level=1)
    doc.add_paragraph("Technical: Python, TypeScript, Go, SQL")
    doc.add_paragraph("Tools: Docker, Kubernetes, AWS")

    buf = BytesIO()
    doc.save(buf)
    return "test_resume.docx", buf.getvalue()


@pytest.fixture
def raw_document(sample_docx_bytes) -> RawDocument:
    from app.services.ingestion import ingest_bytes
    filename, data = sample_docx_bytes
    return ingest_bytes(filename, data)
