"""Rule-based rewriter.

Applies a small set of deterministic transformations to reduce text complexity:
- thesaurus swaps (first suggestion wins, capitalisation preserved)
- paragraph splitting for paragraphs longer than 8 sentences

The rewriter is intentionally conservative. It does not rephrase ideas or
restructure logic. It returns the rewritten text plus a list of the changes
it made so the user can see what happened.

For harder structural changes (passive to active, sentence splitting that
preserves meaning, restructuring), the LLM polish path is the right tool.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data"
with (_DATA / "thesaurus.json").open(encoding="utf-8") as f:
    _THES = json.load(f)["entries"]

_LONG_PARAGRAPH_SENTENCES = 8
_PARAGRAPH_CHUNK = 3


@dataclass
class Change:
    kind: str
    detail: str


@dataclass
class RewriteResult:
    text: str
    changes: list[Change] = field(default_factory=list)


def _match_case(original: str, replacement: str) -> str:
    if original.isupper():
        return replacement.upper()
    if original[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


def _apply_thesaurus(text: str, changes: list[Change]) -> str:
    keys = sorted(_THES.keys(), key=len, reverse=True)
    out = text
    for key in keys:
        suggestion = _THES[key][0]
        pattern = re.compile(rf"\b{re.escape(key)}\b", flags=re.IGNORECASE)

        def replace(match: re.Match[str]) -> str:
            original = match.group(0)
            replacement = _match_case(original, suggestion)
            if replacement.lower() == original.lower():
                return original
            changes.append(
                Change(kind="thesaurus", detail=f"{original} -> {replacement}")
            )
            return replacement

        out = pattern.sub(replace, out)
    return out


def _split_long_paragraphs(text: str, doc, changes: list[Change]) -> str:
    paragraphs = re.split(r"(\n\s*\n)", text)
    parts: list[str] = []
    cursor = 0
    for chunk in paragraphs:
        if not chunk:
            continue
        if chunk.strip() == "":
            parts.append(chunk)
            cursor += len(chunk)
            continue
        para_start = cursor
        para_end = cursor + len(chunk)
        cursor = para_end
        sents_in_para = [
            s for s in doc.sents
            if any(t.is_alpha for t in s)
            and s.start_char >= para_start
            and s.end_char <= para_end
        ]
        if len(sents_in_para) <= _LONG_PARAGRAPH_SENTENCES:
            parts.append(chunk)
            continue
        groups: list[str] = []
        for i in range(0, len(sents_in_para), _PARAGRAPH_CHUNK):
            group = sents_in_para[i : i + _PARAGRAPH_CHUNK]
            group_text = doc.text[group[0].start_char : group[-1].end_char].strip()
            groups.append(group_text)
        parts.append("\n\n".join(groups))
        changes.append(
            Change(
                kind="split_paragraph",
                detail=f"{len(sents_in_para)} sentences -> {len(groups)} paragraphs",
            )
        )
    return "".join(parts)


def rewrite(doc, text: str) -> RewriteResult:
    changes: list[Change] = []
    out = _split_long_paragraphs(text, doc, changes)
    out = _apply_thesaurus(out, changes)
    return RewriteResult(text=out, changes=changes)
