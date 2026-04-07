"""Field extractor — regex-based helpers for extracting specific resume fields.

These functions work on raw text strings to pull out emails, phones, dates,
GPAs, URLs, etc.
"""

from __future__ import annotations

import re

from app.utils.text import (
    DATE_PATTERN,
    DATE_RANGE_SEP,
    EMAIL_RE,
    GITHUB_RE,
    GPA_RE,
    LINKEDIN_RE,
    PHONE_RE,
    URL_RE,
)


def extract_email(text: str) -> str:
    """Return the first email address found, or empty string."""
    m = EMAIL_RE.search(text)
    return m.group(0) if m else ""


def extract_phone(text: str) -> str:
    """Return the first phone number found, or empty string."""
    m = PHONE_RE.search(text)
    return m.group(0) if m else ""


def extract_urls(text: str) -> list[str]:
    """Return all URLs found in *text*."""
    return URL_RE.findall(text)


def extract_linkedin(text: str) -> str:
    m = LINKEDIN_RE.search(text)
    return m.group(0) if m else ""


def extract_github(text: str) -> str:
    m = GITHUB_RE.search(text)
    return m.group(0) if m else ""


def extract_gpa(text: str) -> str:
    m = GPA_RE.search(text)
    return m.group(1) if m else ""


def extract_date_range(text: str) -> tuple[str, str]:
    """Attempt to split a date-range string into (start, end).

    Returns ``("", "")`` if nothing is found.
    """
    dates = DATE_PATTERN.findall(text)
    if len(dates) >= 2:
        return dates[0].strip(), dates[1].strip()
    if len(dates) == 1:
        # Check if 'Present' / 'Current' is standalone
        if re.search(r"\b(?:present|current)\b", text, re.IGNORECASE):
            return dates[0].strip(), "Present"
        return dates[0].strip(), ""
    # Try simple YYYY–YYYY
    m = re.search(r"(\d{4})\s*[-–—]\s*(\d{4}|[Pp]resent|[Cc]urrent)", text)
    if m:
        return m.group(1), m.group(2)
    return "", ""


def strip_dates(text: str) -> str:
    """Remove date tokens from *text*."""
    result = DATE_PATTERN.sub("", text)
    result = DATE_RANGE_SEP.sub(" ", result)
    return re.sub(r"\s{2,}", " ", result).strip()


def split_header_line(text: str) -> tuple[str, str, str]:
    """Best-effort split of a job/edu header into ``(part_a, part_b, location)``.

    Common separators: ``—``, ``–``, ``|``, ``@``, ``,``.
    Returns up to three parts; empty strings for missing parts.
    """
    # Remove dates first
    clean = strip_dates(text)

    # Try common delimiters
    for sep in ("—", "–", " | ", " @ ", " - "):
        if sep in clean:
            parts = [p.strip() for p in clean.split(sep) if p.strip()]
            if len(parts) >= 3:
                return parts[0], parts[1], parts[2]
            if len(parts) == 2:
                return parts[0], parts[1], ""
            if len(parts) == 1:
                return parts[0], "", ""

    # Comma split as last resort
    parts = [p.strip() for p in clean.split(",") if p.strip()]
    if len(parts) >= 3:
        return parts[0], parts[1], ", ".join(parts[2:])
    if len(parts) == 2:
        return parts[0], parts[1], ""
    return clean, "", ""
