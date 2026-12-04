"""Built-in mini dictionary and technical-term glossary.

This is *real, hand-curated* data, not generated output, but it is deliberately
small: it exists so that the app is useful offline and so that the mock
analysis provider has something truthful to show. Words not covered here are
reported as "not in the built-in dictionary" rather than invented.

Entry format: (lang, lemma) -> {pos, gloss: {en,de,it,ja}, features?, example?}
"""

from __future__ import annotations

from typing import Any

G = dict[str, str]


def _e(pos: str, en: str, de: str, it: str, ja: str, **extra: Any) -> dict[str, Any]:
    return {"pos": pos, "gloss": {"en": en, "de": de, "it": it, "ja": ja}, **extra}


LEXICON: dict[tuple[str, str], dict[str, Any]] = {
    # ---------------- English ----------------
    ("en", "number"): _e("NOUN", "number", "Zahl", "numero", "数"),
    ("en", "define"): _e("VERB", "to define", "definieren", "definire", "定義する"),
    ("en", "mean"): _e("ADJ", "mean, average", "mittlere", "medio", "平均の"),
    ("en", "free"): _e("ADJ", "free", "frei", "libero", "自由な"),
    ("en", "path"): _e("NOUN", "path", "Weg", "percorso", "経路・道"),
    ("en", "gas"): _e("NOUN", "gas", "Gas", "gas", "気体・ガス"),
    ("en", "equation"): _e("NOUN", "equation", "Gleichung", "equazione", "方程式"),
    ("en", "solve"): _e("VERB", "to solve", "lösen", "risolvere", "解く"),
    ("en", "commonly"): _e("ADV", "commonly", "üblicherweise", "comunemente", "一般に"),
    ("en", "method"): _e("NOUN", "method", "Methode", "metodo", "方法・手法"),
    ("en", "frequency"): _e("NOUN", "frequency", "Frequenz", "frequenza", "周波数"),
    ("en", "about"): _e("ADV", "approximately", "ungefähr", "circa", "約"),
    ("en", "first"): _e("ADJ", "first", "erste", "primo", "第一の"),
    ("en", "learn"): _e("VERB", "to learn", "lernen", "imparare", "学ぶ"),
    ("en", "language"): _e("NOUN", "language", "Sprache", "lingua", "言語"),
    ("en", "love"): _e("NOUN", "love", "Liebe", "amore", "愛"),
    ("en", "song"): _e("NOUN", "song", "Lied", "canzone", "歌"),
    ("en", "night"): _e("NOUN", "night", "Nacht", "notte", "夜"),
    ("en", "look up"): _e("VERB", "to look up (consult)", "nachschlagen", "cercare", "調べる",
                         features={"phrasal_verb": True}),
    ("en", "be"): _e("VERB", "to be", "sein", "essere", "〜である"),
    ("en", "the"): _e("DET", "the (definite article)", "der/die/das", "il/la", "（定冠詞）"),
    # ---------------- German ----------------
    ("de", "leise"): _e("ADV", "softly, quietly", "leise", "sommessamente", "静かに・そっと"),
    ("de", "flehen"): _e("VERB", "to implore, to plead", "flehen", "implorare", "懇願する",
                        features={"verb_class": "schwach"}),
    ("de", "mein"): _e("DET", "my", "mein", "mio", "私の"),
    ("de", "Lied"): _e("NOUN", "song, Lied", "Lied", "canzone, Lied", "歌・リート",
                      features={"gender": "Neutrum", "plural": "Lieder"}),
    ("de", "durch"): _e("ADP", "through", "durch", "attraverso", "〜を通って",
                       features={"governs_case": "Akkusativ"}),
    ("de", "Nacht"): _e("NOUN", "night", "Nacht", "notte", "夜",
                       features={"gender": "Femininum", "plural": "Nächte"}),
    ("de", "zu"): _e("ADP", "to, towards", "zu", "verso, a", "〜へ",
                    features={"governs_case": "Dativ"}),
    ("de", "du"): _e("PRON", "you (informal)", "du", "tu", "君・あなた",
                    features={"forms": "du/dich/dir/deiner"}),
    ("de", "Liebe"): _e("NOUN", "love", "Liebe", "amore", "愛",
                       features={"gender": "Femininum"}),
    ("de", "Sprache"): _e("NOUN", "language", "Sprache", "lingua", "言語",
                         features={"gender": "Femininum", "plural": "Sprachen"}),
    ("de", "Gleichung"): _e("NOUN", "equation", "Gleichung", "equazione", "方程式",
                           features={"gender": "Femininum", "plural": "Gleichungen"}),
    ("de", "sein"): _e("VERB", "to be", "sein", "essere", "〜である"),
    ("de", "der"): _e("DET", "the (definite article)", "der/die/das", "il/la", "（定冠詞）"),
    ("de", "die"): _e("DET", "the (definite article)", "der/die/das", "il/la", "（定冠詞）"),
    ("de", "das"): _e("DET", "the (definite article)", "der/die/das", "il/la", "（定冠詞）"),
    # ---------------- Italian ----------------
    ("it", "donna"): _e("NOUN", "woman", "Frau", "donna", "女性",
                       features={"gender": "femminile", "plural": "donne"}),
    ("it", "essere"): _e("VERB", "to be", "sein", "essere", "〜である"),
    ("it", "mobile"): _e("ADJ", "fickle, changeable; mobile", "wankelmütig, beweglich",
                        "mobile", "移り気な・動きやすい"),
    ("it", "quale"): _e("ADJ", "like, such as (poetic 'qual')", "wie", "quale", "〜のような"),
    ("it", "piuma"): _e("NOUN", "feather", "Feder", "piuma", "羽根",
                       features={"gender": "femminile"}),
    ("it", "a"): _e("ADP", "to, at, in", "zu, an", "a", "〜に・〜へ"),
    ("it", "vento"): _e("NOUN", "wind", "Wind", "vento", "風", features={"gender": "maschile"}),
    ("it", "mutare"): _e("VERB", "to change", "ändern, wechseln", "mutare", "変える・変わる"),
    ("it", "di"): _e("ADP", "of, from", "von", "di", "〜の"),
    ("it", "accento"): _e("NOUN", "accent, tone (of voice)", "Ton, Akzent", "accento",
                         "口調・アクセント", features={"gender": "maschile"}),
    ("it", "e"): _e("CCONJ", "and", "und", "e", "そして・〜と"),
    ("it", "pensiero"): _e("NOUN", "thought", "Gedanke", "pensiero", "考え・思い",
                          features={"gender": "maschile"}),
    ("it", "il"): _e("DET", "the (definite article)", "der/die/das", "il/la", "（定冠詞）"),
    ("it", "amore"): _e("NOUN", "love", "Liebe", "amore", "愛", features={"gender": "maschile"}),
    ("it", "lingua"): _e("NOUN", "language; tongue", "Sprache; Zunge", "lingua", "言語・舌",
                        features={"gender": "femminile"}),
    # ---------------- Japanese ----------------
    ("ja", "東京"): _e("PROPN", "Tokyo", "Tokio", "Tokyo", "東京"),
    ("ja", "新しい"): _e("ADJ", "new", "neu", "nuovo", "新しい"),
    ("ja", "言語"): _e("NOUN", "language", "Sprache", "lingua", "言語"),
    ("ja", "学ぶ"): _e("VERB", "to learn, to study", "lernen", "imparare", "学ぶ"),
    ("ja", "始める"): _e("VERB", "to begin", "anfangen", "iniziare", "始める"),
    ("ja", "毎日"): _e("NOUN", "every day", "jeden Tag", "ogni giorno", "毎日"),
    ("ja", "少し"): _e("ADV", "a little", "ein wenig", "un po'", "少し"),
    ("ja", "練習"): _e("NOUN", "practice", "Übung", "esercizio, pratica", "練習"),
    ("ja", "する"): _e("VERB", "to do", "tun, machen", "fare", "する"),
    ("ja", "歌"): _e("NOUN", "song", "Lied", "canzone", "歌"),
    ("ja", "愛"): _e("NOUN", "love", "Liebe", "amore", "愛"),
}

