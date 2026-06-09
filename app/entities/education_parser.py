"""
entities/education_parser.py
─────────────────────────────
Parses the education section into structured entry dicts.

Each entry: { institution, degree, field_of_study, graduation_year, gpa }

Public API:
  parse_education(text: str) -> list[dict]
"""

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

_RE_YEAR      = re.compile(r"\b(19[5-9]\d|20[0-3]\d)\b")
_RE_GPA       = re.compile(r"(?:c?gpa|grade|percentage|score|cgpa)[:\s]*(\d+\.?\d*)", re.IGNORECASE)
_RE_PERCENT   = re.compile(r"(\d+\.?\d*)\s*%")
_RE_DEGREE    = re.compile(
    r"\b(b\.?tech|b\.?e\.?|b\.?sc|b\.?a\.?|b\.?com|m\.?tech|m\.?e\.?|"
    r"m\.?sc|m\.?a\.?|mba|ph\.?d|m\.?phil|associate|bachelor|master|"
    r"doctorate|diploma|b\.?s\.?|m\.?s\.?)\b",
    re.IGNORECASE,
)
_RE_INSTITUTION = re.compile(
    r"\b(university|college|institute|school|iit|nit|bits|iiit|"
    r"academy|polytechnic|faculty)\b",
    re.IGNORECASE,
)


def _blocks(text: str) -> list[list[str]]:
    blocks, current = [], []
    for line in text.splitlines():
        if line.strip() == "":
            if current:
                blocks.append(current)
                current = []
        else:
            current.append(line.strip())
    if current:
        blocks.append(current)
    return blocks


def _parse_block(lines: list[str]) -> Optional[dict]:
    entry = {
        "institution":    None,
        "degree":         None,
        "field_of_study": None,
        "graduation_year": None,
        "gpa":            None,
    }

    for line in lines:
        # GPA / percentage
        gm = _RE_GPA.search(line)
        if gm and not entry["gpa"]:
            entry["gpa"] = gm.group(1)
        elif not entry["gpa"]:
            pm = _RE_PERCENT.search(line)
            if pm:
                entry["gpa"] = pm.group(1) + "%"

        # Year
        ym = _RE_YEAR.search(line)
        if ym and not entry["graduation_year"]:
            entry["graduation_year"] = ym.group(1)

        # Degree
        dm = _RE_DEGREE.search(line)
        if dm and not entry["degree"]:
            entry["degree"] = dm.group(0).upper()
            after = line[dm.end():].strip().strip("in -–,").strip()
            after = _RE_YEAR.sub("", after).strip().strip(",- ")
            if after and not re.search(r"\d", after) and len(after) < 80:
                entry["field_of_study"] = after

        # Institution
        if _RE_INSTITUTION.search(line) and not entry["institution"]:
            entry["institution"] = line.strip()

    # Fallback: first line is usually the institution name
    if not entry["institution"] and lines:
        first = lines[0]
        # Skip lines that are just percentages or years
        if not _RE_PERCENT.match(first) and not _RE_YEAR.fullmatch(first.strip()):
            entry["institution"] = first

    if not entry["institution"] and not entry["degree"]:
        return None

    return entry


def parse_education(text: str) -> list[dict]:
    """
    Parse education section into a list of education entry dicts.

    Parameters
    ----------
    text : str  Raw education section text.

    Returns
    -------
    list[dict]  [{institution, degree, field_of_study,
                  graduation_year, gpa}, ...]
    """
    if not text or not text.strip():
        return []

    # Filter out pure percentage / noise lines before blocking
    filtered_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        # Skip lines that are ONLY a percentage label like "Percentage: 86.60%"
        if re.match(r"^percentage\s*:\s*[\d.]+\s*%?$", stripped, re.IGNORECASE):
            # Attach the percentage to the previous block instead
            if filtered_lines:
                filtered_lines[-1] = filtered_lines[-1] + " | GPA: " + \
                    re.search(r"[\d.]+", stripped).group(0) + "%"
            continue
        filtered_lines.append(line)

    filtered_text = "\n".join(filtered_lines)
    entries = [e for b in _blocks(filtered_text) if (e := _parse_block(b)) is not None]
    logger.info("Education: %d entries", len(entries))
    return entries
