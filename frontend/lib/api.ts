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
  if (!res.ok) {
    throw new Error(`Analyze request failed: ${res.status}`);
  }
  return res.json();
}
