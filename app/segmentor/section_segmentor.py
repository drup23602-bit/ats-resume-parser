"""
segmentor/section_segmentor.py
───────────────────────────────
Splits cleaned resume text into labelled sections using
keyword-based heuristics — exactly as specified in the project brief.

Approach:
  Walk line by line. When a line looks like a section header
  (short, keyword match, structural signals like ALL CAPS or ends
  with ':'), close the previous section and open a new one.

Public API:
  segment_sections(clean_text: str) -> dict[str, str]
"""

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

SECTION_KEYWORDS: dict[str, list[str]] = {
    "contact": [
        "contact", "personal details", "personal information",
        "contact information", "contact details",
    ],
    "summary": [
        "summary", "professional summary", "career summary",
        "objective", "career objective", "profile", "about me",
        "professional profile", "overview",
    ],
    "experience": [
        "experience", "work experience", "professional experience",
        "employment", "employment history", "work history",
        "career history", "internship", "internships",
        "positions held",
    ],
    "education": [
        "education", "academic background", "academic history",
        "qualifications", "academic qualifications", "degrees",
        "educational background", "schooling", "academics",
    ],
    "skills": [
        "skills", "technical skills", "core competencies",
        "competencies", "technologies", "tech stack",
        "tools", "tools & technologies", "expertise",
        "key skills", "programming languages", "frameworks",
        "languages",
    ],
    "projects": [
        "projects", "personal projects", "academic projects",
        "key projects", "notable projects", "side projects",
        "portfolio", "open source", "open-source",
    ],
    "certifications": [
        "certifications", "certificates", "certification",
        "accreditations", "courses", "training", "licenses",
        "achievements", "accomplishments",
    ],
    "awards": [
        "awards", "honours", "honors", "recognition",
    ],
}

# Flat lookup sorted longest-first so "work experience" beats "experience"
_KEYWORD_LOOKUP: list[tuple[str, str]] = sorted(
    [(kw, section) for section, kws in SECTION_KEYWORDS.items() for kw in kws],
    key=lambda x: len(x[0]),
    reverse=True,
)


def _normalise(line: str) -> str:
    return re.sub(r"^[\s\-=*|#_]+|[\s\-=*|#_:]+$", "", line).strip()


def _detect_section(line: str) -> Optional[str]:
    stripped = line.strip()
    if not stripped:
        return None

    normalised = _normalise(stripped).lower()
    if not normalised:
        return None

    # Structural heuristic — must look like a heading
    is_short = len(normalised) <= 60
    is_caps = stripped.isupper() and len(stripped) > 2
    ends_colon = stripped.rstrip().endswith(":")
    no_period = "." not in normalised

    if not (is_short and (is_caps or ends_colon or no_period)):
        return None

    for keyword, section_name in _KEYWORD_LOOKUP:
        if normalised == keyword or normalised.startswith(keyword + " ") \
                or normalised.endswith(" " + keyword):
            return section_name
    return None


def segment_sections(clean_text: str) -> dict[str, str]:
    """
    Split resume text into labelled sections.

    Parameters
    ----------
    clean_text : str  Output of cleaner.clean_text().

    Returns
    -------
    dict[str, str]
        Keys: canonical section names + 'header' for pre-first-section text.
        Values: section text content.
    """
    if not clean_text.strip():
        return {}

    sections: dict[str, list[str]] = {"header": []}
    current = "header"

    for line in clean_text.splitlines():
        detected = _detect_section(line)
        if detected:
            current = detected
            if current not in sections:
                sections[current] = []
        else:
            if current not in sections:
                sections[current] = []
            sections[current].append(line)

    result = {}
    for name, lines in sections.items():
        content = "\n".join(lines).strip()
        if content:
            result[name] = content

    logger.info("Sections found: %s", list(result.keys()))
    return result
