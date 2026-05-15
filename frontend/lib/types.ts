export type Flag = {
  start: number;
  end: number;
  category: string;
  word?: string;
  suggestions?: string[];
  text?: string;
  detail?: string;
};

export type AnalyzeResponse = {
  readability: {
    smog: number;
    grade: number;
    sentence_count: number;
    word_count: number;
    polysyllable_count: number;
    long_sentences: [number, number][];
    polysyllabic_words: [number, number][];
  };
  complex_language: {
    thesaurus: Flag[];
    uncommon: Flag[];
    acronyms: Flag[];
    word_count: number;
    flagged_count: number;
    complexity_percent: number;
  };
  passive_voice: {
    flags: Flag[];
    count: number;
    sentence_count: number;
  };
  text_structure: {
    long_paragraphs: Flag[];
    complex_questions: Flag[];
    paragraph_count: number;
  };
};

export type AssessmentKey =
  | "complex_language"
  | "passive_voice"
  | "readability"
  | "text_structure";

export type HighlightSpan = {
  start: number;
  end: number;
  className: string;
  label: string;
  priority: number;
  tooltip?: string;
};
