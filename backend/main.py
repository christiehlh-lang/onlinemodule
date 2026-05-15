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

import llm
from analyzers import complex_language, passive_voice, readability, rewriter, text_structure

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
def health() -> dict[str, Any]:
    return {"status": "ok", "llm_available": llm.is_available()}


class RewriteRequest(BaseModel):
    text: str = Field(default="", description="Text to rewrite")
    excluded_words: list[str] = Field(default_factory=list, max_length=5)
    target_grade: int = Field(default=8, ge=1, le=20)
    use_llm: bool = Field(default=False)


class RewriteResponse(BaseModel):
    original_text: str
    rewritten_text: str
    changes: list[dict[str, str]]
    original_analysis: AnalyzeResponse
    rewritten_analysis: AnalyzeResponse
    llm_used: bool
    llm_notes: list[str] = Field(default_factory=list)


def _analyze(text: str, excluded: list[str]) -> AnalyzeResponse:
    doc = nlp(text)
    read_result = readability.assess(doc)
    cl_result = complex_language.assess(doc, text, set(excluded))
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


@app.post("/rewrite", response_model=RewriteResponse)
def rewrite_endpoint(req: RewriteRequest) -> RewriteResponse:
    original_text = req.text or ""
    original_analysis = _analyze(original_text, req.excluded_words)

    doc = nlp(original_text)
    rule_result = rewriter.rewrite(doc, original_text)
    current_text = rule_result.text
    changes = [{"kind": c.kind, "detail": c.detail} for c in rule_result.changes]

    llm_used = False
    llm_notes: list[str] = []

    if req.use_llm and llm.is_available():
        current_analysis = _analyze(current_text, req.excluded_words)
        if current_analysis.readability["grade"] > req.target_grade:

            def grade_for(t: str) -> int:
                return readability.assess(nlp(t)).grade

            try:
                result = llm.polish(
                    text=current_text,
                    target_grade=req.target_grade,
                    current_grade=current_analysis.readability["grade"],
                    assessment_summary=current_analysis.model_dump(),
                    grade_for=grade_for,
                )
                current_text = result.text
                llm_used = True
                llm_notes = result.notes
                changes.append(
                    {
                        "kind": "llm_polish",
                        "detail": f"{result.model}, {result.iterations} iteration(s)",
                    }
                )
            except Exception as exc:  # noqa: BLE001
                logger.exception("LLM polish failed")
                llm_notes = [f"LLM polish failed: {exc}"]

    rewritten_analysis = _analyze(current_text, req.excluded_words)
    return RewriteResponse(
        original_text=original_text,
        rewritten_text=current_text,
        changes=changes,
        original_analysis=original_analysis,
        rewritten_analysis=rewritten_analysis,
        llm_used=llm_used,
        llm_notes=llm_notes,
    )


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest) -> AnalyzeResponse:
    return _analyze(req.text or "", req.excluded_words)
