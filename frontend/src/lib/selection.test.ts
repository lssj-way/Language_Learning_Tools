import { describe, expect, it } from "vitest";
import { nextSelection, splitWords } from "./selection";
import type { Sentence, Token } from "./types";

const text = "The Knudsen number is small.";
const words = ["The", "Knudsen", "number", "is", "small"];
let pos = 0;
const tokens: Token[] = words.map((w, i) => {
  const start = text.indexOf(w, pos);
  pos = start + w.length;
  return { id: i + 1, surface: w, char_start: 100 + start, char_end: 100 + start + w.length, lemma: w, pos: null, kind: "word", features: {} };
});
tokens.push({ id: 99, surface: ".", char_start: 127, char_end: 128, lemma: null, pos: "PUNCT", kind: "punct", features: {} });

const sentence: Sentence = {
  id: 7,
  position: 0,
  text,
  char_start: 100,
  char_end: 128,
  tokens,
  terms: [{ start: 104, end: 118, text: "Knudsen number", source: "glossary" }],
  translations: {},
};

describe("nextSelection", () => {
  it("selects a single word", () => {
    const s = nextSelection(null, sentence, tokens[3]);
    expect(s?.text).toBe("is");
    expect(s?.start).toBe(119);
  });

  it("selects the whole technical term when tapping part of it", () => {
    const s = nextSelection(null, sentence, tokens[1]);
    expect(s?.text).toBe("Knudsen number");
    expect(s?.tokenIds).toEqual([2, 3]);
  });

  it("second tap on a term narrows to the single word", () => {
    const first = nextSelection(null, sentence, tokens[2]);
    const second = nextSelection(first, sentence, tokens[2]);
    expect(second?.text).toBe("number");
  });

  it("extends to a phrase in phrase mode", () => {
    const a = nextSelection(null, sentence, tokens[3]);
    const b = nextSelection(a, sentence, tokens[4], { extend: true });
    expect(b?.text).toBe("is small");
  });

  it("toggles off when tapping the selected single word", () => {
    const a = nextSelection(null, sentence, tokens[0]);
    expect(nextSelection(a, sentence, tokens[0])).toBeNull();
  });

  it("ignores punctuation", () => {
    const a = nextSelection(null, sentence, tokens[0]);
    expect(nextSelection(a, sentence, tokens[5])).toBe(a);
  });
});

describe("splitWords", () => {
  it("splits latin text with offsets", () => {
    const w = splitWords("L'amore è bello.").filter((x) => x.word);
    expect(w.map((x) => x.text)).toEqual(["L'amore", "è", "bello"]);
  });
  it("splits Japanese text into chunks", () => {
    const w = splitWords("東京で学ぶ").filter((x) => x.word);
    expect(w.length).toBeGreaterThan(1);
    expect(w.map((x) => x.text).join("")).toBe("東京で学ぶ");
  });
});
