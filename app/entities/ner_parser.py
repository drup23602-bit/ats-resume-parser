"""
entities/ner_parser.py
───────────────────────
Named Entity Recognition using HuggingFace Transformers (BERT).

This is the ML core of the project — the component that makes this
an ML internship project rather than a pure rule-based system.

Model used: dslim/bert-base-NER
  - Fine-tuned BERT-base on CoNLL-2003 NER dataset
  - Detects: PER (person), ORG (organisation), LOC (location), MISC
  - ~400 MB download on first run (cached locally after that)
  - Runs on CPU — no GPU required

Why BERT for NER?
  Traditional rule-based NER (like spaCy's EntityRuler) uses hand-
  crafted patterns. BERT uses a 12-layer transformer architecture
  trained on millions of sentences. It understands context:
    "Apple is hiring" → Apple = ORG
    "I ate an apple"  → apple = not an entity
  Rule-based systems cannot make this distinction.

Architecture:
  Input text
      ↓
  BERT Tokenizer (WordPiece tokenization)
      ↓
  BERT Encoder (12 transformer layers, 768 hidden dims)
      ↓
  Token Classification Head (linear layer → NER labels)
      ↓
  Aggregated entities (B-/I- prefix handling)
      ↓
  Filtered by label type (PER, ORG)

Public API:
  extract_entities(text: str, sections: dict) -> dict
"""

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# ── BERT pipeline (lazy singleton — loaded once on first call) ──────
_ner_pipeline = None


def _get_ner_pipeline():
    """
    Load the HuggingFace BERT NER pipeline.

    Uses a lazy singleton pattern — the model is large (~400 MB) so
    we load it once and reuse it for every resume parsed.

    Model: dslim/bert-base-NER
      Trained on CoNLL-2003, recognises PER / ORG / LOC / MISC.
      Runs on CPU with no special hardware requirements.
    """
    global _ner_pipeline
    if _ner_pipeline is not None:
        return _ner_pipeline

    try:
        from transformers import pipeline
        logger.info("Loading BERT NER model (dslim/bert-base-NER)...")
        logger.info("First run: downloading ~400 MB model weights...")
        _ner_pipeline = pipeline(
            task="ner",
            model="dslim/bert-base-NER",
            aggregation_strategy="simple",  # merges B-/I- tokens into spans
        )
        logger.info("BERT NER model loaded successfully.")
    except ImportError:
        logger.error(
            "transformers library not installed. "
            "Run: pip install transformers torch"
        )
        _ner_pipeline = None
    except Exception as exc:
        logger.error("Failed to load BERT model: %s", exc)
        _ner_pipeline = None

    return _ner_pipeline


# ── Helper patterns ────────────────────────────────────────────────

# Name-like: 2-4 capitalised words, no digits
_RE_NAME = re.compile(r"^([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})$")

# University indicator words for classifying ORG entities
_UNIVERSITY_WORDS = {
    "university", "college", "institute", "institution", "school",
    "iit", "nit", "bits", "iiit", "academy", "polytechnic",
}

# Degree patterns for regex fallback
_DEGREE_PATTERNS = [
    r"\b(b\.?tech|b\.?e\.?|b\.?sc|b\.?a\.?|b\.?com)\b",
    r"\b(m\.?tech|m\.?e\.?|m\.?sc|m\.?a\.?|mba|m\.?phil)\b",
    r"\b(ph\.?d|doctorate|bachelor['s]*|master['s]*|associate)\b",
    r"\b(b\.?s\.?|m\.?s\.?)\b",
]
_RE_DEGREE = re.compile("|".join(_DEGREE_PATTERNS), re.IGNORECASE)


