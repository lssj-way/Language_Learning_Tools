"""Paragraph and sentence segmentation with absolute character offsets."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    text: str


_PARA_SPLIT = re.compile(r"\n[ \t]*\n+")

# Abbreviations that end with a period but do not end a sentence.
_ABBREVIATIONS = {
    "en": {"e.g", "i.e", "etc", "vs", "cf", "fig", "figs", "eq", "eqs", "ref", "refs", "dr", "mr",
           "mrs", "ms", "prof", "no", "vol", "pp", "al", "approx", "sec", "ch", "st", "jr", "sr"},
    "de": {"z.b", "bzw", "usw", "vgl", "ca", "d.h", "u.a", "dr", "prof", "nr", "abb", "s", "bd",
           "hrsg", "evtl", "ggf", "inkl", "str", "sog"},
    "it": {"es", "ecc", "sig", "sigg", "dott", "prof", "pag", "pagg", "cap", "vol", "fig", "ca",
           "cfr", "n", "sez"},
}

_SENT_END_LATIN = re.compile(r"[.!?…]+[\"'”’»)\]]*(?=\s+|$)")
_SENT_END_JA = re.compile(r"[。！？!?]+[」』）)】]*")


def split_paragraphs(text: str) -> list[Span]:
    spans: list[Span] = []
    pos = 0
    for m in _PARA_SPLIT.finditer(text):
        _append_trimmed(spans, text, pos, m.start())
        pos = m.end()
    _append_trimmed(spans, text, pos, len(text))
    return spans


def _append_trimmed(out: list[Span], text: str, start: int, end: int) -> None:
    chunk = text[start:end]
    if not chunk.strip():
        return
    lstrip = len(chunk) - len(chunk.lstrip())
    rstrip = len(chunk) - len(chunk.rstrip())
    s, e = start + lstrip, end - rstrip
    out.append(Span(s, e, text[s:e]))


def split_sentences(text: str, lang: str, base: int = 0, split_lines: bool = False) -> list[Span]:
    """Split `text` into sentences. Offsets are shifted by `base`.

    `split_lines=True` treats every line break as a boundary (lyrics, poems).
    """
    if split_lines:
        out: list[Span] = []
        pos = 0
        for line in text.split("\n"):
            for s in _split_block(line, lang, base + pos):
                out.append(s)
            pos += len(line) + 1
        return out
    return _split_block(text, lang, base)


def _split_block(text: str, lang: str, base: int) -> list[Span]:
    spans: list[Span] = []
    if not text.strip():
        return spans
    start = 0
    if lang == "ja":
        for m in _SENT_END_JA.finditer(text):
            _append_trimmed(spans, text, start, m.end())
            start = m.end()
    else:
        abbrs = _ABBREVIATIONS.get(lang, set()) | _ABBREVIATIONS["en"]
        for m in _SENT_END_LATIN.finditer(text):
            if m.group().startswith(".") and _is_non_terminal_period(text, m.start(), abbrs):
                continue
            _append_trimmed(spans, text, start, m.end())
            start = m.end()
    _append_trimmed(spans, text, start, len(text))
    return [Span(s.start + base, s.end + base, s.text) for s in spans]


def _is_non_terminal_period(text: str, dot: int, abbrs: set[str]) -> bool:
    before = text[:dot]
    word_m = re.search(r"([\w.]+)$", before)
    word = word_m.group(1).lower() if word_m else ""
    if word.rstrip(".") in abbrs:
        return True
    if re.fullmatch(r"[a-z]", word, re.I):  # initials: "J. S. Bach"
        return True
    if re.fullmatch(r"\d+", word):  # "3. Akt", ordinal / list number followed by lowercase
        nxt = text[dot + 1 :].lstrip()
        if nxt[:1].islower():
            return True
    after = text[dot + 1 :].lstrip()
    # Next sentence normally starts with an uppercase letter, digit, quote or bracket.
    if after and after[0].islower():
        return True
    return False
