"""Complex language assessment: thesaurus entries, uncommon words, and acronyms."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data"

with (_DATA / "thesaurus.json").open(encoding="utf-8") as f:
    _THES = json.load(f)["entries"]

with (_DATA / "common_words.txt").open(encoding="utf-8") as f:
    _COMMON = {w.strip().lower() for w in f if w.strip()}

_ACRONYM_RE = re.compile(r"\b(?:[A-Z]\.){2,}|\b[A-Z][A-Za-z]*[A-Z][A-Za-z]*\b")

_NER_KEEP = {"PERSON", "ORG", "GPE", "LOC", "NORP", "FAC", "PRODUCT", "EVENT", "WORK_OF_ART", "LAW", "LANGUAGE", "DATE", "TIME"}


@dataclass
class Flag:
    start: int
    end: int
    category: str
    word: str
    suggestions: list[str] = field(default_factory=list)


@dataclass
class ComplexLanguageResult:
    thesaurus: list[Flag]
    uncommon: list[Flag]
    acronyms: list[Flag]
    word_count: int
    flagged_count: int
    complexity_percent: float


def _strip_token(text: str) -> str:
    return "".join(ch for ch in text if ch.isalpha() or ch == "-")


def assess(doc, text: str, excluded: set[str] | None = None) -> ComplexLanguageResult:
    excluded = {w.lower() for w in (excluded or set())}

    thesaurus_flags: list[Flag] = []
    uncommon_flags: list[Flag] = []
    seen_spans: set[tuple[int, int]] = set()

    ner_chars: set[int] = set()
    for ent in doc.ents:
        if ent.label_ in _NER_KEEP:
            for i in range(ent.start_char, ent.end_char):
                ner_chars.add(i)

    multi_word_keys = [k for k in _THES if " " in k]
    for key in multi_word_keys:
        for match in re.finditer(rf"\b{re.escape(key)}\b", text, flags=re.IGNORECASE):
            span = (match.start(), match.end())
            if span in seen_spans:
                continue
            seen_spans.add(span)
            thesaurus_flags.append(
                Flag(
                    start=span[0],
                    end=span[1],
                    category="thesaurus",
                    word=match.group(0),
                    suggestions=_THES[key],
                )
            )

    word_count = 0
    for token in doc:
        if not token.is_alpha:
            continue
        word_count += 1
        word = _strip_token(token.text).lower()
        if not word or word in excluded:
            continue

        span = (token.idx, token.idx + len(token.text))
        if span in seen_spans:
            continue
        if token.idx in ner_chars:
            continue

        if word in _THES:
            seen_spans.add(span)
            thesaurus_flags.append(
                Flag(
                    start=span[0],
                    end=span[1],
                    category="thesaurus",
                    word=token.text,
                    suggestions=_THES[word],
                )
            )
            continue

        lemma = token.lemma_.lower()
        if word not in _COMMON and lemma not in _COMMON:
            seen_spans.add(span)
            uncommon_flags.append(
                Flag(
                    start=span[0],
                    end=span[1],
                    category="uncommon",
                    word=token.text,
                )
            )

    acronym_flags: list[Flag] = []
    for match in _ACRONYM_RE.finditer(text):
        token_text = match.group(0)
        if token_text.lower() in excluded:
            continue
        span = (match.start(), match.end())
        if any(span[0] < e and span[1] > s for s, e in seen_spans):
            continue
        seen_spans.add(span)
        acronym_flags.append(
            Flag(
                start=span[0],
                end=span[1],
                category="acronym",
                word=token_text,
            )
        )

    flagged = len(thesaurus_flags) + len(uncommon_flags) + len(acronym_flags)
    pct = round(100 * flagged / word_count, 1) if word_count else 0.0

    return ComplexLanguageResult(
        thesaurus=thesaurus_flags,
        uncommon=uncommon_flags,
        acronyms=acronym_flags,
        word_count=word_count,
        flagged_count=flagged,
        complexity_percent=pct,
    )
