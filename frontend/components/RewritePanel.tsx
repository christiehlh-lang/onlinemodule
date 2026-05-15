"use client";

import { useState } from "react";
import type { RewriteResponse } from "@/lib/api";
import { rewriteText } from "@/lib/api";

type Props = {
  text: string;
  excludedWords: string[];
  llmAvailable: boolean;
  onApply: (newText: string) => void;
};

export default function RewritePanel({
  text,
  excludedWords,
  llmAvailable,
  onApply,
}: Props) {
  const [result, setResult] = useState<RewriteResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [useLlm, setUseLlm] = useState(false);
  const [targetGrade, setTargetGrade] = useState(8);

  async function onRewrite() {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await rewriteText(text, excludedWords, {
        targetGrade,
        useLlm: useLlm && llmAvailable,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rewrite failed");
    } finally {
      setLoading(false);
    }
  }

  function onApplyClick() {
    if (!result) return;
    onApply(result.rewritten_text);
    setResult(null);
  }

  const originalGrade = result?.original_analysis.readability.grade;
  const rewrittenGrade = result?.rewritten_analysis.readability.grade;
  const metTarget =
    rewrittenGrade !== undefined && rewrittenGrade <= targetGrade;

  return (
    <section className="rewrite-pane" aria-labelledby="rewrite-heading">
      <h2 id="rewrite-heading">Suggested rewrite</h2>
      <p className="target">
        Generates a simpler version of your text. The rule-based rewriter swaps
        complex words for plain-language alternatives and breaks up long
        paragraphs. The AI polish (when enabled) reworks sentences and grammar
        to reach the target grade.
      </p>

      <div className="rewrite-controls">
        <label className="rewrite-control">
          <span>Target grade</span>
          <select
            value={targetGrade}
            onChange={(e) => setTargetGrade(Number(e.target.value))}
            disabled={loading}
          >
            {[5, 6, 7, 8, 9, 10].map((g) => (
              <option key={g} value={g}>
                Grade {g}
              </option>
            ))}
          </select>
        </label>

        <label
          className="rewrite-control"
          title={
            llmAvailable
              ? "Uses the Claude API to polish the rewrite"
              : "Set ANTHROPIC_API_KEY in the backend to enable"
          }
        >
          <input
            type="checkbox"
            checked={useLlm && llmAvailable}
            disabled={!llmAvailable || loading}
            onChange={(e) => setUseLlm(e.target.checked)}
          />
          <span>
            Polish with AI{" "}
            {llmAvailable ? "" : "(set ANTHROPIC_API_KEY to enable)"}
          </span>
        </label>

        <button
          type="button"
          className="primary"
          onClick={onRewrite}
          disabled={loading || !text.trim()}
        >
          {loading ? "Rewriting..." : "Suggest a rewrite"}
        </button>
      </div>

      {error && (
        <p role="alert" className="status-line" style={{ color: "#8a1f1f" }}>
          {error}
        </p>
      )}

      {result && (
        <div className="rewrite-result">
          <div className="rewrite-stats" aria-live="polite">
            <span>
              Grade: <strong>{originalGrade}</strong> to{" "}
              <strong style={{ color: metTarget ? "#1f6b1a" : "#8a1f1f" }}>
                {rewrittenGrade}
              </strong>{" "}
              (target {targetGrade})
            </span>
            {result.llm_used && <span>AI polish applied</span>}
            {!metTarget && (
              <span style={{ color: "#8a1f1f" }}>
                Target not reached. Consider further manual edits.
              </span>
            )}
          </div>

          <div className="rewrite-compare">
            <div>
              <h3>Original</h3>
              <pre className="rewrite-text">{result.original_text}</pre>
            </div>
            <div>
              <h3>Rewrite</h3>
              <pre className="rewrite-text rewrite-text-new">
                {result.rewritten_text}
              </pre>
            </div>
          </div>

          {result.changes.length > 0 && (
            <details className="rewrite-changes">
              <summary>{result.changes.length} change(s) made</summary>
              <ul>
                {result.changes.map((c, i) => (
                  <li key={i}>
                    <strong>{c.kind}:</strong> {c.detail}
                  </li>
                ))}
              </ul>
            </details>
          )}

          {result.llm_notes.length > 0 && (
            <details className="rewrite-changes">
              <summary>AI iteration notes</summary>
              <ul>
                {result.llm_notes.map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
            </details>
          )}

          <div className="rewrite-actions">
            <button type="button" className="primary" onClick={onApplyClick}>
              Apply rewrite
            </button>
            <button
              type="button"
              className="secondary"
              onClick={() => setResult(null)}
            >
              Discard
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
