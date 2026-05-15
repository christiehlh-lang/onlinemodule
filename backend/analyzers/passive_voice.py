"""Passive voice detection using spaCy dependency parse.

Flags spans where an auxiliary form of 'to be' (auxpass) precedes a past
participle whose dependency relation is nsubjpass or whose tag is VBN with
an auxpass child.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PassiveFlag:
    start: int
    end: int
    text: str


@dataclass
class PassiveResult:
    flags: list[PassiveFlag]
    count: int
    sentence_count: int


def assess(doc) -> PassiveResult:
    flags: list[PassiveFlag] = []
    sentence_count = 0

    seen: set[tuple[int, int]] = set()
    for sent in doc.sents:
        if not any(t.is_alpha for t in sent):
            continue
        sentence_count += 1
        for token in sent:
            if token.dep_ != "auxpass":
                continue
            head = token.head
            start = min(token.idx, head.idx)
            end = max(token.idx + len(token.text), head.idx + len(head.text))
            key = (start, end)
            if key in seen:
                continue
            seen.add(key)
            flags.append(PassiveFlag(start=start, end=end, text=doc.text[start:end]))

    return PassiveResult(flags=flags, count=len(flags), sentence_count=sentence_count)
