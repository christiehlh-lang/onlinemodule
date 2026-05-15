import type { AnalyzeResponse, AssessmentKey, HighlightSpan } from "./types";

export type ActiveAssessments = Record<AssessmentKey, boolean>;

const PRIORITY: Record<string, number> = {
  thesaurus: 5,
  uncommon: 5,
  acronym: 5,
  passive: 4,
  readability_polysyllable: 3,
  long_sentence: 3,
  long_paragraph: 2,
  complex_question: 2,
};

export function buildHighlights(
  data: AnalyzeResponse,
  active: ActiveAssessments,
): HighlightSpan[] {
  const spans: HighlightSpan[] = [];

  if (active.complex_language) {
    for (const f of data.complex_language.thesaurus) {
      spans.push({
        start: f.start,
        end: f.end,
        className: "hl-thesaurus",
        label: "Complex word",
        priority: PRIORITY.thesaurus,
        tooltip: f.suggestions?.length
          ? `Try: ${f.suggestions.join(", ")}`
          : undefined,
      });
    }
    for (const f of data.complex_language.uncommon) {
      spans.push({
        start: f.start,
        end: f.end,
        className: "hl-uncommon",
        label: "Uncommon word",
        priority: PRIORITY.uncommon,
      });
    }
    for (const f of data.complex_language.acronyms) {
      spans.push({
        start: f.start,
        end: f.end,
        className: "hl-acronym",
        label: "Acronym",
        priority: PRIORITY.acronym,
        tooltip: "Spell out acronyms the first time they appear.",
      });
    }
  }

  if (active.passive_voice) {
    for (const f of data.passive_voice.flags) {
      spans.push({
        start: f.start,
        end: f.end,
        className: "hl-passive",
        label: "Passive voice",
        priority: PRIORITY.passive,
        tooltip: "Try active voice: who does the action?",
      });
    }
  }

  if (active.readability) {
    for (const [s, e] of data.readability.polysyllabic_words) {
      spans.push({
        start: s,
        end: e,
        className: "hl-readability",
        label: "Long word (3+ syllables)",
        priority: PRIORITY.readability_polysyllable,
      });
    }
    for (const [s, e] of data.readability.long_sentences) {
      spans.push({
        start: s,
        end: e,
        className: "hl-long-sentence",
        label: "Long sentence (>20 words)",
        priority: PRIORITY.long_sentence,
      });
    }
  }

  if (active.text_structure) {
    for (const f of data.text_structure.long_paragraphs) {
      spans.push({
        start: f.start,
        end: f.end,
        className: "hl-structure",
        label: "Long paragraph",
        priority: PRIORITY.long_paragraph,
        tooltip: f.detail,
      });
    }
    for (const f of data.text_structure.complex_questions) {
      spans.push({
        start: f.start,
        end: f.end,
        className: "hl-structure",
        label: "Complex question",
        priority: PRIORITY.complex_question,
        tooltip: f.detail,
      });
    }
  }

  return spans.sort((a, b) => a.start - b.start || b.priority - a.priority);
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function renderHighlightedHtml(
  text: string,
  spans: HighlightSpan[],
): string {
  if (!spans.length) return escapeHtml(text) + "\n";

  const events: { pos: number; type: "open" | "close"; span: HighlightSpan }[] = [];
  for (const s of spans) {
    if (s.end <= s.start) continue;
    events.push({ pos: s.start, type: "open", span: s });
    events.push({ pos: s.end, type: "close", span: s });
  }
  events.sort((a, b) => {
    if (a.pos !== b.pos) return a.pos - b.pos;
    if (a.type !== b.type) return a.type === "close" ? -1 : 1;
    if (a.type === "open") return b.span.priority - a.span.priority;
    return a.span.priority - b.span.priority;
  });

  const open: HighlightSpan[] = [];
  const parts: string[] = [];
  let cursor = 0;

  const writeSegment = (from: number, to: number) => {
    if (from >= to) return;
    const segment = escapeHtml(text.slice(from, to));
    if (open.length === 0) {
      parts.push(segment);
      return;
    }
    const top = open.reduce((a, b) => (b.priority > a.priority ? b : a));
    const tooltip = top.tooltip ? ` title="${escapeHtml(top.tooltip)}"` : "";
    parts.push(
      `<mark class="hl ${top.className}" data-label="${escapeHtml(top.label)}"${tooltip}>${segment}</mark>`,
    );
  };

  for (const ev of events) {
    writeSegment(cursor, ev.pos);
    cursor = ev.pos;
    if (ev.type === "open") {
      open.push(ev.span);
    } else {
      const idx = open.lastIndexOf(ev.span);
      if (idx >= 0) open.splice(idx, 1);
    }
  }
  writeSegment(cursor, text.length);
  return parts.join("") + "\n";
}
