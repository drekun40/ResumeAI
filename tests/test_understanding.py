"""Tests for Layer B — Resume Understanding."""

from app.services.understanding import understand


class TestUnderstanding:
    def test_understand_returns_resume_schema(self, raw_document):
        resume = understand(raw_document)
        assert resume is not None
        assert resume.contact.name  # Should have extracted a name

    def test_extracts_contact_email(self, raw_document):
        resume = understand(raw_document)
        assert "jane.doe@email.com" in resume.contact.email

    def test_extracts_experience(self, raw_document):
        resume = understand(raw_document)
        assert len(resume.experience) >= 1
        assert resume.experience[0].company or resume.experience[0].title

    def test_extracts_education(self, raw_document):
        resume = understand(raw_document)
        assert len(resume.education) >= 1

    def test_extracts_skills(self, raw_document):
        resume = understand(raw_document)
        all_skills = resume.skills.technical + resume.skills.tools
        assert len(all_skills) >= 1

    def test_section_order_tracked(self, raw_document):
        resume = understand(raw_document)
        assert len(resume.meta.section_order) >= 1

    def test_stores_source_filename(self, raw_document):
        resume = understand(raw_document)
        assert resume.meta.source_filename == "test_resume.docx"


class TestSectionClassifier:
    def test_experience_heading(self):
        from app.services.section_classifier import classify_heading, SectionType
        st, conf = classify_heading("Experience")
        assert st == SectionType.EXPERIENCE
        assert conf >= 0.85

    def test_education_heading(self):
        from app.services.section_classifier import classify_heading, SectionType
        st, _ = classify_heading("Education")
        assert st == SectionType.EDUCATION

    def test_skills_heading(self):
        from app.services.section_classifier import classify_heading, SectionType
        st, _ = classify_heading("Technical Skills")
        assert st == SectionType.SKILLS

    def test_unknown_heading(self):
        from app.services.section_classifier import classify_heading, SectionType
        st, conf = classify_heading("Random Heading XYZ")
        assert st == SectionType.UNKNOWN
        assert conf < 0.5


class TestFieldExtractor:
    def test_extract_email(self):
        from app.services.field_extractor import extract_email
        assert extract_email("Contact: john@example.com") == "john@example.com"
        assert extract_email("No email here") == ""

    def test_extract_phone(self):
        from app.services.field_extractor import extract_phone
        assert extract_phone("Call (555) 123-4567") == "(555) 123-4567"

    def test_extract_date_range(self):
        from app.services.field_extractor import extract_date_range
        start, end = extract_date_range("Jan 2022 – Present")
        assert "2022" in start or "Jan" in start
        assert "present" in end.lower() or "Present" in end

    def test_extract_gpa(self):
        from app.services.field_extractor import extract_gpa
        assert extract_gpa("GPA: 3.85/4.0") == "3.85"
        assert extract_gpa("No GPA here") == ""
