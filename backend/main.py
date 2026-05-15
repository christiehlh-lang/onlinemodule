"""FastAPI service for the SHeLL Health Literacy Editor."""

from __future__ import annotations

import logging
import os
from dataclasses import asdict
from typing import Any

import spacy
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from analyzers import complex_language, passive_voice, readability, text_structure

logger = logging.getLogger("shell-editor")
logging.basicConfig(level=logging.INFO)

_MODEL_NAME = os.environ.get("SPACY_MODEL", "en_core_web_sm")
try:
    nlp = spacy.load(_MODEL_NAME)
except OSError:
    logger.warning("spaCy model %s not found, downloading", _MODEL_NAME)
    from spacy.cli import download  # type: ignore[import]

    download(_MODEL_NAME)
    nlp = spacy.load(_MODEL_NAME)


class AnalyzeRequest(BaseModel):
    text: str = Field(default="", description="Text to analyze")
    excluded_words: list[str] = Field(default_factory=list, max_length=5)


class AnalyzeResponse(BaseModel):
    readability: dict[str, Any]
    complex_language: dict[str, Any]
    passive_voice: dict[str, Any]
    text_structure: dict[str, Any]


app = FastAPI(title="SHeLL Health Literacy Editor API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest) -> AnalyzeResponse:
    text = req.text or ""
    doc = nlp(text)

    read_result = readability.assess(doc)
    cl_result = complex_language.assess(doc, text, set(req.excluded_words))
    pv_result = passive_voice.assess(doc)
    ts_result = text_structure.assess(doc, text)

    return AnalyzeResponse(
        readability=asdict(read_result),
        complex_language={
            "thesaurus": [asdict(f) for f in cl_result.thesaurus],
            "uncommon": [asdict(f) for f in cl_result.uncommon],
            "acronyms": [asdict(f) for f in cl_result.acronyms],
            "word_count": cl_result.word_count,
            "flagged_count": cl_result.flagged_count,
            "complexity_percent": cl_result.complexity_percent,
        },
        passive_voice={
            "flags": [asdict(f) for f in pv_result.flags],
            "count": pv_result.count,
            "sentence_count": pv_result.sentence_count,
        },
        text_structure={
            "long_paragraphs": [asdict(f) for f in ts_result.long_paragraphs],
            "complex_questions": [asdict(f) for f in ts_result.complex_questions],
            "paragraph_count": ts_result.paragraph_count,
        },
    )
