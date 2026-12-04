"""Lightweight, dependency-free language detection for the 4 supported languages.

The detector is intentionally restricted to en/de/it/ja; it combines script
detection (for Japanese) with stop-word and orthography evidence for the three
Latin-script languages. It returns a confidence so the UI can ask the user to
confirm when the evidence is weak (manual override is always available).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

SUPPORTED_LANGS = ("en", "de", "it", "ja")

_STOPWORDS: dict[str, set[str]] = {
    "en": set(
        "the of and to in is that it for was on are as with be by this at from or an "
        "which have not but they his her we you were has been their its can will would "
        "there what all when who more these also than into such may"
        .split()
    ),
    "de": set(
        "der die das und ist nicht ein eine einer einem einen den dem des zu mit sich "
        "auf für von im ich du er sie es wir ihr sind war wird auch als an dass wie "
        "aber oder noch nur bei nach so mein dein kein werden hat haben über meine "
        "meinen meiner deine dir dich mir mich uns euch ihm ihn ihnen wenn denn doch "
        "komm kommt zum zur vom ins durch wo"
        .split()
    ),
    "it": set(
        "il lo la i gli le di da in con su per tra fra un una uno e è non che chi del "
        "della dei delle nel nella al alla sono era mi ti si ci vi ma come più anche "
        "questo questa quello mio mio tuo suo io tu lui lei noi voi loro ho hai ha"
        .split()
    ),
}

_CHAR_HINTS: dict[str, re.Pattern[str]] = {
    "de": re.compile(r"[äöüßÄÖÜ]|sch|\b\w+ung\b|\b\w+keit\b|\b\w+lich\b|\b\w{3,}en\b|ei"),
    "it": re.compile(r"[àèéìòù]|\b\w+zione\b|\b\w+mente\b|gli\b|\b\w+(?:are|ere|ire|ato|ita|etto|etta)\b|zz|cch"),
    "en": re.compile(r"\bth\w*|\b\w+ing\b|\b\w+tion\b|\b\w+ly\b|'s\b"),
}

_JA_RE = re.compile(r"[぀-ヿ一-鿿ｦ-ﾟ]")
_LATIN_WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ']+")


@dataclass(frozen=True)
class Detection:
    lang: str
    confidence: float
    scores: dict[str, float]


def detect_language(text: str) -> Detection:
    sample = text[:5000]
    if not sample.strip():
        return Detection("en", 0.0, {k: 0.0 for k in SUPPORTED_LANGS})

    ja_chars = len(_JA_RE.findall(sample))
    letters = sum(1 for c in sample if c.isalpha())
    if letters and ja_chars / letters > 0.3:
        conf = min(1.0, ja_chars / letters + 0.2)
        return Detection("ja", round(conf, 3), {"ja": conf, "en": 0.0, "de": 0.0, "it": 0.0})

    words = [w.lower() for w in _LATIN_WORD_RE.findall(sample)]
    if not words:
        return Detection("en", 0.0, {k: 0.0 for k in SUPPORTED_LANGS})

    raw: dict[str, float] = {}
    for lang in ("en", "de", "it"):
        stop_hits = sum(1 for w in words if w in _STOPWORDS[lang])
        char_hits = len(_CHAR_HINTS[lang].findall(sample.lower()))
        raw[lang] = stop_hits * 2.0 + char_hits * 0.5
    # Italian elisions (l'amore, dell'anima) are a strong signal
    raw["it"] += 3.0 * len(re.findall(r"\b(?:l|dell|nell|all|un|quell|sull|d)'\w", sample, re.I))

    total = sum(raw.values()) or 1.0
    scores = {k: round(v / total, 3) for k, v in raw.items()}
    scores["ja"] = 0.0
    best = max(("en", "de", "it"), key=lambda k: raw[k])
    ordered = sorted(raw.values(), reverse=True)
    margin = (ordered[0] - ordered[1]) / (ordered[0] or 1.0)
    evidence = min(1.0, ordered[0] / 6.0)  # few words -> low confidence
    confidence = round(min(1.0, 0.5 * margin + 0.5 * evidence), 3)
    return Detection(best, confidence, scores)
