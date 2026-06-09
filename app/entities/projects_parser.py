"""
entities/projects_parser.py
────────────────────────────
Parses the projects section into structured entry dicts.

Each entry: { name, description, technologies, url }

Public API:
  parse_projects(text: str) -> list[dict]
"""

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

_RE_URL      = re.compile(r"https?://[^\s]+", re.IGNORECASE)
_RE_TECH_LINE = re.compile(
    r"\b(tech(?:nologies)?|stack|built with|tools|using)[:\s]",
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
    if not lines:
        return None

    entry = {"name": None, "description": None, "technologies": [], "url": None}
    desc_lines = []

    for i, line in enumerate(lines):
        url_m = _RE_URL.search(line)
        if url_m and not entry["url"]:
            entry["url"] = url_m.group(0)

        if _RE_TECH_LINE.search(line):
            tech_part = _RE_TECH_LINE.sub("", line).strip().strip(":")
            entry["technologies"] = [
                t.strip() for t in re.split(r"[,|/]", tech_part) if t.strip()
            ]
            continue

        if i == 0:
            name = _RE_URL.sub("", line).strip().strip("|-–—").strip()
            entry["name"] = name or line
            continue

        if line.startswith("- "):
            desc_lines.append(line[2:].strip())
        else:
            desc_lines.append(line)

    entry["description"] = " ".join(desc_lines).strip() or None
    return entry if entry["name"] else None


def parse_projects(text: str) -> list[dict]:
    """
    Parse projects section into a list of project dicts.

    Parameters
    ----------
    text : str  Raw projects section text.

    Returns
    -------
    list[dict]  [{name, description, technologies, url}, ...]
    """
    if not text or not text.strip():
        return []
    entries = [e for b in _blocks(text) if (e := _parse_block(b)) is not None]
    logger.info("Projects: %d entries", len(entries))
    return entries
