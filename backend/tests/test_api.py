from __future__ import annotations

import io
import zipfile

import pytest

from app.providers import registry
from app.providers.base import (
    Meanings,
    TranslationProvider,
    WordAnalysis,
    WordAnalysisProvider,
)

EN = ("The Knudsen number is defined as Kn = λ/L, where λ is the mean free path [1]. "
      "The first formant frequency of the vocal tract is about 500 Hz.")


def _create(client, text=EN, **kw):
    r = client.post("/api/documents", json={"title": "Test", "text": text, **kw})
    assert r.status_code == 201, r.text
    return r.json()


def test_health_and_status(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    st = client.get("/api/system/status").json()
    assert st["llm"]["is_mock"] is True
    assert set(st["languages"]) == {"en", "de", "it", "ja"}


def test_create_and_view_document(client):
    doc = _create(client, source="Example paper", source_type="paper")
    assert doc["source_lang"] == "en"
    sents = [s for p in doc["paragraphs"] for s in p["sentences"]]
    assert len(sents) == 2
    terms = {t["text"] for s in sents for t in s["terms"]}
    assert {"Knudsen number", "mean free path", "formant frequency", "vocal tract"} <= terms
    for s in sents:
        for t in s["tokens"]:
            assert doc["raw_text"][t["char_start"]:t["char_end"]] == t["surface"]
    listed = client.get("/api/documents").json()
    assert listed[0]["id"] == doc["id"] and listed[0]["sentence_count"] == 2


def test_manual_language_override_resegments(client):
    doc = _create(client, text="Ciao amore. Come stai?")
    r = client.patch(f"/api/documents/{doc['id']}", json={"source_lang": "it"})
    assert r.status_code == 200
    d = r.json()
    assert d["source_lang"] == "it" and d["lang_manually_set"] is True


def test_lyrics_split_lines_default(client):
    doc = _create(client, text="La donna è mobile\nqual piuma al vento", source_type="lyrics")
    sents = [s for p in doc["paragraphs"] for s in p["sentences"]]
    assert len(sents) == 2


def test_mock_translation_marked(client):
    doc = _create(client)
    r = client.post(f"/api/documents/{doc['id']}/translate", json={"target_lang": "ja"})
    assert r.status_code == 200
    assert r.json()["is_mock"] is True and r.json()["translated"] == 2
    again = client.post(f"/api/documents/{doc['id']}/translate", json={"target_lang": "ja"}).json()
    assert again["translated"] == 0 and again["cached"] == 2
    d = client.get(f"/api/documents/{doc['id']}").json()
    tr = d["paragraphs"][0]["sentences"][0]["translations"]["ja"]
    assert tr["is_mock"] is True and tr["text"].startswith("〔MOCK JA〕")
    same = client.post(f"/api/documents/{doc['id']}/translate", json={"target_lang": "en"}).json()
    assert same["is_mock"] is False


def test_analyze_word_and_term(client):
    doc = _create(client)
    s = doc["paragraphs"][0]["sentences"][0]
    tok = next(t for t in s["tokens"] if t["surface"] == "defined")
    r = client.post("/api/analyze", json={"segment_id": s["id"], "start": tok["char_start"],
                                          "end": tok["char_end"]})
    assert r.status_code == 200, r.text
    env = r.json()
    assert env["is_mock"] is True
    assert env["analysis"]["lemma"] == "define"
    assert env["analysis"]["meanings"]["ja"] == "定義する"
    # second call hits cache
    assert client.post("/api/analyze", json={"segment_id": s["id"], "start": tok["char_start"],
                                             "end": tok["char_end"]}).json()["cached"] is True
    term = next(t for t in s["terms"] if t["text"] == "Knudsen number")
    a = client.post("/api/analyze", json={"segment_id": s["id"], "start": term["start"],
                                          "end": term["end"]}).json()["analysis"]
    assert a["is_multiword"] is True and a["meanings"]["ja"] == "クヌーセン数"


def test_analyze_protected_token(client):
    doc = _create(client)
    s = doc["paragraphs"][0]["sentences"][0]
    tok = next(t for t in s["tokens"] if t["surface"] == "[1]")
    a = client.post("/api/analyze", json={"segment_id": s["id"], "start": tok["char_start"],
                                          "end": tok["char_end"]}).json()["analysis"]
    assert a["do_not_translate"] is True


def test_analyze_adhoc_context_and_validation(client):
    r = client.post("/api/analyze", json={"context": "Ich liebe dich", "lang": "de",
                                          "start": 4, "end": 9})
    assert r.status_code == 200
    assert client.post("/api/analyze", json={"context": "abc", "lang": "en", "start": 2,
                                             "end": 10}).status_code == 422
    assert client.post("/api/analyze", json={"segment_id": 9999, "start": 0,
                                             "end": 1}).status_code == 404


class FakeLLM(TranslationProvider, WordAnalysisProvider):
    id = "fake-llm"
    is_mock = False

    def __init__(self):
        self.calls = 0

    def translate(self, sentences, source, target, context_title=None):
        self.calls += 1
        return [f"<{target}>{s}" for s in sentences]

    def analyze(self, req):
        self.calls += 1
        return WordAnalysis(surface=req.selection, lemma=req.selection.lower(), pos="NOUN",
                            context_meaning="テスト", meanings=Meanings(ja="テスト"),
                            equivalents=Meanings(ja="テスト語"))


def test_real_provider_path_and_alignment(client):
    fake = FakeLLM()
    registry.set_providers(fake, fake)
    doc = _create(client)
    r = client.post(f"/api/documents/{doc['id']}/translate", json={"target_lang": "de"}).json()
    assert r["is_mock"] is False and r["provider"] == "fake-llm"
    s = doc["paragraphs"][0]["sentences"][0]
    tok = s["tokens"][1]
    env = client.post("/api/analyze", json={"segment_id": s["id"], "start": tok["char_start"],
                                            "end": tok["char_end"]}).json()
    assert env["is_mock"] is False and env["analysis"]["equivalents"]["ja"] == "テスト語"
    n = fake.calls
    client.post("/api/analyze", json={"segment_id": s["id"], "start": tok["char_start"],
                                      "end": tok["char_end"]})
    assert fake.calls == n  # cached, no duplicate provider call


def test_vocab_shared_lexeme_multiple_occurrences(client):
    d1 = _create(client)
    d2 = _create(client, text="The Knudsen number is small here.")
    for d in (d1, d2):
        s = d["paragraphs"][0]["sentences"][0]
        r = client.post("/api/vocab", json={
            "lang": "en", "lemma": "number", "surface": "number", "pos": "NOUN",
            "context_meaning": "数", "glosses": {"ja": "数"}, "segment_id": s["id"],
            "char_start": 12, "char_end": 18})
        assert r.status_code == 201, r.text
    vocab = client.get("/api/vocab").json()
    assert len(vocab) == 1
    assert len(vocab[0]["occurrences"]) == 2
    assert vocab[0]["occurrences"][0]["source_label"] == "Test"
    assert vocab[0]["learning"]["status"] == "new"


def test_review_flow(client):
    r = client.post("/api/vocab", json={"lang": "it", "lemma": "amore", "surface": "amore",
                                        "context_text": "Amore mio"})
    lex = r.json()
    due = client.get("/api/review/due").json()
    assert [d["id"] for d in due] == [lex["id"]]
    rec_id = lex["learning"]["id"]
    out = client.post(f"/api/review/{rec_id}", json={"grade": 4}).json()
    assert out["interval_days"] == 1.0 and out["review_count"] == 1
    assert client.get("/api/review/due").json() == []
    st = client.get("/api/review/stats").json()
    assert st["total"] == 1 and st["reviewed_today"] == 1 and st["by_lang"] == {"it": 1}
    assert client.post(f"/api/review/{rec_id}", json={"grade": 9}).status_code == 422


def test_delete_document_keeps_vocab_context(client):
    d = _create(client)
    s = d["paragraphs"][0]["sentences"][0]
    client.post("/api/vocab", json={"lang": "en", "lemma": "path", "surface": "path",
                                    "segment_id": s["id"]})
    assert client.delete(f"/api/documents/{d['id']}").status_code == 204
    v = client.get("/api/vocab").json()[0]
    assert v["occurrences"][0]["context_text"] == s["text"]


@pytest.mark.parametrize("fmt", ["wav", "mp3"])
def test_tts_generate_cache_and_zip(client, fmt):
    st = client.get("/api/system/status").json()
    if not st["tts"]["provider"]:
        pytest.skip("no server TTS engine installed")
    body = {"text": "Leise flehen meine Lieder.", "lang": "de", "format": fmt, "speed": 0.9}
    r = client.post("/api/tts", json=body)
    assert r.status_code == 200, r.text
    a = r.json()
    assert a["cached"] is False and a["size_bytes"] > 1000
    assert client.post("/api/tts", json=body).json()["cached"] is True
    f = client.get(a["url"] + "?download=true")
    assert f.status_code == 200
    assert f.content[:4] == (b"RIFF" if fmt == "wav" else f.content[:4])
    if fmt == "mp3":
        assert f.content[:3] == b"ID3" or f.content[0] == 0xFF
    ja = client.post("/api/tts", json={"text": "東京で学びました。", "lang": "ja", "format": fmt})
    assert ja.status_code == 200
    z = client.post("/api/audio/zip", json={"ids": [a["id"], ja.json()["id"]]})
    names = zipfile.ZipFile(io.BytesIO(z.content)).namelist()
    assert "manifest.json" in names and len(names) == 3
    assert client.delete(f"/api/audio/{a['id']}").status_code == 204


def test_voices_endpoint(client):
    v = client.get("/api/tts/voices").json()
    if v["provider"]:
        assert set(v["voices"]) == {"en", "de", "it", "ja"}


def test_mock_phrasal_verb_lookup(client):
    r = client.post("/api/analyze", json={"context": "Singers often look up their data.", "lang": "en",
                                          "start": 14, "end": 21})
    a = r.json()["analysis"]
    assert a["lemma"] == "look up" and a["meanings"]["de"] == "nachschlagen" and a["is_multiword"]
