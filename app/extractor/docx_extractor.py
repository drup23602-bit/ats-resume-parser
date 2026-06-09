"""
extractor/docx_extractor.py
───────────────────────────
Reads a .docx file using python-docx and returns raw text.

Critical detail: many resumes use invisible tables for two-column
layouts. We read BOTH paragraphs and table cells so no content
is silently dropped.
"""

import logging
from pathlib import Path
from docx import Document
from docx.opc.exceptions import PackageNotFoundError

logger = logging.getLogger(__name__)


class DOCXExtractionError(Exception):
    pass


def extract_text_from_docx(filepath: str) -> str:
    """
    Extract all text from a DOCX file (paragraphs + tables).

    Parameters
    ----------
    filepath : str  Path to the .docx file.

    Returns
    -------
    str  Raw text joined by newlines.
    """
    path = Path(filepath)

    if not path.exists():
        raise FileNotFoundError(f"DOCX not found: {filepath}")
    if path.suffix.lower() != ".docx":
        raise DOCXExtractionError(f"Expected .docx, got: {path.suffix}")

    try:
        doc = Document(str(path))
    except PackageNotFoundError as exc:
        raise DOCXExtractionError(f"Cannot open DOCX '{filepath}': {exc}") from exc

    lines = []

    # Body paragraphs (headings, bullets, normal text)
    for para in doc.paragraphs:
        t = para.text.strip()
        if t:
            lines.append(t)

    # Table cells (invisible layout tables in resumes)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                t = cell.text.strip()
                if t:
                    lines.append(t)

    text = "\n".join(lines)
    logger.info("DOCX extracted | %s | %d chars", filepath, len(text))
    return text
