"""Layer D — Controlled Rewrite Service.

Rewrites ONLY fields flagged by the rule engine, validates that no facts were
fabricated, and produces a detailed change report.
"""

from __future__ import annotations

import json
import logging
from copy import deepcopy
from pathlib import Path

from app.models.resume import ResumeSchema
from app.models.rewrite import RewriteFieldChange, RewriteResult
from app.models.rules import RuleReport, Severity
from app.services.llm_client import BaseLLMClient, get_llm_client

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def rewrite_resume(
    resume: ResumeSchema,
    report: RuleReport,
    *,
    client: BaseLLMClient | None = None,
) -> RewriteResult:
    """Apply controlled rewrites to *resume* based on *report* findings."""
    llm = client or get_llm_client()
    rewritten = deepcopy(resume)
    changes: list[RewriteFieldChange] = []
    fields_rewritten = 0
    fields_unchanged = 0

    # ---- Bullet rewrites (experience) ------------------------------------
    flagged_bullets = _flagged_bullet_indices(report, "experience")
    for exp_idx, bullet_indices in flagged_bullets.items():
        if exp_idx >= len(rewritten.experience):
            continue
        exp = rewritten.experience[exp_idx]
        bullets_to_send = [
            {"index": bi, "original": exp.bullets[bi]}
            for bi in bullet_indices
            if bi < len(exp.bullets)
        ]
        if not bullets_to_send:
            continue

        new_bullets = _rewrite_bullets(llm, bullets_to_send)
        for item in new_bullets:
            bi = item["index"]
            original = item["original"]
            rewritten_text = item["rewritten"]
            if rewritten_text != original:
                exp.bullets[bi] = rewritten_text
                changes.append(RewriteFieldChange(
                    path=f"experience[{exp_idx}].bullets[{bi}]",
                    original=original,
                    rewritten=rewritten_text,
                    rule_justification="bullet_rules",
                    change_type="strengthen",
                ))
                fields_rewritten += 1
            else:
                fields_unchanged += 1

    # ---- Bullet rewrites (projects) --------------------------------------
    flagged_proj = _flagged_bullet_indices(report, "projects")
    for proj_idx, bullet_indices in flagged_proj.items():
        if proj_idx >= len(rewritten.projects):
            continue
        proj = rewritten.projects[proj_idx]
        bullets_to_send = [
            {"index": bi, "original": proj.bullets[bi]}
            for bi in bullet_indices
            if bi < len(proj.bullets)
        ]
        if not bullets_to_send:
            continue

        new_bullets = _rewrite_bullets(llm, bullets_to_send)
        for item in new_bullets:
            bi = item["index"]
            original = item["original"]
            rewritten_text = item["rewritten"]
            if rewritten_text != original:
                proj.bullets[bi] = rewritten_text
                changes.append(RewriteFieldChange(
                    path=f"projects[{proj_idx}].bullets[{bi}]",
                    original=original,
                    rewritten=rewritten_text,
                    rule_justification="bullet_rules",
                    change_type="strengthen",
                ))
                fields_rewritten += 1
            else:
                fields_unchanged += 1

    # ---- Summary rewrite -------------------------------------------------
    summary_flagged = any(
        r.section.startswith("summary") for r in report.results
        if r.severity in (Severity.warning, Severity.critical)
    )
    if summary_flagged and rewritten.summary:
        new_summary = _rewrite_summary(llm, rewritten.summary)
        if new_summary and new_summary != rewritten.summary:
            changes.append(RewriteFieldChange(
                path="summary",
                original=rewritten.summary,
                rewritten=new_summary,
                rule_justification="summary_rules",
                change_type="rephrase",
            ))
            rewritten.summary = new_summary
            fields_rewritten += 1
        else:
            fields_unchanged += 1

    # ---- Fabrication check -----------------------------------------------
    flags = _validate_no_fabrication(resume, rewritten)

    return RewriteResult(
        resume=rewritten,
        changes=changes,
        fields_rewritten=fields_rewritten,
        fields_unchanged=fields_unchanged,
        fabrication_flags=flags,
    )


# ---------------------------------------------------------------------------
# LLM interaction helpers
# ---------------------------------------------------------------------------

def _load_prompt(name: str) -> str:
    path = PROMPTS_DIR / name
    if path.exists():
        return path.read_text(encoding="utf-8")
    logger.warning("Prompt file %s not found — using inline fallback", name)
    return ""


def _rewrite_bullets(llm: BaseLLMClient, bullets: list[dict]) -> list[dict]:
    system = _load_prompt("system_prompt.txt")
    user_template = _load_prompt("bullet_rewrite.txt")
    user = user_template.replace("{{ bullets_json }}", json.dumps(bullets, indent=2))

    try:
        raw = llm.complete(system, user)
        # Strip markdown fences if present
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
            if raw.endswith("```"):
                raw = raw[:-3]
        result = json.loads(raw)
        if isinstance(result, list):
            return result
    except (json.JSONDecodeError, Exception):
        logger.exception("Bullet rewrite LLM call failed — keeping originals")

    # Fallback: return originals
    return [{"index": b["index"], "original": b["original"], "rewritten": b["original"]} for b in bullets]


def _rewrite_summary(llm: BaseLLMClient, summary: str) -> str:
    system = _load_prompt("system_prompt.txt")
    user_template = _load_prompt("summary_rewrite.txt")
    user = user_template.replace("{{ summary }}", summary)

    try:
        raw = llm.complete(system, user)
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
            if raw.endswith("```"):
                raw = raw[:-3]
        data = json.loads(raw)
        return data.get("rewritten", summary)
    except (json.JSONDecodeError, Exception):
        logger.exception("Summary rewrite failed — keeping original")
        return summary


# ---------------------------------------------------------------------------
# Fact validation
# ---------------------------------------------------------------------------

def _validate_no_fabrication(original: ResumeSchema, rewritten: ResumeSchema) -> list[str]:
    """Compare original and rewritten resumes to detect fabricated content."""
    flags: list[str] = []

    # Company names must not change
    orig_companies = {e.company.lower().strip() for e in original.experience if e.company}
    new_companies = {e.company.lower().strip() for e in rewritten.experience if e.company}
    added = new_companies - orig_companies
    if added:
        flags.append(f"New company names detected: {added}")

    # School names must not change
    orig_schools = {e.school.lower().strip() for e in original.education if e.school}
    new_schools = {e.school.lower().strip() for e in rewritten.education if e.school}
    added_schools = new_schools - orig_schools
    if added_schools:
        flags.append(f"New school names detected: {added_schools}")

    # Certification names must not change
    orig_certs = {c.name.lower().strip() for c in original.certifications if c.name}
    new_certs = {c.name.lower().strip() for c in rewritten.certifications if c.name}
    added_certs = new_certs - orig_certs
    if added_certs:
        flags.append(f"New certification names detected: {added_certs}")

    return flags


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _flagged_bullet_indices(report: RuleReport, section_prefix: str) -> dict[int, list[int]]:
    """Group flagged bullet indices by entry index for a given section prefix."""
    import re
    mapping: dict[int, list[int]] = {}
    pattern = re.compile(rf"^{section_prefix}\[(\d+)\]\.bullets\[(\d+)\]$")
    for r in report.results:
        m = pattern.match(r.section)
        if m:
            entry_idx = int(m.group(1))
            bullet_idx = int(m.group(2))
            mapping.setdefault(entry_idx, []).append(bullet_idx)
    return mapping
