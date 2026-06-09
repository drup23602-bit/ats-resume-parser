"""
entities/skill_parser.py
─────────────────────────
Extracts skills by matching resume text against a curated knowledge
base (data/skills.json) using n-gram tokenisation.

Why this approach?
  Skills are multi-word ("Machine Learning", "React Native") and have
  many surface forms ("react.js", "ReactJS", "React JS" → "React").
  A simple word search would miss both. N-gram matching against an
  alias dictionary solves both problems cleanly.

Algorithm:
  1. Load skills.json → build alias → canonical_name lookup
  2. Tokenise resume text preserving '.' '+' '#' (for c++, react.js)
  3. Generate all 1-4 word n-grams from token list
  4. Check each n-gram against the alias lookup
  5. Return sorted list of canonical skill names

Public API:
  extract_skills(text: str) -> list[str]
"""

import json
import re
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

_SKILLS_JSON = Path(__file__).parent.parent.parent / "data" / "skills.json"
_ALIAS_MAP: Optional[dict[str, str]] = None


def _load_kb(path: Path = _SKILLS_JSON) -> dict[str, str]:
    """Load skills.json once and cache as alias → canonical dict."""
    global _ALIAS_MAP
    if _ALIAS_MAP is not None:
        return _ALIAS_MAP

    if not path.exists():
        logger.error("skills.json not found at %s", path)
        _ALIAS_MAP = {}
        return _ALIAS_MAP

    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    alias_map: dict[str, str] = {}
    for entry in data.get("skills", []):
        canonical = entry["canonical"]
        alias_map[canonical.lower()] = canonical
        for alias in entry.get("aliases", []):
            alias_map[alias.strip().lower()] = canonical

    logger.info("Skill KB: %d aliases loaded", len(alias_map))
    _ALIAS_MAP = alias_map
    return _ALIAS_MAP


def _tokenise(text: str) -> list[str]:
    """
    Tokenise text into lowercase words.
    Preserves '.' '+' '#' so react.js / c++ / c# match their aliases.
    """
    tokens = re.split(r"[\s,;|•\-–—()\[\]{}'\"]+", text.lower())
    return [t for t in tokens if t]


def _ngrams(tokens: list[str], max_n: int = 4) -> list[str]:
    """Generate all n-grams from 1 to max_n words."""
    result = []
    n = len(tokens)
    for size in range(1, min(max_n + 1, n + 1)):
        for i in range(n - size + 1):
            result.append(" ".join(tokens[i: i + size]))
    return result


def extract_skills(text: str) -> list[str]:
    """
    Extract canonical skill names from resume text.

    Parameters
    ----------
    text : str  Full cleaned resume text.

    Returns
    -------
    list[str]  Sorted list of canonical skill names.
               e.g. ["AWS", "Docker", "Machine Learning", "Python"]

    Example
    -------
    >>> extract_skills("Built with react.js and node — deployed on AWS")
    ['AWS', 'Node.js', 'React']
    """
    alias_map = _load_kb()
    if not alias_map:
        return []

    tokens = _tokenise(text)
    found: set[str] = set()

    for ngram in _ngrams(tokens):
        canonical = alias_map.get(ngram)
        if canonical:
            found.add(canonical)

    result = sorted(found)
    logger.info("Skills found: %d", len(result))
    return result


def reload_kb(path: Optional[str] = None) -> int:
    """Force-reload the KB from disk. Useful during development."""
    global _ALIAS_MAP
    _ALIAS_MAP = None
    p = Path(path) if path else _SKILLS_JSON
    return len(_load_kb(p))
