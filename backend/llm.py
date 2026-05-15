"""Optional LLM polish for health information rewrites.

Uses the Anthropic API to rewrite text aiming for a target grade reading level.
The system prompt is marked for caching so repeated polishes are cheaper.

If ANTHROPIC_API_KEY is not set, is_available() returns False and the API
endpoint returns a 503-style error rather than failing the request.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")
_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
_MAX_ITERATIONS = int(os.environ.get("LLM_MAX_ITERATIONS", "3"))

_SYSTEM_PROMPT = """You are a health literacy editor. You rewrite consumer-facing health information so it is easier to understand for people with limited health literacy.

Follow these rules, in order of priority:
1. Keep all medical facts. Do not add or remove clinical information. Do not invent numbers, dosages, or risks.
2. Aim for a grade 8 or lower reading level using the SMOG formula. SMOG counts words with three or more syllables. Use shorter words where you can.
3. Use plain language. Replace medical jargon with everyday words. Examples: "hypertension" becomes "high blood pressure", "physician" becomes "doctor", "adverse effect" becomes "side effect".
4. Use active voice. Say who does what. For example, "the doctor will order a blood test" rather than "a blood test will be ordered".
5. Use short sentences. Aim for 20 words or fewer.
6. Use short paragraphs. Aim for 3 sentences or fewer per paragraph.
7. Spell out acronyms the first time they appear.
8. Keep the original tone and intent. Do not add advice that was not in the original.

Return only the rewritten text. Do not include commentary, headings, or explanations unless the original text had them."""


@dataclass
class LLMResult:
    text: str
    iterations: int
    model: str
    notes: list[str]


def is_available() -> bool:
    return bool(_API_KEY)


def polish(
    text: str,
    target_grade: int,
    current_grade: int,
    assessment_summary: dict[str, Any],
    grade_for: "callable[[str], int]",
) -> LLMResult:
    if not is_available():
        raise RuntimeError("ANTHROPIC_API_KEY is not set")

    import anthropic

    client = anthropic.Anthropic(api_key=_API_KEY)

    notes: list[str] = []
    current_text = text
    grade = current_grade

    for iteration in range(1, _MAX_ITERATIONS + 1):
        user_message = _build_user_message(
            current_text, target_grade, grade, assessment_summary, iteration
        )

        response = client.messages.create(
            model=_MODEL,
            max_tokens=2048,
            system=[
                {
                    "type": "text",
                    "text": _SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_message}],
        )

        rewritten = "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        ).strip()
        if not rewritten:
            notes.append(f"Iteration {iteration}: empty response, stopping")
            break

        current_text = rewritten
        grade = grade_for(current_text)
        notes.append(f"Iteration {iteration}: grade {grade}")
        if grade <= target_grade:
            break

    return LLMResult(
        text=current_text,
        iterations=iteration,
        model=_MODEL,
        notes=notes,
    )


def _build_user_message(
    text: str,
    target_grade: int,
    current_grade: int,
    assessment: dict[str, Any],
    iteration: int,
) -> str:
    cl = assessment.get("complex_language", {})
    pv = assessment.get("passive_voice", {})

    flagged_words = []
    for entry in cl.get("thesaurus", [])[:20]:
        suggestions = entry.get("suggestions") or []
        if suggestions:
            flagged_words.append(f"  - {entry['word']} -> {suggestions[0]}")

    sections = [
        f"Current grade reading level: {current_grade}.",
        f"Target grade reading level: {target_grade} or lower.",
    ]
    if flagged_words:
        sections.append("Plain-language alternatives detected:")
        sections.extend(flagged_words)
    if pv.get("count", 0) > 0:
        sections.append(f"Passive voice constructions: {pv['count']}. Convert to active where possible.")
    if iteration > 1:
        sections.append(
            "The previous rewrite did not reach the target grade. Try shorter words and shorter sentences."
        )

    sections.append("Rewrite this text:")
    sections.append("---")
    sections.append(text)

    return "\n".join(sections)
