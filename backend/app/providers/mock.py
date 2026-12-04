"""Mock providers used when no LLM is configured.

They are honest: translations are visibly marked as mock, and word analysis
only reports what local tools actually know (MeCab for Japanese, the built-in
mini dictionary, heuristic lemmatiser). Anything unknown is reported as such.
"""

from __future__ import annotations

from ..nlp.lexicon import glossary_entry, lookup
from ..nlp.tokenizer import tokenize
from .base import (
    LANG_NAMES,
    Example,
    GrammarFeature,
    Lang,
    Meanings,
    TranslationProvider,
    WordAnalysis,
    WordAnalysisProvider,
    WordAnalysisRequest,
)

MOCK_PREFIX = "〔MOCK {lang}〕"

_POS_JA = {
    "NOUN": "名詞", "PROPN": "固有名詞", "VERB": "動詞", "ADJ": "形容詞", "ADV": "副詞",
    "ADP": "前置詞/助詞", "DET": "限定詞/冠詞", "PRON": "代名詞", "CCONJ": "接続詞", "AUX": "助動詞",
    "NUM": "数詞", "PHRASE": "句", "TERM": "専門用語", "X": "その他",
}


class MockTranslationProvider(TranslationProvider):
    id = "mock"
    is_mock = True

    def translate(self, sentences: list[str], source: Lang, target: Lang,
                  context_title: str | None = None) -> list[str]:
        if source == target:
            return list(sentences)
        tag = MOCK_PREFIX.format(lang=target.upper())
        return [f"{tag} {s}" for s in sentences]


class MockWordAnalysisProvider(WordAnalysisProvider):
    id = "mock"
    is_mock = True

    def analyze(self, req: WordAnalysisRequest) -> WordAnalysis:
        sel = req.selection.strip()
        toks = [t for t in tokenize(sel, req.lang) if t.kind != "punct"]
        multi = len(toks) > 1
        term = glossary_entry(req.lang, sel)

        grammar: list[GrammarFeature] = []
        notes: list[str] = []
        do_not_translate = False

        if term:
            lemma, pos = term["term"], term["pos"] if term["pos"] != "NOUN" else "TERM"
            gloss = term["gloss"]
            notes.append(f"専門用語・分野: {term['domain']}（内蔵用語集）")
            if term.get("abbr"):
                notes.append(f"略語: {term['abbr']}")
        elif not multi and toks:
            t = toks[0]
            lemma, pos = t.lemma or t.surface, t.pos or "X"
            entry = lookup(req.lang, lemma)
            gloss = entry["gloss"] if entry else {}
            if t.kind in ("protected", "number", "symbol"):
                do_not_translate = True
                notes.append(f"数式・単位・記号・文献参照・略語は翻訳しません（{t.features.get('protected', t.kind)}）")
            for key, label in (
                ("conjugation_type", "活用型"), ("conjugation_form", "活用形"), ("pos_ja", "品詞細分類"),
                ("reading", "読み"), ("gender", "性"), ("plural", "複数形"),
                ("governs_case", "支配する格"), ("verb_class", "動詞の種類"), ("forms", "格変化"),
                ("phrasal_verb", "句動詞"),
            ):
                if key in t.features:
                    grammar.append(GrammarFeature(name=label, value=str(t.features[key])))
            if t.features.get("lemma_guess"):
                notes.append("原形はルールによる推定です")
        else:
            joined = " ".join((t.lemma or t.surface) for t in toks)
            entry = lookup(req.lang, joined)
            if entry:  # e.g. phrasal verb "looked up" -> "look up"
                lemma, pos, gloss = joined, entry["pos"], entry["gloss"]
                for k, v in (entry.get("features") or {}).items():
                    grammar.append(GrammarFeature(name=k, value=str(v)))
            else:
                lemma, pos, gloss = sel, "PHRASE", {}
                notes.append("複数語の表現です。モックでは句全体の意味を解析できません")

        known = bool(gloss)
        meanings = Meanings(**{k: gloss.get(k, "") for k in ("en", "de", "it", "ja")})
        if known:
            ctx = f"（モック・内蔵辞書）{gloss.get('ja', '')}"
        elif do_not_translate:
            ctx = "（モック）翻訳対象外の記号・数式・略語です"
        else:
            ctx = "（モック）内蔵辞書に未登録です。AIプロバイダーを設定すると文脈上の意味を解析できます"

        return WordAnalysis(
            surface=sel,
            lemma=lemma,
            pos=pos,
            is_multiword=multi or bool(term),
            context_meaning=ctx,
            meanings=meanings,
            equivalents=Meanings(),
            grammar=grammar,
            examples=[Example(text=req.context, translation="")],
            notes=" / ".join(notes) or None,
            do_not_translate=do_not_translate,
        )


def pos_label_ja(pos: str) -> str:
    return _POS_JA.get(pos, pos)


__all__ = ["MockTranslationProvider", "MockWordAnalysisProvider", "LANG_NAMES", "pos_label_ja"]
