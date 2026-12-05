export type Lang = "en" | "de" | "it" | "ja";

export interface Token {
  id: number;
  surface: string;
  char_start: number;
  char_end: number;
  lemma: string | null;
  pos: string | null;
  kind: "word" | "number" | "punct" | "symbol" | "protected";
  features: Record<string, unknown>;
}

export interface Term {
  start: number;
  end: number;
  text: string;
  source: string;
  abbr?: string | null;
}

export interface TranslationOut {
  target_lang: Lang;
  text: string;
  provider: string;
  is_mock: boolean;
}

export interface Sentence {
  id: number;
  position: number;
  text: string;
  char_start: number;
  char_end: number;
  tokens: Token[];
  terms: Term[];
  translations: Partial<Record<Lang, TranslationOut>>;
}

export interface Paragraph {
  id: number;
  position: number;
  char_start: number;
  char_end: number;
  sentences: Sentence[];
}

export interface DocumentSummary {
  id: number;
  title: string;
  source: string | null;
  source_type: string;
  source_lang: Lang;
  lang_confidence: number;
  lang_manually_set: boolean;
  created_at: string;
  updated_at: string;
  sentence_count: number;
  preview: string;
  translated_langs: Lang[];
}

export interface DocumentDetail extends DocumentSummary {
  raw_text: string;
  split_lines: boolean;
  paragraphs: Paragraph[];
}

export interface Meanings {
  en: string;
  de: string;
  it: string;
  ja: string;
}

export interface WordAnalysis {
  surface: string;
  lemma: string;
  pos: string;
  is_multiword: boolean;
  context_meaning: string;
  meanings: Meanings;
  equivalents: Meanings;
  ipa: string | null;
  grammar: { name: string; value: string }[];
  examples: { text: string; translation: string }[];
  notes: string | null;
  do_not_translate: boolean;
}

export interface AnalysisEnvelope {
  analysis: WordAnalysis;
  provider: string;
  is_mock: boolean;
  cached: boolean;
  sources: Record<string, string>;
}

export interface SystemStatus {
  app: string;
  version: string;
  llm: {
    configured_kind: string;
    resolved_kind: string;
    translation_provider: string;
    analysis_provider: string;
    is_mock: boolean;
  };
  tts: {
    provider: string | null;
    can_generate_files: boolean;
    /** engine used by default for each language (piper / macos-say / espeak-ng) */
    engines?: Partial<Record<Lang, string | null>>;
    ffmpeg: boolean;
    formats: string[];
  };
  languages: Lang[];
  database: string;
}

export interface Voice {
  id: string;
  name: string;
  lang: Lang;
  gender?: string | null;
  engine?: string | null;
}

export interface VoicesResponse {
  provider: string | null;
  can_generate_files: boolean;
  voices: Partial<Record<Lang, Voice[]>>;
  default_engine?: Partial<Record<Lang, string | null>>;
}

export interface AudioAsset {
  id: number;
  text: string;
  lang: Lang;
  voice: string;
  speed: number;
  format: "mp3" | "wav";
  provider: string;
  size_bytes: number;
  duration_seconds: number | null;
  scope: string;
  created_at: string;
  url: string;
  cached: boolean;
}

export interface Occurrence {
  id: number;
  surface: string;
  context_text: string;
  source_label: string | null;
  document_id: number | null;
  segment_id: number | null;
  char_start: number | null;
  char_end: number | null;
  created_at: string;
}

export interface Learning {
  id: number;
  status: string;
  review_count: number;
  repetitions: number;
  ease_factor: number;
  interval_days: number;
  proficiency: number;
  last_reviewed_at: string | null;
  next_review_at: string;
}

export interface VocabItem {
  id: number;
  lang: Lang;
  lemma: string;
  pos: string;
  is_multiword: boolean;
  ipa: string | null;
  created_at: string;
  senses: { id: number; definition: string; glosses: Partial<Meanings>; provider: string; is_mock: boolean }[];
  occurrences: Occurrence[];
  learning: Learning | null;
}

export interface ReviewStats {
  total: number;
  due: number;
  new: number;
  reviewed_today: number;
  by_lang: Partial<Record<Lang, number>>;
}
