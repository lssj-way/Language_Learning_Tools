from app.nlp.langdetect import detect_language
from app.nlp.segmenter import split_paragraphs, split_sentences
from app.nlp.terms import extract_terms
from app.nlp.tokenizer import find_protected_spans, tokenize

EN = ("The Knudsen number is defined as Kn = λ/L, where λ is the mean free path [1]. "
      "In rarefied gas dynamics, the Boltzmann equation is commonly solved with the "
      "Direct Simulation Monte Carlo (DSMC) method, e.g. by Bird (Bird, 1994). "
      "The first formant frequency of the vocal tract is about 500 Hz.")
DE = "Leise flehen meine Lieder durch die Nacht zu dir. Ich bin müde."
IT = "La donna è mobile qual piuma al vento, muta d'accento e di pensiero."
JA = "東京で新しい言語を学び始めました。毎日少しずつ練習しています。"


def test_detects_four_languages():
    assert detect_language(EN).lang == "en"
    assert detect_language(DE).lang == "de"
    assert detect_language(IT).lang == "it"
    assert detect_language(JA).lang == "ja"


def test_empty_text_has_zero_confidence():
    assert detect_language("   ").confidence == 0.0


def test_sentence_split_respects_abbreviations():
    sents = split_sentences(EN, "en")
    assert len(sents) == 3
    assert "e.g. by Bird" in sents[1].text
    for s in sents:
        assert EN[s.start:s.end] == s.text


def test_japanese_sentences():
    assert [s.text for s in split_sentences(JA, "ja")] == [
        "東京で新しい言語を学び始めました。", "毎日少しずつ練習しています。"]


def test_lyrics_line_mode_and_paragraphs():
    text = "Leise flehen meine Lieder\nDurch die Nacht zu dir;\n\nIn den stillen Hain hernieder"
    paras = split_paragraphs(text)
    assert len(paras) == 2
    lines = split_sentences(paras[0].text, "de", base=paras[0].start, split_lines=True)
    assert [line.text for line in lines] == ["Leise flehen meine Lieder", "Durch die Nacht zu dir;"]
    assert text[lines[1].start:lines[1].end] == lines[1].text


def test_protected_spans_not_split():
    kinds = {text: k for s, e, k in find_protected_spans(EN) for text in [EN[s:e]]}
    assert kinds["[1]"] == "citation"
    assert kinds["500 Hz"] == "quantity"
    assert kinds["DSMC"] == "abbr"
    assert kinds["(Bird, 1994)"] == "citation"
    assert any(k == "formula" for k in kinds.values())


def test_tokens_have_offsets_and_lemmas():
    toks = tokenize(IT, "it", base=10)
    for t in toks:
        assert IT[t.start - 10:t.end - 10] == t.surface
    by = {t.surface: t for t in toks}
    assert by["è"].lemma == "essere"
    assert by["d'"].lemma == "di" and by["accento"].lemma == "accento"


def test_german_lemmas():
    by = {t.surface: t for t in tokenize(DE, "de")}
    assert by["Lieder"].lemma == "Lied"
    assert by["Lieder"].features.get("gender") == "Neutrum"
    assert by["dir"].lemma == "du"


def test_japanese_morphology():
    toks = tokenize(JA, "ja")
    by = {t.surface: t for t in toks}
    assert by["学び"].lemma == "学ぶ"
    assert by["学び"].pos == "VERB"
    assert "conjugation_form" in by["学び"].features
    assert by["を"].pos == "ADP"


def test_multiword_terms():
    terms = {t.text: t for t in extract_terms(EN, "en")}
    for t in ["Knudsen number", "Boltzmann equation", "Direct Simulation Monte Carlo",
              "rarefied gas dynamics", "vocal tract", "formant frequency", "mean free path"]:
        assert t in terms
    assert terms["Direct Simulation Monte Carlo"].abbr == "DSMC"


def test_acronym_definition_detected():
    txt = "We used Large Eddy Simulation (LES) here."
    terms = extract_terms(txt, "en")
    assert terms[0].text == "Large Eddy Simulation" and terms[0].source == "acronym"


def test_japanese_glossary_terms_without_boundaries():
    txt = "論文では平均自由行程や声道という専門用語が出てきます。"
    assert [t.text for t in extract_terms(txt, "ja")] == ["平均自由行程", "声道"]


def test_detects_short_lyric_lines():
    cases = {
        "Leise flehen meine Lieder.": "de",
        "Durch die Nacht zu dir": "de",
        "Liebchen, komm zu mir!": "de",
        "qual piuma al vento": "it",
        "muta d'accento e di pensiero": "it",
        "Il vento è forte.": "it",
        "Singers often look up their formant data.": "en",
        "The Boltzmann equation is solved with DSMC.": "en",
    }
    for text, lang in cases.items():
        assert detect_language(text).lang == lang, text
