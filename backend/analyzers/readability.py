"""SMOG readability assessment.

SMOG = 1.0430 * sqrt(30 * polysyllable_count / sentence_count) + 3.1291
A polysyllable is a word with three or more syllables.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pyphen

_DIC = pyphen.Pyphen(lang="en_US")


def count_syllables(word: str) -> int:
    cleaned = "".join(ch for ch in word if ch.isalpha())
    if not cleaned:
        return 0
    hyphenated = _DIC.inserted(cleaned.lower())
    return max(1, hyphenated.count("-") + 1)


@dataclass
class ReadabilityResult:
    smog: float
    grade: int
    sentence_count: int
    word_count: int
    polysyllable_count: int
    long_sentences: list[tuple[int, int]]
    polysyllabic_words: list[tuple[int, int]]


def assess(doc) -> ReadabilityResult:
    sentences = [s for s in doc.sents if any(t.is_alpha for t in s)]
    sentence_count = max(1, len(sentences))

    polysyllable_count = 0
    word_count = 0
    long_sentences: list[tuple[int, int]] = []
    polysyllabic_words: list[tuple[int, int]] = []

    for sent in sentences:
        words_in_sent = [t for t in sent if t.is_alpha]
        if len(words_in_sent) > 20:
            long_sentences.append((sent.start_char, sent.end_char))
        for token in words_in_sent:
            word_count += 1
            if count_syllables(token.text) >= 3:
                polysyllable_count += 1
                polysyllabic_words.append((token.idx, token.idx + len(token.text)))

    smog = 1.0430 * math.sqrt(30.0 * polysyllable_count / sentence_count) + 3.1291
    grade = max(1, round(smog))

    return ReadabilityResult(
        smog=round(smog, 1),
        grade=grade,
        sentence_count=sentence_count,
        word_count=word_count,
        polysyllable_count=polysyllable_count,
        long_sentences=long_sentences,
        polysyllabic_words=polysyllabic_words,
    )
