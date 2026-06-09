"""
parser.py  —  ResumeParser
───────────────────────────
Top-level orchestrator. Ties together every module in the pipeline.

Usage:
    from app.parser import ResumeParser

    parser = ResumeParser()
    result = parser.parse_file("resume.pdf")   # as required by project brief
    print(result["name"])
    print(result["skills"])
"""

import json
import logging
from pathlib import Path
from typing import Optional

from app.extractor.pdf_extractor  import extract_text_from_pdf, PDFExtractionError
from app.extractor.docx_extractor import extract_text_from_docx, DOCXExtractionError
from app.extractor.cleaner        import clean_text
from app.segmentor.section_segmentor import segment_sections
from app.entities.contact_extractor  import extract_contact
from app.entities.ner_parser         import extract_entities
from app.entities.skill_parser       import extract_skills
from app.entities.experience_parser  import parse_experience
from app.entities.education_parser   import parse_education
from app.entities.projects_parser    import parse_projects

logger = logging.getLogger(__name__)

SUPPORTED = {".pdf", ".docx"}


class UnsupportedFileTypeError(Exception):
    pass


class ResumeParser:
    """
    ATS Resume Parser — core engine.

    Instantiate once, call parse_file() for each resume.
    The instance is stateless between calls.

    Pipeline
    --------
    File → Extract raw text → Clean → Segment sections
        → Contact (regex) → NER (BERT) → Skills (KB match)
        → Experience / Education / Projects (structured parsers)
        → JSON output dict

    Example
    -------
    >>> parser = ResumeParser()
    >>> data = parser.parse_file("resume.pdf")
    >>> data["name"]
    'Deepak Rai'
    >>> data["skills"]
    ['Docker', 'Node.js', 'React', 'Spring Boot']
    """

    def __init__(self, log_level: int = logging.WARNING):
        logging.basicConfig(
            level=log_level,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )

    # ── Step 1: Text extraction ────────────────────────────────────

    def _extract(self, filepath: str) -> str:
        ext = Path(filepath).suffix.lower()
        if ext not in SUPPORTED:
            raise UnsupportedFileTypeError(
                f"Unsupported format '{ext}'. Supported: PDF, DOCX."
            )
        if ext == ".pdf":
            return extract_text_from_pdf(filepath)
        return extract_text_from_docx(filepath)

    # ── Step 2: Name resolution ────────────────────────────────────

    def _resolve_name(self, entities: dict, sections: dict) -> Optional[str]:
        name = entities.get("candidate_name")
        if name:
            return name
        for line in sections.get("header", "").splitlines():
            line = line.strip()
            if line and len(line.split()) >= 2:
                return line
        return None

    # ── Public API ─────────────────────────────────────────────────

    def parse_file(self, file_path: str) -> dict:
        """
        Parse a resume file and return structured data.

        This is the primary method specified in the project brief.

        Parameters
        ----------
        file_path : str  Path to a .pdf or .docx file.

        Returns
        -------
        dict
            {
              "name"           : str | None,
              "contact"        : {email, phone, linkedin, github, portfolio},
              "summary"        : str | None,
              "experience"     : [{company, title, dates, description}],
              "education"      : [{institution, degree, field_of_study,
                                   graduation_year, gpa}],
              "skills"         : [str],
              "projects"       : [{name, description, technologies, url}],
              "certifications" : str | None,
              "meta"           : {filename, char_count, sections_found}
            }
        """
        file_path = str(file_path)
        logger.info("Parsing: %s", file_path)

        # 1. Extract
        raw      = self._extract(file_path)

        # 2. Clean
        cleaned  = clean_text(raw)

        # 3. Segment
        sections = segment_sections(cleaned)

        # 4. Contact — regex
        contact_text = (sections.get("header", "")
                        + "\n" + sections.get("contact", "")
                        + "\n" + cleaned[:500])
        contact  = extract_contact(contact_text)

        # 5. NER — BERT (ML core)
        entities = extract_entities(cleaned, sections)

        # 6. Skills — KB matching
        skills   = extract_skills(
            sections.get("skills", "") + "\n" + cleaned
        )

        # 7. Structured section parsers
        experience = parse_experience(sections.get("experience", ""))
        education  = parse_education(sections.get("education", ""))
        projects   = parse_projects(sections.get("projects", ""))

        # 8. Assemble
        return {
            "name":           self._resolve_name(entities, sections),
            "contact":        contact,
            "summary":        sections.get("summary"),
            "experience":     experience,
            "education":      education,
            "skills":         skills,
            "projects":       projects,
            "certifications": sections.get("certifications"),
            "meta": {
                "filename":      Path(file_path).name,
                "char_count":    len(cleaned),
                "sections_found": list(sections.keys()),
                "ner_model":     "dslim/bert-base-NER (HuggingFace Transformers)",
            },
        }

    def parse_file_to_json(self, file_path: str, indent: int = 2) -> str:
        """Convenience wrapper — returns pretty-printed JSON string."""
        return json.dumps(
            self.parse_file(file_path), indent=indent, ensure_ascii=False
        )
