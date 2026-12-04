"""Technical-term (multi-word expression) extraction.

Two sources, both returning absolute character spans:

1. Built-in glossary match (case-insensitive, longest match first).
2. Acronym definitions, e.g. "Direct Simulation Monte Carlo (DSMC)" -> the
   capitalised words preceding the acronym whose initials spell it.

A term is a *concept unit*: the viewer selects the whole term on tap, and
the analysis provider receives it as one expression.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .lexicon import GLOSSARY


@dataclass(frozen=True)
class TermSpan:
    start: int
    end: int
    text: str
    source: str  # glossary | acronym
    abbr: str | None = None


def extract_terms(text: str, lang: str, base: int = 0) -> list[TermSpan]:
    found: list[TermSpan] = []
    taken = [False] * (len(text) + 1)

    entries = sorted((g for g in GLOSSARY if g["lang"] == lang), key=lambda g: -len(g["term"]))
    for g in entries:
        if lang == "ja":  # no word boundaries in Japanese script
            pat = re.compile(re.escape(g["term"]))
        else:
            pat = re.compile(r"(?<!\w)" + re.escape(g["term"]) + r"(?!\w)", re.IGNORECASE)
        for m in pat.finditer(text):
            if any(taken[m.start() : m.end()]):
                continue
            found.append(TermSpan(base + m.start(), base + m.end(), m.group(), "glossary",
                                  g.get("abbr")))
            for i in range(m.start(), m.end()):
                taken[i] = True

    if lang != "ja":
        for m in re.finditer(r"\(([A-Z][A-Za-z]{1,9})\)", text):
            abbr = m.group(1)
            letters = [c for c in abbr if c.isupper()]
            words = list(re.finditer(r"[A-Za-z][\w-]*", text[: m.start()]))
            n = len(letters)
            if n < 2 or len(words) < n:
                continue
            cand = words[-n:]
            initials = [w.group()[0].upper() for w in cand]
            if initials == letters:
                s, e = cand[0].start(), cand[-1].end()
                if not any(taken[s:e]):
                    found.append(TermSpan(base + s, base + e, text[s:e], "acronym", abbr))
                    for i in range(s, e):
                        taken[i] = True
    return sorted(found, key=lambda t: t.start)