# Inflected form -> lemma (lower-cased keys for en/it, case-sensitive for de nouns)
FORMS: dict[str, dict[str, str]] = {
    "en": {"is": "be", "are": "be", "was": "be", "were": "be", "been": "be", "am": "be",
           "defined": "define", "solved": "solve", "learned": "learn", "learnt": "learn",
           "songs": "song", "nights": "night", "equations": "equation", "methods": "method",
           "numbers": "number", "frequencies": "frequency", "paths": "path", "gases": "gas",
           "languages": "language", "looked up": "look up", "looks up": "look up",
           "looking up": "look up", "has": "have", "had": "have", "did": "do", "does": "do",
           "went": "go", "gone": "go", "saw": "see", "seen": "see", "made": "make",
           "said": "say", "took": "take", "taken": "take", "came": "come", "got": "get",
           "children": "child", "men": "man", "women": "woman", "mice": "mouse"},
    "de": {"flehen": "flehen", "flehe": "flehen", "flehst": "flehen", "fleht": "flehen",
           "flehte": "flehen", "meine": "mein", "meinen": "mein", "meinem": "mein",
           "meiner": "mein", "meines": "mein", "lieder": "Lied", "liedes": "Lied",
           "dir": "du", "dich": "du", "deiner": "du", "ist": "sein", "bin": "sein",
           "bist": "sein", "sind": "sein", "seid": "sein", "war": "sein", "waren": "sein",
           "gewesen": "sein", "den": "der", "dem": "der", "des": "der", "nächte": "Nacht",
           "sprachen": "Sprache", "gleichungen": "Gleichung", "hat": "haben", "habe": "haben",
           "hast": "haben", "hatte": "haben"},
    "it": {"è": "essere", "sono": "essere", "sei": "essere", "siamo": "essere",
           "siete": "essere", "era": "essere", "fu": "essere", "stato": "essere",
           "qual": "quale", "muta": "mutare", "muto": "mutare", "mutano": "mutare",
           "d'": "di", "al": "a", "alla": "a", "allo": "a", "ai": "a", "agli": "a", "alle": "a",
           "la": "il", "lo": "il", "l'": "il", "i": "il", "gli": "il", "le": "il",
           "donne": "donna", "piume": "piuma", "venti": "vento", "pensieri": "pensiero",
           "accenti": "accento", "ho": "avere", "hai": "avere", "ha": "avere",
           "hanno": "avere", "del": "di", "della": "di", "dei": "di", "delle": "di"},
}