def _run_bert_ner(text: str) -> list[dict]:
    """
    Run BERT NER on a text chunk and return raw entity list.

    BERT has a 512-token limit. We split long texts into overlapping
    chunks to avoid missing entities near the boundaries.

    Parameters
    ----------
    text : str

    Returns
    -------
    list[dict]  Each dict: {entity_group, score, word, start, end}
    """
    nlp = _get_ner_pipeline()
    if nlp is None:
        return []

    # Split into ~400 word chunks with 50 word overlap
    words = text.split()
    chunk_size = 400
    overlap = 50
    chunks = []

    if len(words) <= chunk_size:
        chunks = [text]
    else:
        for i in range(0, len(words), chunk_size - overlap):
            chunk = " ".join(words[i: i + chunk_size])
            chunks.append(chunk)

    all_entities = []
    for chunk in chunks:
        try:
            entities = nlp(chunk)
            all_entities.extend(entities)
        except Exception as exc:
            logger.warning("BERT NER chunk failed: %s", exc)

    return all_entities


def _extract_name_from_header(header_text: str) -> Optional[str]:
    """
    Candidate name is almost always the first non-empty line.
    We validate it with a regex (2-4 capitalised words, no digits).
    """
    for line in header_text.splitlines():
        line = line.strip()
        if not line:
            continue
        if _RE_NAME.match(line):
            return line
        # Handle "Name | Title" format — try first segment
        first = re.split(r"[|·•\-,/]", line)[0].strip()
        if _RE_NAME.match(first):
            return first
        break  # only check first non-empty line
    return None


def _extract_degrees(text: str) -> list[str]:
    """Extract degree titles using regex patterns."""
    found = set()
    for match in _RE_DEGREE.finditer(text):
        found.add(match.group(0).upper())
    return sorted(found)


def extract_entities(text: str, sections: dict) -> dict:
    """
    Extract named entities using HuggingFace BERT NER.

    BERT identifies PER (person names) and ORG (organisations)
    from context. We then classify ORGs into universities vs companies
    based on keyword analysis.

    Parameters
    ----------
    text : str      Full cleaned resume text.
    sections : dict Output of segment_sections().

    Returns
    -------
    dict
        candidate_name : str | None
        universities   : list[str]
        organizations  : list[str]
        degrees        : list[str]

    Example
    -------
    >>> ents = extract_entities(full_text, sections)
    >>> ents['candidate_name']
    'Deepak Rai'
    >>> ents['organizations']
    ['Google', 'IIT Hyderabad']
    """
    result = {
        "candidate_name": None,
        "universities":   [],
        "organizations":  [],
        "degrees":        [],
    }

    # ── 1. Candidate name ──────────────────────────────────────────
    # Strategy: try header section first (most reliable),
    # then fall back to BERT PER entities.
    header_text = sections.get("header", "")
    result["candidate_name"] = _extract_name_from_header(header_text)

    # ── 2. Run BERT NER on full text ───────────────────────────────
    # We use the full text for maximum recall. BERT reads the entire
    # resume and flags every PER and ORG it finds with confidence scores.
    bert_entities = _run_bert_ner(text)

    persons = []
    orgs    = []

    for ent in bert_entities:
        label = ent.get("entity_group", "")
        word  = ent.get("word", "").strip()
        score = ent.get("score", 0)

        # Only keep high-confidence entities (score > 0.80)
        if score < 0.80 or not word or len(word) < 2:
            continue

        if label == "PER":
            persons.append(word)
        elif label == "ORG":
            orgs.append(word)

    # ── 3. Name fallback — use BERT PER if header didn't find one ──
    if not result["candidate_name"] and persons:
        # First PER entity is most likely the candidate's name
        result["candidate_name"] = persons[0]

    # ── 4. Classify ORGs → universities vs companies ───────────────
    universities = []
    organizations = []
    seen = set()

    for org in orgs:
        if org.lower() in seen:
            continue
        seen.add(org.lower())

        org_lower = org.lower()
        if any(word in org_lower for word in _UNIVERSITY_WORDS):
            universities.append(org)
        else:
            organizations.append(org)

    # ── 5. Degrees — regex on education section ────────────────────
    edu_text = sections.get("education", text)
    result["degrees"]      = _extract_degrees(edu_text)
    result["universities"] = universities[:10]
    result["organizations"] = organizations[:10]

    logger.info(
        "NER complete | name=%s | orgs=%d | unis=%d | degrees=%d",
        result["candidate_name"],
        len(result["organizations"]),
        len(result["universities"]),
        len(result["degrees"]),
    )
    return result
