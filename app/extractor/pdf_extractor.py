"""
extractor/pdf_extractor.py
──────────────────────────
Reads a PDF file and returns raw text using pdfminer.six.

pdfminer.six is chosen over PyPDF2 because it handles complex
resume layouts (multi-column, embedded fonts) far more accurately.
"""

import logging
from pathlib import Path
from io import StringIO

from pdfminer.high_level import extract_text_to_fp
from pdfminer.layout import LAParams

logger = logging.getLogger(__name__)


class PDFExtractionError(Exception):
    pass


def extract_text_from_pdf(filepath: str) -> str:
    """
    Extract all text from a PDF file.

    Parameters
    ----------
    filepath : str  Path to the .pdf file.

    Returns
    -------
    str  Raw text from every page.
    """
    path = Path(filepath)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {filepath}")
    if path.suffix.lower() != ".pdf":
        raise PDFExtractionError(f"Expected .pdf, got: {path.suffix}")

    laparams = LAParams(
        char_margin=2.0,
        line_margin=0.5,
        word_margin=0.1,
        detect_vertical=False,
    )

    output_buffer = StringIO()
    try:
        with open(path, "rb") as f:
            extract_text_to_fp(f, output_buffer, laparams=laparams,
                               output_type="text", codec="utf-8")
    except Exception as exc:
        raise PDFExtractionError(f"Could not parse PDF '{filepath}': {exc}") from exc

    text = output_buffer.getvalue()
    logger.info("PDF extracted | %s | %d chars", filepath, len(text))
    return text
