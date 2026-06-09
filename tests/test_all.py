"""
tests/test_all.py
──────────────────
Full test suite for the ATS Resume Parser v2 (BERT-powered).

Run:
    cd ats_resume_parser
    python -m pytest tests/test_all.py -v
"""

import os
import sys
import json
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.extractor.cleaner          import clean_text
from app.segmentor.section_segmentor import segment_sections
from app.entities.contact_extractor  import extract_contact
from app.entities.skill_parser       import extract_skills
from app.entities.experience_parser  import parse_experience
from app.entities.education_parser   import parse_education
from app.entities.projects_parser    import parse_projects
from app.parser import ResumeParser, UnsupportedFileTypeError

SAMPLE = """
Deepak Rai
deepak.rai@gmail.com | +91-8423673901
linkedin.com/in/deepakrai | github.com/deepakrai

SUMMARY
Motivated Software Developer proficient in React, Node.js, and Spring Boot.

EXPERIENCE

Software Engineer Intern
TechCorp India, Varanasi
May 2024 - August 2024
- Built REST APIs using Python and FastAPI
- Deployed services on AWS using Docker

EDUCATION

B.Tech in Computer Science & Engineering
ASHOKA INSTITUTE OF TECHNOLOGY AND MANAGEMENT
2021 - 2025
CGPA: 8.7/10

SKILLS
Python, React, Node.js, Spring Boot, Docker, AWS, SQL, Git, Machine Learning

PROJECTS

ATS Resume Parser
NLP resume parser using BERT and FastAPI
Technologies: Python, HuggingFace, FastAPI, Docker
https://github.com/deepakrai/ats-parser

CERTIFICATIONS
AWS Cloud Practitioner 2023
""".strip()


class TestCleaner(unittest.TestCase):
    def test_bullet_replaced(self):
        self.assertIn("- Python", clean_text("\u2022 Python"))

    def test_empty_returns_empty(self):
        self.assertEqual(clean_text(""), "")

    def test_en_dash_becomes_hyphen(self):
        self.assertIn("-", clean_text("2020\u20132022"))

    def test_windows_line_endings(self):
        self.assertNotIn("\r", clean_text("Hello\r\nWorld"))

    def test_page_number_removed(self):
        self.assertNotIn("Page 1 of 2", clean_text("Hello\nPage 1 of 2\nWorld"))


class TestSegmentor(unittest.TestCase):
    def setUp(self):
        self.sections = segment_sections(clean_text(SAMPLE))

    def test_experience_detected(self):
        self.assertIn("experience", self.sections)

    def test_education_detected(self):
        self.assertIn("education", self.sections)

    def test_skills_detected(self):
        self.assertIn("skills", self.sections)

    def test_projects_detected(self):
        self.assertIn("projects", self.sections)

    def test_experience_has_techcorp(self):
        self.assertIn("TechCorp", self.sections.get("experience", ""))

    def test_skills_has_python(self):
        self.assertIn("Python", self.sections.get("skills", ""))

    def test_empty_returns_empty(self):
        self.assertEqual(segment_sections(""), {})


class TestContactExtractor(unittest.TestCase):
    def test_email(self):
        r = extract_contact("deepak.rai@gmail.com")
        self.assertEqual(r["email"], "deepak.rai@gmail.com")

    def test_phone(self):
        r = extract_contact("+91-8423673901")
        self.assertIsNotNone(r["phone"])
        self.assertIn("8423673901", r["phone"])

    def test_linkedin(self):
        r = extract_contact("linkedin.com/in/deepakrai")
        self.assertIsNotNone(r["linkedin"])

    def test_github(self):
        r = extract_contact("github.com/deepakrai")
        self.assertIsNotNone(r["github"])

    def test_no_contact(self):
        r = extract_contact("Software engineer with 5 years experience.")
        self.assertIsNone(r["email"])
        self.assertIsNone(r["phone"])


class TestSkillExtractor(unittest.TestCase):
    def test_exact_match(self):
        self.assertIn("Python", extract_skills("I know Python and Java"))

    def test_alias_reactjs(self):
        self.assertIn("React", extract_skills("Built with react.js"))

    def test_alias_ml(self):
        self.assertIn("Machine Learning", extract_skills("Experience in ML"))

    def test_alias_nodejs(self):
        self.assertIn("Node.js", extract_skills("Used node.js for backend"))

    def test_multiword(self):
        self.assertIn("Machine Learning", extract_skills("machine learning engineer"))

    def test_case_insensitive(self):
        self.assertIn("Docker", extract_skills("DOCKER containers"))

    def test_sorted_output(self):
        s = extract_skills("React Python Docker")
        self.assertEqual(s, sorted(s))

    def test_empty(self):
        self.assertEqual(extract_skills(""), [])

    def test_full_resume(self):
        skills = extract_skills(SAMPLE)
        self.assertIn("Python", skills)
        self.assertIn("React", skills)
        self.assertIn("Docker", skills)


