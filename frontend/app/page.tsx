"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { analyzeText, fetchHealth } from "@/lib/api";
import RewritePanel from "@/components/RewritePanel";
import {
  ActiveAssessments,
  buildHighlights,
  renderHighlightedHtml,
} from "@/lib/highlights";
import type { AnalyzeResponse, AssessmentKey } from "@/lib/types";
import { buildSummaryText, downloadFile } from "@/lib/exportSummary";

const SAMPLE_TEXT = `Hypertension is a chronic condition. Patients with persistent elevated blood pressure should be evaluated by a physician.

The medication was prescribed by the cardiologist after a comprehensive cardiovascular assessment that included an electrocardiogram and laboratory tests.

Adverse effects may include nausea, lethargy, and palpitations. Discontinue use and notify your physician if symptoms persist.`;

const ASSESSMENT_LABELS: Record<AssessmentKey, string> = {
  complex_language: "Complex language",
  passive_voice: "Passive voice",
  readability: "Readability",
  text_structure: "Text structure",
};

const LEGEND: { className: string; label: string }[] = [
  { className: "hl-thesaurus", label: "Thesaurus match (hover for simpler word)" },
  { className: "hl-uncommon", label: "Uncommon word" },
  { className: "hl-acronym", label: "Acronym" },
  { className: "hl-passive", label: "Passive voice" },
  { className: "hl-readability", label: "Word with 3+ syllables" },
  { className: "hl-long-sentence", label: "Long sentence (over 20 words)" },
  { className: "hl-structure", label: "Long paragraph or complex question" },
];

