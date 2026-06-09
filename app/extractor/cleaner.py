"""
extractor/cleaner.py
────────────────────
Normalises raw text extracted from PDFs or DOCX files.

Pipeline (order matters):
  1. replace_bullet_points  — Unicode bullets → '- '
  2. remove_non_ascii       — strip decoration, keep printable ASCII
  3. remove_page_artifacts  — drop page numbers / boilerplate headers
  4. fix_line_breaks        — normalise \\r\\n, collapse excess blanks
  5. normalize_whitespace   — collapse multiple spaces within lines

Public API:
  clean_text(raw_text: str) -> str
"""

import re
import logging

logger = logging.getLogger(__name__)

BULLET_CHARS = (
    "\u2022", "\u2023", "\u25E6", "\u2043", "\u2219",
    "\uFEFF", "\u00B7", "\u25AA", "\u25CF",
)

PAGE_ARTIFACT_PATTERNS = [
    r"page\s+\d+\s+of\s+\d+",
    r"^\s*\d+\s*$",
    r"confidential|curriculum vitae",
]


def replace_bullet_points(text: str) -> str:
    for char in BULLET_CHARS:
        text = re.sub(re.escape(char) + r"\s*", "- ", text)
    return text


def remove_non_ascii(text: str) -> str:
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u201C", '"').replace("\u201D", '"')
    return re.sub(r"[^\x20-\x7E\n\r\t]", "", text)


def remove_page_artifacts(text: str) -> str:
    lines = text.splitlines()
    return "\n".join(
        line for line in lines
        if not any(re.search(p, line, re.IGNORECASE) for p in PAGE_ARTIFACT_PATTERNS)
    )


def fix_line_breaks(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.splitlines()]
    result, blank_count = [], 0
    for line in lines:
        if line == "":
            blank_count += 1
            if blank_count <= 1:
                result.append(line)
        else:
            blank_count = 0
            result.append(line)
    return "\n".join(result)


def normalize_whitespace(text: str) -> str:
    text = text.replace("\t", " ")
    return re.sub(r"[ ]{2,}", " ", text)


def clean_text(raw_text: str) -> str:
    """
    Master cleaning pipeline.

    Parameters
    ----------
    raw_text : str  Direct output of pdf_extractor or docx_extractor.

    Returns
    -------
    str  Clean, normalised text ready for segmentation and NLP.
    """
    if not raw_text or not raw_text.strip():
        return ""

    text = replace_bullet_points(raw_text)
    text = remove_non_ascii(text)
    text = remove_page_artifacts(text)
    text = fix_line_breaks(text)
    text = normalize_whitespace(text)
    return text.strip()
