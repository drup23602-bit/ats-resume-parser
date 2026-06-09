"""
entities/experience_parser.py
──────────────────────────────
Parses the experience section into structured job entry dicts.

Each entry: { company, title, dates, description }

Approach — block-based state machine:
  1. Split section into blank-line-separated blocks (one block = one job)
  2. For each block, scan lines to identify date range, title, company,
     description bullets
  3. Return list of dicts

Public API:
  parse_experience(text: str) -> list[dict]
"""

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

_DATE_CHUNK = (
    r"(?:"
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|"
    r"jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|"
    r"nov(?:ember)?|dec(?:ember)?)"
    r"\.?\s+\d{4}"
    r"|\d{1,2}/\d{4}"
    r"|\d{4}"
    r"|present|current|till date|ongoing"
    r")"
)

_RE_DATE_RANGE = re.compile(
    rf"({_DATE_CHUNK})\s*[-–—to]+\s*({_DATE_CHUNK})",
    re.IGNORECASE,
)

_RE_TITLE_KW = re.compile(
    r"\b(engineer|developer|analyst|manager|intern|associate|architect|"
    r"scientist|designer|lead|head|director|consultant|specialist|"
    r"coordinator|administrator|officer|executive|founder|principal|"
    r"trainee|researcher)\b",
    re.IGNORECASE,
)

_RE_SEP = re.compile(r"\s+(?:at|@|,|–|-)\s+", re.IGNORECASE)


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
    entry = {"company": None, "title": None, "dates": None, "description": []}

    for line in lines:
        # Date range
        dm = _RE_DATE_RANGE.search(line)
        if dm and not entry["dates"]:
            entry["dates"] = dm.group(0).strip()
            rest = _RE_DATE_RANGE.sub("", line).strip().strip("|-–—,").strip()
            if rest:
                parts = re.split(r"\s*[|,]\s*", rest)
                for p in parts:
                    p = p.strip()
                    if _RE_TITLE_KW.search(p) and not entry["title"]:
                        entry["title"] = p
                    elif not entry["company"]:
                        entry["company"] = p
            continue

        # Bullet description
        if line.startswith("- ") or line.startswith("* "):
            entry["description"].append(line[2:].strip())
            continue

        # "Title at Company" pattern
        sep = _RE_SEP.search(line)
        if sep and not entry["title"]:
            before, after = line[:sep.start()].strip(), line[sep.end():].strip()
            if _RE_TITLE_KW.search(before):
                entry["title"], entry["company"] = before, after
            else:
                entry["company"], entry["title"] = before, after
            continue

        if _RE_TITLE_KW.search(line) and not entry["title"]:
            entry["title"] = line
        elif not entry["company"]:
            entry["company"] = line
        else:
            entry["description"].append(line)

    if not entry["title"] and not entry["company"]:
        return None

    entry["description"] = " ".join(entry["description"]).strip() or None
    return entry


def parse_experience(text: str) -> list[dict]:
    """
    Parse experience section into a list of job entry dicts.

    Parameters
    ----------
    text : str  Raw experience section text.

    Returns
    -------
    list[dict]  [{company, title, dates, description}, ...]
    """
    if not text or not text.strip():
        return []
    entries = [e for b in _blocks(text) if (e := _parse_block(b)) is not None]
    logger.info("Experience: %d entries", len(entries))
    return entries
