"""Tokenisation, protected-span detection and heuristic lemmatisation.

* Japanese uses MeCab (fugashi) with UniDic-lite: real morphological analysis
  with lemma, POS, conjugation type/form and reading.
* English/German/Italian use a regex tokenizer with a small rule-based
  lemmatiser (irregular-form table + suffix rules). This is labelled
  "heuristic" in token features; a proper analyser (spaCy, Stanza) or the LLM
  provider can replace it later behind the same interface.
* Protected spans (formulae, units, citations, URLs, acronyms) are emitted as
  single `protected` tokens so they are never translated or split.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from .langdetect import _STOPWORDS
from .lexicon import FORMS, LEXICON


@dataclass
class Tok:
    surface: str
    start: int  # absolute offset
    end: int
    kind: str = "word"  # word | number | punct | symbol | protected
    lemma: str | None = None
    pos: str | None = None
    features: dict[str, Any] = field(default_factory=dict)


_UNITS = (
    r"(?:kHz|MHz|GHz|Hz|kPa|MPa|Pa|K|°C|m/s|km/s|m²|m³|cm|mm|μm|µm|nm|km|m|ms|μs|ns|s|kg|g|"
    r"mol|dB|eV|keV|J|W|kW|V|A|N|%)"
)
PROTECTED_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("url", re.compile(r"https?://\S+[^\s.,;:)\]]")),
    ("doi", re.compile(r"\b10\.\d{4,9}/\S+[^\s.,;:)\]]")),
    ("latex", re.compile(r"\$[^$\n]+\$|\\\(.+?\\\)")),
    ("citation", re.compile(r"\[\d+(?:\s*[,–-]\s*\d+)*\]")),
    ("citation", re.compile(r"\((?:[A-Z][\w-]+(?: et al\.)?(?: (?:and|&) [A-Z][\w-]+)?,? \d{4}[a-z]?(?:; ?)?)+\)")),
    ("quantity", re.compile(r"\d+(?:[.,]\d+)?(?:\s?[×x]\s?10\^?[-−]?\d+)?\s?" + _UNITS + r"(?![\w])")),
    # Simple formula like "Kn = λ/L" or "f = c/4L" : symbol = expression
    ("formula", re.compile(r"\b[A-Za-zλμσρΔ]{1,3}\s?[=≈<>≤≥]\s?[\wλμσρΔ./^*+\-−()]+")),
    ("abbr", re.compile(r"\b[A-Z][A-Z0-9]{1,}[a-z]?s?\b")),
]

_WORD_RE = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")
_NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")
_GREEK_MATH = re.compile(r"[Ͱ-Ͽ=≈<>≤≥±×÷∑∫∂∇√∞^]")
_IT_ELISION = re.compile(r"^((?:[a-zA-Z]{0,4}l|[dDcCnNsSmMtTvV]|[uU]n|[qQ]uell|[bB]ell|[sS]ant))['’](\w.*)$")


def find_protected_spans(text: str) -> list[tuple[int, int, str]]:
    spans: list[tuple[int, int, str]] = []
    taken = [False] * (len(text) + 1)
    for kind, pat in PROTECTED_PATTERNS:
        for m in pat.finditer(text):
            s, e = m.start(), m.end()
            if any(taken[s:e]):
                continue
            spans.append((s, e, kind))
            for i in range(s, e):
                taken[i] = True
    return sorted(spans)


def tokenize(text: str, lang: str, base: int = 0) -> list[Tok]:
    if lang == "ja":
        return _tokenize_ja(text, base)
    return _tokenize_latin(text, lang, base)


# ---------------------------------------------------------------- Latin -----

def _tokenize_latin(text: str, lang: str, base: int) -> list[Tok]:
    toks: list[Tok] = []
    protected = find_protected_spans(text)
    pos = 0
    for s, e, kind in protected:
        toks.extend(_tokenize_plain(text[pos:s], lang, base + pos))
        surf = text[s:e]
        toks.append(Tok(surf, base + s, base + e, "protected", lemma=surf,
                        pos="X" if kind != "abbr" else "PROPN",
                        features={"protected": kind, "translate": False}))
        pos = e
    toks.extend(_tokenize_plain(text[pos:], lang, base + pos))
    return toks


def _tokenize_plain(text: str, lang: str, base: int) -> list[Tok]:
    out: list[Tok] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        m = _WORD_RE.match(text, i)
        if m and re.fullmatch(r"[\u0370-\u03ff]+", m.group()):
            # Greek letters in running Latin text are almost always math symbols
            out.append(Tok(m.group(), base + i, base + m.end(), "symbol", lemma=m.group(),
                           pos="SYM", features={"translate": False}))
            i = m.end()
            continue
        if m:
            word = m.group()
            if lang == "it" and ("'" in word or "’" in word):
                em = _IT_ELISION.match(word)
                if em:
                    a, b = em.group(1) + word[len(em.group(1))], em.group(2)
                    out.append(_word(a, base + i, lang))
                    out.append(_word(b, base + i + len(a), lang))
                    i = m.end()
                    continue
            out.append(_word(word, base + i, lang))
            i = m.end()
            continue
        m = _NUM_RE.match(text, i)
        if m:
            out.append(Tok(m.group(), base + i, base + m.end(), "number", lemma=m.group(), pos="NUM",
                           features={"translate": False}))
            i = m.end()
            continue
        kind = "symbol" if _GREEK_MATH.match(ch) else "punct"
        out.append(Tok(ch, base + i, base + i + 1, kind, pos="SYM" if kind == "symbol" else "PUNCT",
                       features={"translate": False} if kind == "symbol" else {}))
        i += 1
    return out


def _word(surface: str, start: int, lang: str) -> Tok:
    lemma, pos, feats = lemmatize(surface, lang)
    return Tok(surface, start, start + len(surface), "word", lemma=lemma, pos=pos, features=feats)


def lemmatize(surface: str, lang: str) -> tuple[str, str | None, dict[str, Any]]:
    """Heuristic lemmatiser for en/de/it. Returns (lemma, pos, features)."""
    feats: dict[str, Any] = {"analyzer": "heuristic"}
    low = surface.lower().replace("’", "'")
    forms = FORMS.get(lang, {})
    if low in forms:
        lemma = forms[low]
    elif (lang, surface) in LEXICON:
        lemma = surface
    elif (lang, low) in LEXICON:
        lemma = low
    elif lang == "de" and (lang, surface.capitalize()) in LEXICON:
        lemma = surface.capitalize()
    else:
        lemma = _suffix_rules(surface, low, lang)
        feats["lemma_guess"] = True
    entry = LEXICON.get((lang, lemma))
    pos = entry["pos"] if entry else _guess_pos(surface, lang)
    if entry and entry.get("features"):
        feats.update(entry["features"])
    return lemma, pos, feats


def _suffix_rules(surface: str, low: str, lang: str) -> str:
    if lang in ("en", "it") and surface[:1].isupper() and low not in _STOPWORDS.get(lang, ()):
        return surface  # probably a proper noun (Knudsen, Boltzmann, Verdi)
    if lang == "en":
        if len(low) > 4 and low.endswith("ied"):
            return low[:-3] + "y"
        if len(low) > 4 and low.endswith("ies"):
            return low[:-3] + "y"
        if len(low) > 4 and low.endswith("ing"):
            return low[:-3]
        if len(low) > 3 and low.endswith("ed"):
            return low[:-2] if not low.endswith("eed") else low
        if len(low) > 3 and low.endswith("s") and not low.endswith("ss"):
            return low[:-1]
        return low
    if lang == "de":
        # German nouns keep capitalisation; only very conservative rules.
        return surface if surface[:1].isupper() else low
    if lang == "it":
        return low
    return low


def _guess_pos(surface: str, lang: str) -> str | None:
    if lang == "de" and surface[:1].isupper():
        return "NOUN"  # German capitalises nouns (sentence-initial words excepted)
    if lang == "en" and surface.lower().endswith("ly"):
        return "ADV"
    return None


# ---------------------------------------------------------------- Japanese --

@lru_cache(maxsize=1)
def _tagger():
    import fugashi  # imported lazily: heavy dictionary load

    return fugashi.Tagger()


_UPOS_JA = {
    "名詞": "NOUN", "動詞": "VERB", "形容詞": "ADJ", "形状詞": "ADJ", "副詞": "ADV",
    "助詞": "ADP", "助動詞": "AUX", "接続詞": "CCONJ", "連体詞": "DET", "感動詞": "INTJ",
    "代名詞": "PRON", "接頭辞": "PREFIX", "接尾辞": "SUFFIX", "補助記号": "PUNCT", "記号": "SYM",
    "空白": "SPACE",
}


def _tokenize_ja(text: str, base: int) -> list[Tok]:
    out: list[Tok] = []
    cursor = 0
    for w in _tagger()(text):
        surf = w.surface
        idx = text.find(surf, cursor)
        if idx < 0:
            idx = cursor
        cursor = idx + len(surf)
        f = w.feature
        pos1 = getattr(f, "pos1", None) or ""
        upos = _UPOS_JA.get(pos1, "X")
        if pos1 == "名詞" and getattr(f, "pos2", "") == "固有名詞":
            upos = "PROPN"
        lemma = getattr(f, "orthBase", None) or getattr(f, "lemma", None) or surf
        if lemma == "*":
            lemma = surf
        kind = "punct" if upos in ("PUNCT", "SYM") else "word"
        if _NUM_RE.fullmatch(surf):
            kind, upos = "number", "NUM"
        feats = {
            "analyzer": "mecab-unidic-lite",
            "pos_ja": "-".join(p for p in (pos1, getattr(f, "pos2", ""), getattr(f, "pos3", "")) if p and p != "*"),
            "conjugation_type": _clean(getattr(f, "cType", None)),
            "conjugation_form": _clean(getattr(f, "cForm", None)),
            "reading": _clean(getattr(f, "kana", None)),
            "pronunciation": _clean(getattr(f, "pron", None)),
        }
        out.append(Tok(surf, base + idx, base + idx + len(surf), kind, lemma=lemma, pos=upos,
                       features={k: v for k, v in feats.items() if v}))
    return out


def _clean(v: str | None) -> str | None:
    return None if v in (None, "*", "") else v


def ja_reading(text: str) -> str:
    """Katakana pronunciation of Japanese text (used to feed espeak-ng)."""
    parts = []
    for w in _tagger()(text):
        pron = _clean(getattr(w.feature, "pron", None)) or _clean(getattr(w.feature, "kana", None))
        parts.append(pron or w.surface)
    return "".join(parts)
