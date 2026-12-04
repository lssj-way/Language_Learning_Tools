import json
from datetime import datetime, timezone

import httpx
import pytest

from app.config import Settings
from app.providers.base import ProviderError, WordAnalysisRequest
from app.providers.llm import OpenAICompatibleProvider
from app.services.srs import SrsState, next_due, proficiency, sm2


def test_sm2_progression():
    s = SrsState(0, 2.5, 0)
    s = sm2(s, 4)
    assert s.interval_days == 1.0 and s.repetitions == 1
    s = sm2(s, 4)
    assert s.interval_days == 6.0
    s = sm2(s, 4)
    assert s.interval_days == pytest.approx(15.0)
    fail = sm2(s, 1)
    assert fail.repetitions == 0 and fail.interval_days < 0.01 and fail.ease_factor < s.ease_factor
    assert proficiency(s) == 3
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert next_due(now, 1).day == 2
    with pytest.raises(ValueError):
        sm2(s, 6)


def _provider(handler):
    settings = Settings(openai_compat_base_url="http://llm.local/v1", openai_compat_model="m")
    return OpenAICompatibleProvider(settings, client=httpx.Client(transport=httpx.MockTransport(handler)))


def _reply(content: str):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def test_openai_compatible_translate_validates():
    def handler(req):
        body = json.loads(req.content)
        assert body["model"] == "m"
        return _reply('```json\n{"items":[{"index":0,"text":"Hallo"},{"index":1,"text":"Welt"}]}\n```')

    assert _provider(handler).translate(["Hello", "World"], "en", "de") == ["Hallo", "Welt"]


def test_openai_compatible_rejects_invalid_output():
    p = _provider(lambda req: _reply('{"items":[{"index":0}]}'))
    with pytest.raises(ProviderError):
        p.translate(["Hello"], "en", "de")
    p2 = _provider(lambda req: _reply('{"items":[{"index":5,"text":"x"}]}'))
    with pytest.raises(ProviderError):
        p2.translate(["Hello"], "en", "de")


def test_openai_compatible_analysis():
    payload = {"surface": "flehen", "lemma": "flehen", "pos": "VERB",
               "context_meaning": "懇願する", "meanings": {"en": "implore", "de": "flehen",
                                                          "it": "implorare", "ja": "懇願する"}}
    p = _provider(lambda req: _reply(json.dumps(payload)))
    a = p.analyze(WordAnalysisRequest(context="Leise flehen meine Lieder", lang="de", start=6, end=12))
    assert a.lemma == "flehen" and a.meanings.it == "implorare"


def test_openai_compatible_http_error():
    p = _provider(lambda req: httpx.Response(500))
    with pytest.raises(ProviderError):
        p.translate(["Hello"], "en", "de")


def test_anthropic_requires_key():
    from app.providers.llm import AnthropicProvider

    with pytest.raises(ProviderError):
        AnthropicProvider(Settings(anthropic_api_key=None, _env_file=None))