export default function Page() {
  const [text, setText] = useState(SAMPLE_TEXT);
  const [excludedRaw, setExcludedRaw] = useState("");
  const [data, setData] = useState<AnalyzeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [active, setActive] = useState<ActiveAssessments>({
    complex_language: true,
    passive_voice: true,
    readability: true,
    text_structure: false,
  });
  const [llmAvailable, setLlmAvailable] = useState(false);

  useEffect(() => {
    fetchHealth()
      .then((h) => setLlmAvailable(h.llm_available))
      .catch(() => setLlmAvailable(false));
  }, []);

  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const highlightsRef = useRef<HTMLDivElement>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const excludedWords = useMemo(
    () =>
      excludedRaw
        .split(/[,\s]+/)
        .map((w) => w.trim())
        .filter(Boolean)
        .slice(0, 5),
    [excludedRaw],
  );

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      if (abortRef.current) abortRef.current.abort();
      const controller = new AbortController();
      abortRef.current = controller;
      setLoading(true);
      analyzeText(text, excludedWords, controller.signal)
        .then((res) => {
          setData(res);
          setError(null);
        })
        .catch((err) => {
          if (err.name === "AbortError") return;
          setError(err.message || "Unable to reach the analyzer service");
        })
        .finally(() => setLoading(false));
    }, 450);
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, [text, excludedWords]);

  const spans = useMemo(
    () => (data ? buildHighlights(data, active) : []),
    [data, active],
  );

  const highlightedHtml = useMemo(
    () => renderHighlightedHtml(text, spans),
    [text, spans],
  );

  function syncScroll() {
    if (!textareaRef.current || !highlightsRef.current) return;
    highlightsRef.current.scrollTop = textareaRef.current.scrollTop;
    highlightsRef.current.scrollLeft = textareaRef.current.scrollLeft;
  }

  function toggle(key: AssessmentKey) {
    setActive((a) => ({ ...a, [key]: !a[key] }));
  }

  function onExportText() {
    downloadFile("health-literacy-editor-text.txt", text);
  }

  function onExportSummary() {
    if (!data) return;
    downloadFile(
      "health-literacy-editor-summary.txt",
      buildSummaryText(text, data, excludedWords),
    );
  }

  const grade = data?.readability.grade;
  const gradeColor =
    grade === undefined ? "var(--color-muted)" : grade <= 8 ? "#1f6b1a" : "#8a1f1f";

  return (
    <>
      <header className="app-header">
        <h1>Health Literacy Editor</h1>
        <p>
          Paste health information below to get real-time feedback on readability,
          complex words, passive voice, and text structure.
        </p>
      </header>
      <main id="main" className="app-grid">
        <section className="editor-pane" aria-labelledby="editor-heading">
          <h2 id="editor-heading" className="sr-only">
            Editor
          </h2>
          <div className="editor-toolbar" role="group" aria-label="Highlight toggles">
            {(Object.keys(ASSESSMENT_LABELS) as AssessmentKey[]).map((k) => (
              <button
                key={k}
                type="button"
                aria-pressed={active[k]}
                onClick={() => toggle(k)}
              >
                {ASSESSMENT_LABELS[k]}
              </button>
            ))}
          </div>
          <div className="editor-area">
            <div
              className="editor-highlights"
              aria-hidden="true"
              ref={highlightsRef}
              dangerouslySetInnerHTML={{ __html: highlightedHtml }}
            />
            <textarea
              ref={textareaRef}
              className="editor-text"
              value={text}
              onChange={(e) => setText(e.target.value)}
              onScroll={syncScroll}
              aria-label="Health information text"
              spellCheck
            />
          </div>
          <p className="status-line" aria-live="polite">
            {loading
              ? "Analyzing..."
              : error
                ? `Error: ${error}`
                : data
                  ? `${data.readability.word_count} words, ${data.readability.sentence_count} sentences`
                  : "Type or paste text to begin."}
          </p>
          <div className="export-buttons">
            <button type="button" onClick={onExportText}>
              Download text
            </button>
            <button
              type="button"
              className="secondary"
              onClick={onExportSummary}
              disabled={!data}
            >
              Download summary
            </button>
          </div>

          <RewritePanel
            text={text}
            excludedWords={excludedWords}
            llmAvailable={llmAvailable}
            onApply={(t) => setText(t)}
          />
        </section>

        <aside className="assessment-pane" aria-label="Assessment results">
          <h2>Scores</h2>

          <div className="score-block">
            <h3>
              <span>Readability (Grade)</span>
              <span className="score-value" style={{ color: gradeColor }}>
                {grade ?? "-"}
              </span>
            </h3>
            <p className="target">
              Target: Grade 8 or lower (SMOG, with assumed full comprehension).
            </p>
          </div>

          <div className="score-block">
            <h3>
              <span>Complex language</span>
              <span className="score-value">
                {data ? `${data.complex_language.complexity_percent}%` : "-"}
              </span>
            </h3>
            <p className="target">
              Share of words flagged as thesaurus match, uncommon, or acronym.
            </p>
            <label htmlFor="excluded">
              <span style={{ fontSize: "0.85rem" }}>
                Exclude up to 5 words (comma or space separated):
              </span>
            </label>
            <input
              id="excluded"
              type="text"
              className="excluded-input"
              value={excludedRaw}
              onChange={(e) => setExcludedRaw(e.target.value)}
              placeholder="for example: diabetes, asthma"
              aria-describedby="excluded-help"
            />
            <p id="excluded-help" className="target">
              Use sparingly. Only exclude words your readers will know well.
            </p>
          </div>

          <div className="score-block">
            <h3>
              <span>Passive voice</span>
              <span className="score-value">
                {data ? data.passive_voice.count : "-"}
              </span>
            </h3>
            <p className="target">
              Active voice is clearer. Try to make the actor the subject of each
              sentence.
            </p>
          </div>

          <div className="score-block">
            <h3>
              <span>Text structure</span>
              <span className="score-value">
                {data
                  ? data.text_structure.long_paragraphs.length +
                    data.text_structure.complex_questions.length
                  : "-"}
              </span>
            </h3>
            <p className="target">
              Long paragraphs (over 8 sentences or 150 words) and complex
              questions.
            </p>
          </div>

          <h2>Legend</h2>
          <ul style={{ paddingLeft: 0, listStyle: "none", margin: 0 }}>
            {LEGEND.map((l) => (
              <li
                key={l.className}
                style={{ fontSize: "0.9rem", marginBottom: 4 }}
              >
                <span
                  className={`legend-swatch ${l.className}`}
                  aria-hidden="true"
                />
                {l.label}
              </li>
            ))}
          </ul>
        </aside>
      </main>
    </>
  );
}