class TestExperienceParser(unittest.TestCase):
    def setUp(self):
        sections = segment_sections(clean_text(SAMPLE))
        self.exp = parse_experience(sections.get("experience", ""))

    def test_returns_list(self):
        self.assertIsInstance(self.exp, list)

    def test_has_entries(self):
        self.assertGreater(len(self.exp), 0)

    def test_entry_keys(self):
        for key in ("company", "title", "dates", "description"):
            self.assertIn(key, self.exp[0])

    def test_empty_returns_empty(self):
        self.assertEqual(parse_experience(""), [])


class TestEducationParser(unittest.TestCase):
    def setUp(self):
        sections = segment_sections(clean_text(SAMPLE))
        self.edu = parse_education(sections.get("education", ""))

    def test_returns_list(self):
        self.assertIsInstance(self.edu, list)

    def test_has_entries(self):
        self.assertGreater(len(self.edu), 0)

    def test_entry_keys(self):
        for key in ("institution", "degree", "field_of_study", "graduation_year", "gpa"):
            self.assertIn(key, self.edu[0])

    def test_btech_detected(self):
        degrees = [e.get("degree") for e in self.edu if e.get("degree")]
        self.assertTrue(any("TECH" in d or "B" in d for d in degrees))

    def test_empty_returns_empty(self):
        self.assertEqual(parse_education(""), [])


class TestProjectsParser(unittest.TestCase):
    def setUp(self):
        sections = segment_sections(clean_text(SAMPLE))
        self.proj = parse_projects(sections.get("projects", ""))

    def test_returns_list(self):
        self.assertIsInstance(self.proj, list)

    def test_has_entries(self):
        self.assertGreater(len(self.proj), 0)

    def test_entry_keys(self):
        for key in ("name", "description", "technologies", "url"):
            self.assertIn(key, self.proj[0])

    def test_url_extracted(self):
        urls = [p["url"] for p in self.proj if p.get("url")]
        self.assertTrue(any("github" in u for u in urls))

    def test_empty_returns_empty(self):
        self.assertEqual(parse_projects(""), [])


class TestResumeParserIntegration(unittest.TestCase):
    def _make_docx(self, text: str) -> str:
        try:
            from docx import Document
        except ImportError:
            self.skipTest("python-docx not installed")
        doc = Document()
        for line in text.splitlines():
            doc.add_paragraph(line)
        tmp = tempfile.NamedTemporaryFile(suffix=".docx", delete=False)
        tmp.close()
        doc.save(tmp.name)
        return tmp.name

    def test_parse_returns_dict(self):
        path = self._make_docx(SAMPLE)
        try:
            result = ResumeParser().parse_file(path)
            self.assertIsInstance(result, dict)
        finally:
            os.unlink(path)

    def test_required_keys_present(self):
        path = self._make_docx(SAMPLE)
        try:
            result = ResumeParser().parse_file(path)
            for key in ("name", "contact", "skills", "experience",
                        "education", "projects", "meta"):
                self.assertIn(key, result)
        finally:
            os.unlink(path)

    def test_skills_extracted(self):
        path = self._make_docx(SAMPLE)
        try:
            result = ResumeParser().parse_file(path)
            self.assertIn("Python", result["skills"])
        finally:
            os.unlink(path)

    def test_email_extracted(self):
        path = self._make_docx(SAMPLE)
        try:
            result = ResumeParser().parse_file(path)
            self.assertEqual(result["contact"]["email"], "deepak.rai@gmail.com")
        finally:
            os.unlink(path)

    def test_meta_has_ner_model(self):
        path = self._make_docx(SAMPLE)
        try:
            result = ResumeParser().parse_file(path)
            self.assertIn("bert", result["meta"]["ner_model"].lower())
        finally:
            os.unlink(path)

    def test_unsupported_type_raises(self):
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"hello")
            path = f.name
        try:
            with self.assertRaises(UnsupportedFileTypeError):
                ResumeParser().parse_file(path)
        finally:
            os.unlink(path)

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            ResumeParser().parse_file("/nonexistent/resume.pdf")

    def test_parse_to_json_valid(self):
        path = self._make_docx(SAMPLE)
        try:
            json_str = ResumeParser().parse_file_to_json(path)
            parsed = json.loads(json_str)
            self.assertIn("name", parsed)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
