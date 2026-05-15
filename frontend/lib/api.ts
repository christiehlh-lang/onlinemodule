import type { AnalyzeResponse } from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function analyzeText(
  text: string,
  excludedWords: string[],
  signal?: AbortSignal,
): Promise<AnalyzeResponse> {
  const res = await fetch(`${API_URL}/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, excluded_words: excludedWords }),
    signal,
  });
  if (!res.ok) throw new Error(`Analyze request failed: ${res.status}`);
  return res.json();
}

export type RewriteResponse = {
  original_text: string;
  rewritten_text: string;
  changes: { kind: string; detail: string }[];
  original_analysis: AnalyzeResponse;
  rewritten_analysis: AnalyzeResponse;
  llm_used: boolean;
  llm_notes: string[];
};

export async function rewriteText(
  text: string,
  excludedWords: string[],
  options: { targetGrade: number; useLlm: boolean },
  signal?: AbortSignal,
): Promise<RewriteResponse> {
  const res = await fetch(`${API_URL}/rewrite`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      text,
      excluded_words: excludedWords,
      target_grade: options.targetGrade,
      use_llm: options.useLlm,
    }),
    signal,
  });
  if (!res.ok) throw new Error(`Rewrite request failed: ${res.status}`);
  return res.json();
}

export type HealthResponse = { status: string; llm_available: boolean };

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_URL}/health`);
  if (!res.ok) throw new Error(`Health check failed: ${res.status}`);
  return res.json();
}
