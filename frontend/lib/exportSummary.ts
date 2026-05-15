import type { AnalyzeResponse } from "./types";

export function buildSummaryText(
  text: string,
  data: AnalyzeResponse,
  excludedWords: string[],
): string {
  const lines: string[] = [];
  lines.push("SHeLL Health Literacy Editor: analysis summary");
  lines.push(new Date().toISOString());
  lines.push("");
  lines.push("Readability (SMOG)");
  lines.push(`  Grade reading score: ${data.readability.grade}`);
  lines.push(`  SMOG value: ${data.readability.smog}`);
  lines.push(`  Words: ${data.readability.word_count}`);
  lines.push(`  Sentences: ${data.readability.sentence_count}`);
  lines.push(
    `  Words with 3+ syllables: ${data.readability.polysyllable_count}`,
  );
  lines.push(`  Sentences over 20 words: ${data.readability.long_sentences.length}`);
  lines.push("  Target: Grade 8 or lower");
  lines.push("");
  lines.push("Complex language");
  lines.push(`  Complexity: ${data.complex_language.complexity_percent}% of words`);
  lines.push(`  Thesaurus matches: ${data.complex_language.thesaurus.length}`);
  lines.push(`  Uncommon words: ${data.complex_language.uncommon.length}`);
  lines.push(`  Acronyms: ${data.complex_language.acronyms.length}`);
  if (excludedWords.length) {
    lines.push(`  Excluded words: ${excludedWords.join(", ")}`);
  }
  lines.push("");
  lines.push("Passive voice");
  lines.push(`  Passive constructions: ${data.passive_voice.count}`);
  lines.push("");
  lines.push("Text structure");
  lines.push(`  Paragraphs: ${data.text_structure.paragraph_count}`);
  lines.push(`  Long paragraphs flagged: ${data.text_structure.long_paragraphs.length}`);
  lines.push(`  Complex questions flagged: ${data.text_structure.complex_questions.length}`);
  lines.push("");
  lines.push("Revised text");
  lines.push("---");
  lines.push(text);
  return lines.join("\n");
}

export function downloadFile(
  filename: string,
  content: string,
  mime = "text/plain;charset=utf-8",
) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
