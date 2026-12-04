import type { Sentence, Term, Token } from "./types";

/** A selection is an absolute character range inside one sentence. */
export interface Selection {
  sentenceId: number;
  start: number;
  end: number;
  text: string;
  tokenIds: number[];
}

export const isSelectable = (t: Token) => t.kind !== "punct";

/** Term (multi-word concept) covering a token, if any. */
export function termAt(sentence: Sentence, token: Token): Term | undefined {
  return sentence.terms.find((term) => token.char_start >= term.start && token.char_end <= term.end);
}

function build(sentence: Sentence, start: number, end: number): Selection {
  const tokenIds = sentence.tokens
    .filter((t) => t.char_start >= start && t.char_end <= end && isSelectable(t))
    .map((t) => t.id);
  const offset = sentence.char_start;
  return { sentenceId: sentence.id, start, end, text: sentence.text.slice(start - offset, end - offset), tokenIds };
}

/**
 * Compute the new selection after a tap/click on `token`.
 * - Default: select the token, or the whole technical term if the token is part of one.
 * - `extend` (phrase mode / Shift-click): extend the current selection within the same sentence.
 * - Tapping the only selected token again clears the selection.
 */
export function nextSelection(
  current: Selection | null,
  sentence: Sentence,
  token: Token,
  opts: { extend?: boolean; preferTerm?: boolean } = {},
): Selection | null {
  if (!isSelectable(token)) return current;
  const { extend = false, preferTerm = true } = opts;

  if (extend && current && current.sentenceId === sentence.id) {
    const start = Math.min(current.start, token.char_start);
    const end = Math.max(current.end, token.char_end);
    return build(sentence, start, end);
  }

  if (current && current.sentenceId === sentence.id && current.start === token.char_start && current.end === token.char_end) {
    return null;
  }

  const term = preferTerm ? termAt(sentence, token) : undefined;
  if (term && !(current && current.start === term.start && current.end === term.end)) {
    return build(sentence, term.start, term.end);
  }
  return build(sentence, token.char_start, token.char_end);
}

/** Simple client-side word splitting for translated text (no stored tokens). */
export function splitWords(text: string): { text: string; start: number; end: number; word: boolean }[] {
  const out: { text: string; start: number; end: number; word: boolean }[] = [];
  const isCJK = /[぀-ヿ一-鿿]/.test(text);
  const re = isCJK ? /[一-鿿]+[぀-ゟ]*|[゠-ヿ]+|[぀-ゟ]+|[A-Za-z0-9]+|\s+|./gu : /[\p{L}\p{M}'’-]+|\s+|[^\s\p{L}]+/gu;
  for (const m of text.matchAll(re)) {
    const s = m.index ?? 0;
    out.push({ text: m[0], start: s, end: s + m[0].length, word: /[\p{L}]/u.test(m[0]) });
  }
  return out;
}
