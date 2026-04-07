"""Rule-profile presets.

Each profile is a set of rule-ID prefixes.  ``"all"`` is a built-in wildcard
that every rule matches automatically.
"""

from __future__ import annotations

PROFILES: dict[str, list[str]] = {
    "clean_rewrite": ["all"],
    "ats_format": [
        "CONTACT_", "DATE_", "PUNCTUATION_",
        "SKILLS_", "BULLET_NO_ACTION_VERB",
    ],
    "shorten_one_page": [
        "RESUME_TOO_LONG", "BULLET_TOO_LONG",
        "EDUCATION_TOO_VERBOSE", "SUMMARY_TOO_LONG",
    ],
    "stronger_bullets": [
        "BULLET_",
    ],
}


def profile_names() -> list[str]:
    """Return available profile names."""
    return list(PROFILES.keys())


def matches_profile(rule_id: str, rule_profiles: list[str], active_profile: str) -> bool:
    """Return True if *rule_id* should run under *active_profile*."""
    # "all" in rule_profiles means the rule belongs to every profile
    if "all" in rule_profiles:
        return True

    prefixes = PROFILES.get(active_profile, [])
    if "all" in prefixes:
        return True

    return any(rule_id.startswith(p) or rule_id == p for p in prefixes)
