"""
api/main.py  —  FastAPI Application
─────────────────────────────────────
POST /parse  — upload a resume, receive structured JSON.

Run:
    uvicorn app.api.main:app --reload --port 8000

Swagger UI:
    http://localhost:8000/docs
"""

import os
import tempfile
import logging
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

from app.parser import ResumeParser, UnsupportedFileTypeError

logger = logging.getLogger(__name__)

app = FastAPI(
    title="ATS Resume Parser",
    description=(
        "Upload a PDF or DOCX resume and receive structured JSON. "
        "NER powered by HuggingFace BERT (dslim/bert-base-NER)."
    ),
    version="2.0.0",
)

_parser = ResumeParser()


@app.get("/")
def root():
    return {
        "status": "running",
        "message": "ATS Resume Parser API — POST /parse to upload a resume.",
        "ner_model": "dslim/bert-base-NER (HuggingFace Transformers)",
    }


@app.post("/parse")
async def parse_resume(file: UploadFile = File(...)):
    """
    Parse an uploaded resume.

    - **file**: PDF or DOCX (max 5 MB)

    Returns structured JSON with name, contact, skills, experience,
    education, projects, and certifications.
    NER (name and organisation detection) is powered by BERT.
    """
    ext = Path(file.filename).suffix.lower()
    if ext not in {".pdf", ".docx"}:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Please upload PDF or DOCX.",
        )

    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large. Max 5 MB.")

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            tmp.write(contents)
            tmp_path = tmp.name

        result = _parser.parse_file(tmp_path)
        return JSONResponse(content=result)

    except UnsupportedFileTypeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Parse failed: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Parse error: {e}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)
