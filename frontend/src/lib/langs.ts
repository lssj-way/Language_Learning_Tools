import type { Lang } from "./types";

export const LANGS: Lang[] = ["en", "de", "it", "ja"];

export const LANG_LABEL: Record<Lang, string> = {
  en: "English",
  de: "Deutsch",
  it: "Italiano",
  ja: "日本語",
};

export const LANG_SHORT: Record<Lang, string> = { en: "EN", de: "DE", it: "IT", ja: "JA" };

/** Server TTS engines, from most to least natural */
export const ENGINE_LABEL: Record<string, string> = {
  piper: "Piper（自然）",
  "macos-say": "macOS 音声",
  "espeak-ng": "eSpeak（機械的）",
};
export const engineLabel = (id?: string | null) => (id ? (ENGINE_LABEL[id] ?? id) : "なし");

/** BCP-47 tags for browser speech synthesis */
export const LANG_BCP47: Record<Lang, string> = { en: "en-US", de: "de-DE", it: "it-IT", ja: "ja-JP" };

export const POS_JA: Record<string, string> = {
  NOUN: "名詞",
  PROPN: "固有名詞",
  VERB: "動詞",
  ADJ: "形容詞",
  ADV: "副詞",
  ADP: "前置詞・助詞",
  DET: "限定詞・冠詞",
  PRON: "代名詞",
  CCONJ: "接続詞",
  SCONJ: "従属接続詞",
  AUX: "助動詞",
  NUM: "数詞",
  PART: "小辞",
  INTJ: "感動詞",
  PHRASE: "句・成句",
  TERM: "専門用語",
  SYM: "記号",
  X: "その他",
};

export const SOURCE_TYPES: { value: string; label: string }[] = [
  { value: "text", label: "一般の文章" },
  { value: "paper", label: "研究論文" },
  { value: "news", label: "ニュース" },
  { value: "book", label: "書籍" },
  { value: "chat", label: "AIとの会話" },
  { value: "lyrics", label: "歌詞・オペラ" },
  { value: "other", label: "その他" },
];
