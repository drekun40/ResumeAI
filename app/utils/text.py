"""Text-processing utilities shared across services.

Includes action-verb vocabulary, weak-phrase detection, date patterns, and
small helpers that don't belong in any single service.
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# Action verbs — curated list for resume bullet evaluation
# ---------------------------------------------------------------------------

ACTION_VERBS: set[str] = {
    "accelerated", "achieved", "acquired", "adapted", "addressed",
    "administered", "advanced", "analyzed", "applied", "appointed",
    "arranged", "assembled", "assessed", "assigned", "attained",
    "audited", "authored", "automated",
    "balanced", "broadened", "budgeted", "built",
    "calculated", "captured", "cataloged", "centralized", "chaired",
    "championed", "clarified", "coached", "collaborated", "communicated",
    "compiled", "completed", "composed", "computed", "conceptualized",
    "conducted", "consolidated", "constructed", "consulted", "contributed",
    "controlled", "converted", "coordinated", "corrected", "created",
    "cultivated", "customized",
    "debugged", "decreased", "defined", "delegated", "delivered",
    "demonstrated", "deployed", "designed", "developed", "devised",
    "diagnosed", "directed", "discovered", "documented", "drafted", "drove",
    "earned", "edited", "educated", "eliminated", "enabled",
    "encouraged", "engineered", "enhanced", "established", "evaluated",
    "examined", "exceeded", "executed", "expanded", "expedited",
    "facilitated", "finalized", "forecasted", "formalized", "formulated",
    "founded", "fulfilled",
    "gained", "generated", "governed", "grew", "guided",
    "headed", "hired",
    "identified", "illustrated", "implemented", "improved", "increased",
    "influenced", "informed", "initiated", "innovated", "inspected",
    "installed", "instituted", "integrated", "interpreted", "introduced",
    "investigated",
    "launched", "led", "leveraged", "liaised", "licensed",
    "maintained", "managed", "mapped", "maximized", "measured",
    "mediated", "mentored", "merged", "migrated", "minimized",
    "modernized", "monitored", "motivated",
    "navigated", "negotiated", "normalized",
    "obtained", "operated", "optimized", "orchestrated", "ordered",
    "organized", "originated", "outlined", "overhauled", "oversaw",
    "partnered", "performed", "piloted", "pioneered", "planned",
    "prepared", "presented", "prioritized", "processed", "produced",
    "programmed", "promoted", "proposed", "proved", "provided",
    "published", "purchased",
    "qualified", "quantified",
    "recommended", "reconciled", "recruited", "redesigned", "reduced",
    "refined", "regulated", "rehabilitated", "remodeled", "reorganized",
    "represented", "researched", "resolved", "restructured", "retained",
    "retrieved", "revamped", "reviewed", "revised", "revitalized",
    "saved", "scheduled", "secured", "simplified", "solved",
    "spearheaded", "specified", "standardized", "steered", "strategized",
    "streamlined", "strengthened", "structured", "supervised",
    "supported", "surpassed", "surveyed", "sustained", "synchronized",
    "systematized",
    "targeted", "taught", "tested", "traced", "tracked", "trained",
    "transferred", "transformed", "translated", "troubleshot",
    "unified", "updated", "upgraded", "utilized",
    "validated", "verified", "visualized", "volunteered",
    "wrote",
}

# ---------------------------------------------------------------------------
# Weak/filler phrases that should be rewritten
# ---------------------------------------------------------------------------

WEAK_PHRASES: list[str] = [
    "responsible for",
    "helped with",
    "assisted with",
    "assisted in",
    "worked on",
    "tasked with",
    "in charge of",
    "duties included",
    "did various",
    "participated in",
    "was involved in",
    "helped to",
    "served as",
    "played a role",
    "was part of",
    "contributed to the",
]

# ---------------------------------------------------------------------------
# Fluff / filler words
# ---------------------------------------------------------------------------

FLUFF_WORDS: set[str] = {
    "various", "numerous", "several", "multiple", "diverse",
    "effectively", "efficiently", "successfully", "proactively",
    "strategically", "significantly", "substantially",
    "utilize", "utilized", "utilization",
    "synergy", "synergize", "leverage",
    "dynamic", "robust", "innovative",
}

# ---------------------------------------------------------------------------
# Generic / overused skills
# ---------------------------------------------------------------------------

GENERIC_SKILLS: set[str] = {
    "microsoft office", "ms office", "word", "excel", "powerpoint",
    "communication", "teamwork", "leadership", "problem solving",
    "time management", "organization", "detail oriented",
    "hard working", "self motivated", "team player",
    "multitasking", "fast learner", "critical thinking",
    "google docs", "google sheets", "typing",
}

# ---------------------------------------------------------------------------
# Date-related helpers
# ---------------------------------------------------------------------------

MONTH_NAMES = (
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept",
    "oct", "nov", "dec",
)

DATE_PATTERN = re.compile(
    r"""
    (?:                                    # Month Year
        (?:"""
    + "|".join(MONTH_NAMES)
    + r""")
        [\s.,]*\d{4}
    )
    |
    (?:\d{1,2}/\d{4})                      # MM/YYYY
    |
    (?:\d{4}\s*[-–—]\s*(?:\d{4}|present|current))  # YYYY - YYYY or Present
    |
    (?:present|current)                    # standalone
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Patterns to split date ranges
DATE_RANGE_SEP = re.compile(r"\s*[-–—]+\s*|\s+to\s+", re.IGNORECASE)


