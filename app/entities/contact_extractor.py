"""
entities/contact_extractor.py
──────────────────────────────
Extracts contact details using Regular Expressions — exactly as
specified in the project brief (Week 2 task).

Fields: email, phone, linkedin, github, portfolio

Why regex for contact info?
  Contact fields follow rigid, predictable formats. Regex is faster,
  more accurate, and 100% explainable compared to ML for this task.
  ML is overkill here — the project brief correctly separates this
  from the NER task.

Public API:
  extract_contact(text: str) -> dict
"""

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# ── Compiled patterns ──────────────────────────────────────────────

_RE_EMAIL = re.compile(
    r"[a-zA-Z0-9_.+\-]+@[a-zA-Z0-9\-]+\.[a-zA-Z0-9\-.]+",
    re.IGNORECASE,
)

_RE_PHONE = re.compile(
    r"""
    (?:(?:\+|00)[1-9]\d{0,2}[\s\-.]?)?   # optional country code
    (?:\(?\d{3}\)?[\s\-.]?)               # area code
    \d{3}[\s\-.]                          # first 3 digits
    \d{4}                                 # last 4 digits
    |
    \+?[1-9]\d{9,14}                      # plain international
    """,
    re.VERBOSE,
)

_RE_LINKEDIN = re.compile(
    r"(?:https?://)?(?:www\.)?linkedin\.com/in/[a-zA-Z0-9_\-/]+",
    re.IGNORECASE,
)

_RE_GITHUB = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/[a-zA-Z0-9_\-]+(?:/[a-zA-Z0-9_\-]*)?",
    re.IGNORECASE,
)

_RE_PORTFOLIO = re.compile(
    r"(?:https?://)?(?:www\.)?(?!linkedin|github)[a-zA-Z0-9\-]+\.[a-zA-Z]{2,}(?:/[^\s]*)?",
    re.IGNORECASE,
)

_PORTFOLIO_TRIGGERS = re.compile(
    r"portfolio|website|blog|site|personal|web|www\.",
    re.IGNORECASE,
)


def _first(pattern: re.Pattern, text: str) -> Optional[str]:
    m = pattern.search(text)
    return m.group(0).strip() if m else None


def extract_contact(text: str) -> dict:
    """
    Extract contact fields from resume text using regex.

    Parameters
    ----------
    text : str  Full cleaned resume text.

    Returns
    -------
    dict  Keys: email, phone, linkedin, github, portfolio.
          Values: str or None.

    Example
    -------
    >>> extract_contact("john@gmail.com | +91-9876543210")
    {'email': 'john@gmail.com', 'phone': '919876543210', ...}
    """
    result = {
        "email":     None,
        "phone":     None,
        "linkedin":  None,
        "github":    None,
        "portfolio": None,
    }

    result["email"] = _first(_RE_EMAIL, text)

    phone = _first(_RE_PHONE, text)
    if phone:
        result["phone"] = re.sub(r"[\s\-.()\u00A0]", "", phone)

    result["linkedin"] = _first(_RE_LINKEDIN, text)
    result["github"]   = _first(_RE_GITHUB, text)

    # Portfolio: only grab URL from a line that has a trigger word
    for line in text.splitlines():
        if _PORTFOLIO_TRIGGERS.search(line):
            m = _RE_PORTFOLIO.search(line)
            if m:
                url = m.group(0).strip()
                if "@" not in url and len(url) > 4:
                    result["portfolio"] = url
                    break

    logger.debug("Contact: %s", result)
    return result
