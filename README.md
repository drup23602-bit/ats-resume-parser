# ATS Resume Parser v2
### NLP Internship Project — BERT-Powered Resume Parser

Reads PDF and DOCX resumes, extracts structured information, and returns clean JSON.
**NER is powered by HuggingFace BERT** (`dslim/bert-base-NER`).

---

## Tech Stack

| Component | Library | Type |
|-----------|---------|------|
| PDF extraction | `pdfminer.six` | Rule-based |
| DOCX extraction | `python-docx` | Rule-based |
| Text cleaning | Custom pipeline | Rule-based |
| Section segmentation | Keyword heuristics | Rule-based |
| Contact extraction | Regex | Rule-based |
| **NER (names, orgs)** | **HuggingFace Transformers (BERT)** | **ML — deep learning** |
| Skill extraction | JSON knowledge base + n-gram matching | Rule-based |
| API | FastAPI | — |

---

## Project Structure

```
ats_resume_parser/
├── app/
│   ├── parser.py                    # ResumeParser — main orchestrator
│   ├── extractor/
│   │   ├── pdf_extractor.py         # pdfminer.six PDF → text
│   │   ├── docx_extractor.py        # python-docx DOCX → text
│   │   └── cleaner.py               # 5-step text normalisation
│   ├── segmentor/
│   │   └── section_segmentor.py     # keyword-heuristic section detection
│   ├── entities/
│   │   ├── contact_extractor.py     # regex: email, phone, LinkedIn, GitHub
│   │   ├── ner_parser.py            # BERT NER: names, organisations, degrees
│   │   ├── skill_parser.py          # KB matching: skills + alias resolution
│   │   ├── experience_parser.py     # structured job entry parsing
│   │   ├── education_parser.py      # structured education entry parsing
│   │   └── projects_parser.py       # structured project entry parsing
│   └── api/
│       └── main.py                  # FastAPI POST /parse endpoint
├── data/
│   └── skills.json                  # skill knowledge base (60+ skills, 300+ aliases)
├── tests/
│   └── test_all.py                  # full test suite
├── test_parser.py                   # quick demo script
├── requirements.txt
└── README.md
```

---

## Installation

```bash
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Mac/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download spaCy model (optional — used for segmentation)
python -m spacy download en_core_web_sm

# Note: HuggingFace BERT model (~400 MB) downloads automatically
# on first run and is cached locally after that.
```

---

## Usage

### Command line

```bash
python test_parser.py                              # built-in sample
python test_parser.py "C:\Users\You\resume.pdf"   # your resume
```

### Python API

```python
from app.parser import ResumeParser

parser = ResumeParser()
result = parser.parse_file("resume.pdf")

print(result["name"])        # "Deepak Rai"
print(result["skills"])      # ["AWS", "Docker", "Python", ...]
print(result["experience"])  # [{company, title, dates, description}]
```

### REST API

```bash
uvicorn app.api.main:app --reload --port 8000
# Open: http://localhost:8000/docs
```

---

## Output Schema

```json
{
  "name": "Deepak Rai",
  "contact": {
    "email": "deepak@gmail.com",
    "phone": "918423673901",
    "linkedin": "linkedin.com/in/deepakrai",
    "github": "github.com/deepakrai",
    "portfolio": null
  },
  "summary": "Motivated Software Developer...",
  "experience": [
    {
      "company": "TechCorp India",
      "title": "Software Engineer Intern",
      "dates": "May 2024 - August 2024",
      "description": "Built REST APIs using Python and FastAPI..."
    }
  ],
  "education": [
    {
      "institution": "ASHOKA INSTITUTE OF TECHNOLOGY AND MANAGEMENT",
      "degree": "B.TECH",
      "field_of_study": "Computer Science & Engineering",
      "graduation_year": "2025",
      "gpa": "8.7"
    }
  ],
  "skills": ["AWS", "Docker", "Git", "Machine Learning", "Python", "React"],
  "projects": [
    {
      "name": "ATS Resume Parser",
      "description": "NLP-based resume parser powered by BERT...",
      "technologies": ["Python", "HuggingFace Transformers", "FastAPI"],
      "url": "https://github.com/deepakrai/ats-parser"
    }
  ],
  "certifications": "AWS Cloud Practitioner 2023",
  "meta": {
    "filename": "resume.pdf",
    "char_count": 1842,
    "sections_found": ["header", "summary", "experience", "education", "skills", "projects", "certifications"],
    "ner_model": "dslim/bert-base-NER (HuggingFace Transformers)"
  }
}
```

---

## How BERT NER Works

```
Resume text
    ↓
BERT Tokenizer (WordPiece — splits "HuggingFace" → ["Hugging", "##Face"])
    ↓
12-layer Transformer Encoder (768 hidden dimensions, self-attention)
    ↓
Token Classification Head (linear layer → B-PER / I-PER / B-ORG / O ...)
    ↓
Aggregation (B-/I- prefix merging → "Deepak Rai" as one span)
    ↓
Filter by confidence > 0.80
    ↓
Classify ORGs → universities vs companies
```

This is fundamentally different from rule-based NER:
BERT understands **context** — "Apple" in "Apple is hiring" → ORG,
but "apple" in "I ate an apple" → not an entity.

---

## Run Tests

```bash
python -m pytest tests/test_all.py -v
```