def has_date_pattern(text: str) -> bool:
    """Return True if *text* contains a recognisable date token."""
    return bool(DATE_PATTERN.search(text))


def extract_dates_from_text(text: str) -> list[str]:
    """Return all date-like substrings found in *text*."""
    return DATE_PATTERN.findall(text)


# ---------------------------------------------------------------------------
# Contact-field regex helpers
# ---------------------------------------------------------------------------

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(
    r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}"
)
URL_RE = re.compile(r"https?://[^\s,;)]+|www\.[^\s,;)]+")
LINKEDIN_RE = re.compile(r"linkedin\.com/in/[\w-]+", re.IGNORECASE)
GITHUB_RE = re.compile(r"github\.com/[\w-]+", re.IGNORECASE)
GPA_RE = re.compile(r"(\d\.\d{1,2})\s*/?\s*4\.0?")


# ---------------------------------------------------------------------------
# Small text helpers
# ---------------------------------------------------------------------------

def starts_with_action_verb(text: str) -> bool:
    """Check whether *text* begins with a recognised action verb."""
    first_word = text.strip().split()[0].lower().rstrip("ed,s") if text.strip() else ""
    # Check the raw first word and a few normalised forms
    first_raw = text.strip().split()[0].lower() if text.strip() else ""
    return first_raw in ACTION_VERBS or first_word in ACTION_VERBS


def contains_metrics(text: str) -> bool:
    """Return True if *text* contains numbers that look like measurable outcomes."""
    return bool(re.search(r"\d+[%$xX]|\$\d|(?:reduced|increased|improved|grew|saved|cut)\s.*\d", text, re.IGNORECASE))


def word_count(text: str) -> int:
    return len(text.split())


def has_weak_phrasing(text: str) -> str | None:
    """Return the first weak phrase found, or None."""
    lower = text.lower()
    for phrase in WEAK_PHRASES:
        if phrase in lower:
            return phrase
    return None


def has_fluff(text: str) -> list[str]:
    """Return any fluff words found in *text*."""
    words = set(text.lower().split())
    return sorted(words & FLUFF_WORDS)


def ends_with_period(text: str) -> bool:
    return text.rstrip().endswith(".")


# ---------------------------------------------------------------------------
# Skill normalisation synonyms
# ---------------------------------------------------------------------------

SKILL_SYNONYMS: dict[str, str] = {
    "js": "javascript",
    "ts": "typescript",
    "k8s": "kubernetes",
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "dl": "deep learning",
    "ci/cd": "ci cd",
    "react.js": "react",
    "reactjs": "react",
    "node.js": "node",
    "nodejs": "node",
    "vue.js": "vue",
    "angular.js": "angular",
    "next.js": "nextjs",
    "express.js": "express",
    "postgres": "postgresql",
    "mongo": "mongodb",
    "aws": "amazon web services",
    "gcp": "google cloud platform",
}


def normalize_skill(skill: str) -> str:
    """Lower-case and apply synonym mapping."""
    key = skill.strip().lower()
    return SKILL_SYNONYMS.get(key, key)
