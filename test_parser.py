#!/usr/bin/env python3
"""
test_parser.py  —  Demo & smoke test
──────────────────────────────────────
Usage:
    python test_parser.py                        # built-in sample resume
    python test_parser.py path/to/resume.pdf
    python test_parser.py path/to/resume.docx
"""

import sys
import json
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.parser import ResumeParser

SAMPLE = """\
Deepak Rai
deepak.rai@gmail.com | +91-8423673901
linkedin.com/in/deepakrai | github.com/deepakrai

SUMMARY
Motivated Software Developer proficient in React, Node.js, and Spring Boot.
Eager to apply problem-solving skills and agile methodologies.

EXPERIENCE

Software Engineer Intern
TechCorp India, Varanasi
May 2024 - August 2024
- Built REST APIs using Python and FastAPI
- Deployed services on AWS using Docker containerisation
- Reduced latency by 30% through Redis caching

EDUCATION

B.Tech in Computer Science & Engineering
ASHOKA INSTITUTE OF TECHNOLOGY AND MANAGEMENT
2021 - 2025
CGPA: 8.7/10

SKILLS
Python, React, Node.js, Spring Boot, Docker, AWS, SQL, Git,
Machine Learning, REST API, MongoDB

PROJECTS

ATS Resume Parser
NLP-based resume parser powered by HuggingFace BERT and FastAPI.
Technologies: Python, HuggingFace Transformers, FastAPI, Docker
https://github.com/deepakrai/ats-parser

Sentiment Analysis Dashboard
Real-time Twitter sentiment analysis using BERT and Streamlit.
Technologies: Python, PyTorch, Transformers, Streamlit, MongoDB

CERTIFICATIONS
AWS Cloud Practitioner 2023
CCC Certificate - Skilltree Institute, Varanasi
"""


def make_sample_docx(text: str) -> str:
    from docx import Document
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    tmp = tempfile.NamedTemporaryFile(suffix=".docx", delete=False, prefix="sample_")
    tmp.close()
    doc.save(tmp.name)
    return tmp.name


def main():
    parser = ResumeParser()

    if len(sys.argv) > 1:
        filepath = sys.argv[1]
        cleanup  = False
        print(f"\n Parsing: {filepath}\n")
    else:
        print("\n No file given — generating sample DOCX...\n")
        filepath = make_sample_docx(SAMPLE)
        cleanup  = True

    try:
        result = parser.parse_file(filepath)

        print("=" * 62)
        print("  PARSE RESULT")
        print("=" * 62)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        print("=" * 62)
        print(f"\n Done!")
        print(f"   NER model : {result['meta']['ner_model']}")
        print(f"   Name      : {result['name']}")
        print(f"   Email     : {result['contact']['email']}")
        print(f"   Phone     : {result['contact']['phone']}")
        print(f"   LinkedIn  : {result['contact']['linkedin']}")
        print(f"   GitHub    : {result['contact']['github']}")
        print(f"   Skills ({len(result['skills'])}): {', '.join(result['skills'][:8])}"
              f"{'...' if len(result['skills']) > 8 else ''}")
        print(f"   Experience: {len(result['experience'])} entries")
        print(f"   Education : {len(result['education'])} entries")
        print(f"   Projects  : {len(result['projects'])} entries")
        print(f"   Sections  : {result['meta']['sections_found']}")

    except Exception as e:
        print(f"\n Error: {e}")
        raise
    finally:
        if cleanup and os.path.exists(filepath):
            os.unlink(filepath)


if __name__ == "__main__":
    main()
