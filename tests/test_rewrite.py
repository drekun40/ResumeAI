"""Tests for Layer D — Rewrite Service."""

from app.services.rewrite import rewrite_resume
from app.services.rule_engine import run_rules


class TestRewriteService:
    def test_rewrite_produces_result(self, sample_resume, mock_llm):
        report = run_rules(sample_resume, "clean_rewrite")
        result = rewrite_resume(sample_resume, report, client=mock_llm)
        assert result.resume is not None
        assert isinstance(result.fields_rewritten, int)
        assert isinstance(result.fields_unchanged, int)

    def test_mock_applies_deterministic_transforms(self, sample_resume, mock_llm):
        report = run_rules(sample_resume, "clean_rewrite")
        result = rewrite_resume(sample_resume, report, client=mock_llm)
        # The mock should transform "Responsible for" → "Managed"
        for change in result.changes:
            if "Responsible for" in change.original:
                assert "Managed" in change.rewritten

    def test_no_fabrication_on_clean_rewrite(self, sample_resume, mock_llm):
        report = run_rules(sample_resume, "clean_rewrite")
        result = rewrite_resume(sample_resume, report, client=mock_llm)
        assert len(result.fabrication_flags) == 0

    def test_companies_preserved(self, sample_resume, mock_llm):
        report = run_rules(sample_resume, "clean_rewrite")
        result = rewrite_resume(sample_resume, report, client=mock_llm)
        original_companies = {e.company for e in sample_resume.experience}
        rewritten_companies = {e.company for e in result.resume.experience}
        assert original_companies == rewritten_companies

    def test_dates_preserved(self, sample_resume, mock_llm):
        report = run_rules(sample_resume, "clean_rewrite")
        result = rewrite_resume(sample_resume, report, client=mock_llm)
        for orig, rewr in zip(sample_resume.experience, result.resume.experience):
            assert orig.start_date == rewr.start_date
            assert orig.end_date == rewr.end_date

    def test_change_report_has_paths(self, sample_resume, mock_llm):
        report = run_rules(sample_resume, "clean_rewrite")
        result = rewrite_resume(sample_resume, report, client=mock_llm)
        for change in result.changes:
            assert change.path  # Non-empty path
            assert change.original  # Non-empty original
            assert change.rewritten  # Non-empty rewritten
