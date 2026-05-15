"""Text structure assessment: long paragraphs and complex questions."""

from __future__ import annotations

import re
from dataclasses import dataclass

_PARAGRAPH_SENTENCE_LIMIT = 8
_PARAGRAPH_WORD_LIMIT = 150
_COMPLEX_QUESTION_WORD_MIN = 12
_COMPLEX_QUESTION_CONJUNCTION_MIN = 2
_CONJUNCTIONS = {"for", "and", "nor", "but", "or", "yet", "so"}


@dataclass
class StructureFlag:
    start: int
    end: int
    category: str
    detail: str


@dataclass
class StructureResult:
    long_paragraphs: list[StructureFlag]
    complex_questions: list[StructureFlag]
    paragraph_count: int


def _paragraphs(text: str) -> list[tuple[int, int, str]]:
    out: list[tuple[int, int, str]] = []
    pos = 0
    for chunk in re.split(r"(\n\s*\n)", text):
        if not chunk:
            continue
        if chunk.strip() == "":
            pos += len(chunk)
            continue
        start = pos
        end = pos + len(chunk)
        out.append((start, end, chunk))
        pos = end
    return out


def assess(doc, text: str) -> StructureResult:
    long_paragraphs: list[StructureFlag] = []
    paragraph_spans = _paragraphs(text)

    sentences_by_char = []
    for sent in doc.sents:
        if any(t.is_alpha for t in sent):
            sentences_by_char.append((sent.start_char, sent.end_char, sent))

    for start, end, _ in paragraph_spans:
        sents_in = [s for s in sentences_by_char if s[0] >= start and s[1] <= end]
        word_count = sum(1 for s in sents_in for t in s[2] if t.is_alpha)
        sentence_count = len(sents_in)
        if sentence_count > _PARAGRAPH_SENTENCE_LIMIT or word_count > _PARAGRAPH_WORD_LIMIT:
            long_paragraphs.append(
                StructureFlag(
                    start=start,
                    end=end,
                    category="long_paragraph",
                    detail=f"{sentence_count} sentences, {word_count} words",
                )
            )

    complex_questions: list[StructureFlag] = []
    for _, _, sent in sentences_by_char:
        sent_text = sent.text.strip()
        if not sent_text.endswith("?"):
            continue
        words = [t for t in sent if t.is_alpha]
        if len(words) < _COMPLEX_QUESTION_WORD_MIN:
            continue
        conj_count = sum(1 for t in words if t.text.lower() in _CONJUNCTIONS)
        if conj_count > _COMPLEX_QUESTION_CONJUNCTION_MIN:
            complex_questions.append(
                StructureFlag(
                    start=sent.start_char,
                    end=sent.end_char,
                    category="complex_question",
                    detail=f"{len(words)} words, {conj_count} conjunctions",
                )
            )

    return StructureResult(
        long_paragraphs=long_paragraphs,
        complex_questions=complex_questions,
        paragraph_count=len(paragraph_spans),
    )