# Multi-word technical terms: recognised as single concepts, never split.
GLOSSARY: list[dict[str, Any]] = [
    {"lang": "en", "term": "Knudsen number", "pos": "NOUN", "domain": "rarefied gas dynamics",
     "gloss": {"en": "Knudsen number (ratio of mean free path to characteristic length)",
               "de": "Knudsen-Zahl", "it": "numero di Knudsen", "ja": "クヌーセン数"}},
    {"lang": "en", "term": "Boltzmann equation", "pos": "NOUN", "domain": "kinetic theory",
     "gloss": {"en": "Boltzmann equation", "de": "Boltzmann-Gleichung",
               "it": "equazione di Boltzmann", "ja": "ボルツマン方程式"}},
    {"lang": "en", "term": "Direct Simulation Monte Carlo", "pos": "NOUN",
     "domain": "computational physics", "abbr": "DSMC",
     "gloss": {"en": "Direct Simulation Monte Carlo (DSMC)",
               "de": "Direkte Simulation Monte Carlo (DSMC)",
               "it": "simulazione diretta Monte Carlo (DSMC)", "ja": "直接シミュレーション・モンテカルロ法 (DSMC)"}},
    {"lang": "en", "term": "rarefied gas dynamics", "pos": "NOUN", "domain": "fluid dynamics",
     "gloss": {"en": "rarefied gas dynamics", "de": "Dynamik verdünnter Gase",
               "it": "dinamica dei gas rarefatti", "ja": "希薄気体力学"}},
    {"lang": "en", "term": "mean free path", "pos": "NOUN", "domain": "kinetic theory",
     "gloss": {"en": "mean free path", "de": "mittlere freie Weglänge",
               "it": "cammino libero medio", "ja": "平均自由行程"}},
    {"lang": "en", "term": "vocal tract", "pos": "NOUN", "domain": "phonetics / voice science",
     "gloss": {"en": "vocal tract", "de": "Vokaltrakt", "it": "tratto vocale", "ja": "声道"}},
    {"lang": "en", "term": "formant frequency", "pos": "NOUN", "domain": "acoustics / phonetics",
     "gloss": {"en": "formant frequency", "de": "Formantfrequenz",
               "it": "frequenza formantica", "ja": "フォルマント周波数"}},
    {"lang": "de", "term": "Knudsen-Zahl", "pos": "NOUN", "domain": "Gasdynamik",
     "gloss": {"en": "Knudsen number", "de": "Knudsen-Zahl", "it": "numero di Knudsen",
               "ja": "クヌーセン数"}},
    {"lang": "de", "term": "mittlere freie Weglänge", "pos": "NOUN", "domain": "kinetische Theorie",
     "gloss": {"en": "mean free path", "de": "mittlere freie Weglänge",
               "it": "cammino libero medio", "ja": "平均自由行程"}},
    {"lang": "it", "term": "numero di Knudsen", "pos": "NOUN", "domain": "gasdinamica",
     "gloss": {"en": "Knudsen number", "de": "Knudsen-Zahl", "it": "numero di Knudsen",
               "ja": "クヌーセン数"}},
    {"lang": "it", "term": "tratto vocale", "pos": "NOUN", "domain": "fonetica",
     "gloss": {"en": "vocal tract", "de": "Vokaltrakt", "it": "tratto vocale", "ja": "声道"}},
    {"lang": "it", "term": "la donna è mobile", "pos": "PHRASE", "domain": "opera (Rigoletto)",
     "gloss": {"en": "woman is fickle", "de": "die Frau ist wankelmütig",
               "it": "la donna è mobile", "ja": "女心は移り気"}},
    {"lang": "ja", "term": "平均自由行程", "pos": "NOUN", "domain": "気体分子運動論",
     "gloss": {"en": "mean free path", "de": "mittlere freie Weglänge",
               "it": "cammino libero medio", "ja": "平均自由行程"}},
    {"lang": "ja", "term": "声道", "pos": "NOUN", "domain": "音声学",
     "gloss": {"en": "vocal tract", "de": "Vokaltrakt", "it": "tratto vocale", "ja": "声道"}},
]


def lookup(lang: str, lemma: str) -> dict[str, Any] | None:
    entry = LEXICON.get((lang, lemma))
    if entry is None and lang != "de":
        entry = LEXICON.get((lang, lemma.lower()))
    if entry is None and lang == "de":
        entry = LEXICON.get((lang, lemma.capitalize())) or LEXICON.get((lang, lemma.lower()))
    return entry


def glossary_entry(lang: str, term: str) -> dict[str, Any] | None:
    t = term.lower().strip()
    for g in GLOSSARY:
        if g["lang"] == lang and g["term"].lower() == t:
            return g
    return None
