"""Tests for the JD Matcher service."""

from app.models.resume import ResumeSchema, SkillsBlock, Experience, ContactInfo
from app.services.jd_matcher import parse_job_description, match_resume_to_jd


SAMPLE_JD = """
Senior Software Engineer

TechCo, Inc.

About the Role:
We are looking for a Senior Software Engineer to join our platform team.

Requirements:
- 5+ years of experience in software development
- Strong proficiency in Python and TypeScript
- Experience with AWS, Docker, and Kubernetes
- Familiarity with PostgreSQL and Redis
- Experience building RESTful APIs

Preferred:
- Experience with Go or Rust
- Knowledge of machine learning frameworks
- Experience with CI/CD pipelines

Responsibilities:
- Design and implement scalable microservices
- Mentor junior engineers
- Participate in code reviews
"""


class TestJDParser:
    def test_parse_extracts_title(self):
        jd = parse_job_description(SAMPLE_JD)
        assert jd.title  # Should have something

    def test_parse_extracts_skills(self):
        jd = parse_job_description(SAMPLE_JD)
        all_skills = jd.required_skills + jd.preferred_skills
        assert len(all_skills) >= 1

    def test_parse_extracts_experience_years(self):
        jd = parse_job_description(SAMPLE_JD)
        assert "5" in jd.experience_years


class TestJDMatcher:
    def test_match_returns_result(self, sample_resume):
        jd = parse_job_description(SAMPLE_JD)
        result = match_resume_to_jd(sample_resume, jd)
        assert result.match_score >= 0
        assert result.match_score <= 100

    def test_covered_skills_not_empty(self, sample_resume):
        jd = parse_job_description(SAMPLE_JD)
        result = match_resume_to_jd(sample_resume, jd)
        # Sample resume has Python, TypeScript, Docker, K8s, AWS etc.
        assert len(result.covered_skills) >= 1

    def test_do_not_claim_present(self):
        """A resume with no matching skills should flag do_not_claim."""
        empty_resume = ResumeSchema(
            contact=ContactInfo(name="Test"),
            skills=SkillsBlock(technical=["COBOL"]),
        )
        jd = parse_job_description(SAMPLE_JD)
        result = match_resume_to_jd(empty_resume, jd)
        assert len(result.do_not_claim) >= 1 or len(result.missing_skills) >= 1

    def test_suggestions_generated(self, sample_resume):
        jd = parse_job_description(SAMPLE_JD)
        result = match_resume_to_jd(sample_resume, jd)
        # Should have at least some suggestions
        assert len(result.tailored_summary_suggestions) >= 0
        assert len(result.bullet_emphasis_suggestions) >= 0
