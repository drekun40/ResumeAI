"""Contact-section rules."""

from __future__ import annotations

from app.models.resume import ResumeSchema
from app.models.rules import RuleResult, Severity
from app.rules.base import ResumeRule, register_rule


@register_rule
class MissingEmail(ResumeRule):
    rule_id = "CONTACT_MISSING_EMAIL"
    title = "Missing email address"
    severity = Severity.critical
    profiles = ["all"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        if not resume.contact.email:
            return [self._make(
                section="contact.email",
                message="No email address found. Recruiters need a way to reach you.",
                recommendation="Add a professional email address to the header.",
            )]
        return []


@register_rule
class MissingPhone(ResumeRule):
    rule_id = "CONTACT_MISSING_PHONE"
    title = "Missing phone number"
    severity = Severity.warning
    profiles = ["all"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        if not resume.contact.phone:
            return [self._make(
                section="contact.phone",
                message="No phone number detected.",
                recommendation="Add a phone number so recruiters can contact you directly.",
            )]
        return []


@register_rule
class MissingName(ResumeRule):
    rule_id = "CONTACT_MISSING_NAME"
    title = "Missing name"
    severity = Severity.critical
    profiles = ["all"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        if not resume.contact.name:
            return [self._make(
                section="contact.name",
                message="No name detected in the resume header.",
                recommendation="Ensure your full name appears prominently at the top.",
            )]
        return []


@register_rule
class TooManyLinks(ResumeRule):
    rule_id = "CONTACT_TOO_MANY_LINKS"
    title = "Too many links"
    severity = Severity.suggestion
    profiles = ["all"]

    def evaluate(self, resume: ResumeSchema) -> list[RuleResult]:
        if len(resume.contact.links) > 4:
            return [self._make(
                section="contact.links",
                message=f"Found {len(resume.contact.links)} links — consider trimming to the 3-4 most relevant.",
                evidence=", ".join(resume.contact.links),
                recommendation="Keep LinkedIn, GitHub/portfolio, and at most one or two others.",
            )]
        return []
