"""LLM-backed translation and word-analysis providers.

* `AnthropicProvider` uses the official Anthropic SDK with structured outputs
  (`messages.parse(output_format=<PydanticModel>)`), so every response is
  validated against the Pydantic schema before use.
* `OpenAICompatibleProvider` talks to any OpenAI-compatible chat endpoint
  (Ollama, LM Studio, vLLM ...) for local/offline LLMs, and validates the JSON
  it returns with the same Pydantic models.

Both share prompts, so behaviour stays comparable across providers.
"""

from __future__ import annotations

import json
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from ..config import Settings
from .base import (
    LANG_NAMES,
    Lang,
    ProviderError,
    TranslationBatch,
    TranslationProvider,
    WordAnalysis,
    WordAnalysisProvider,
    WordAnalysisRequest,
)

T = TypeVar("T", bound=BaseModel)

SYSTEM_PROMPT = """You are the linguistic engine of a multilingual learning app for a Japanese-speaking \
learner studying English, German, Italian and Japanese from real texts (research papers, news, \
books, AI conversations, opera libretti).
Rules:
- Treat multi-word technical terms, idioms, phrasal verbs and fixed expressions as single units.
- Never translate or alter formulae, symbols, units, numbers, citations like [12] or \
(Smith et al., 2020), DOIs, URLs or abbreviations such as DSMC; copy them verbatim.
- Prefer the meaning that fits the given context, not the most frequent dictionary sense.
- For German consider case, gender, number and verb conjugation. For Italian consider mood, \
tense, person and noun gender/number. For English consider tense, phrasal verbs and idioms. \
For Japanese consider morpheme segmentation, conjugation and particles.
- If you are unsure, say so instead of inventing facts."""


def translation_prompt(sentences: list[str], source: Lang, target: Lang, title: str | None) -> str:
    numbered = "\n".join(f"[{i}] {s}" for i, s in enumerate(sentences))
    return (
        f"Translate each numbered sentence from {LANG_NAMES[source]} to {LANG_NAMES[target]}.\n"
        f"Document title: {title or '(untitled)'}\n"
        "Return exactly one item per input index, in the same order. Keep protected tokens verbatim. "
        "If the source is verse/lyrics, keep it line-by-line.\n\n"
        f"{numbered}"
    )


def analysis_prompt(req: WordAnalysisRequest) -> str:
    hints = json.dumps(req.token_hints, ensure_ascii=False) if req.token_hints else "[]"
    return (
        f"Language of the text: {LANG_NAMES[req.lang]}\n"
        f"Sentence: {req.context}\n"
        f"Selected expression: «{req.selection}» (characters {req.start}-{req.end})\n"
        f"Local tokenizer hints (may be imperfect): {hints}\n\n"
        "Analyse the selected expression *in this sentence*. Fill: surface, lemma (dictionary form; "
        "for multi-word units the canonical form), pos (Universal POS, or PHRASE/TERM), is_multiword, "
        "context_meaning (explain the meaning in this context in Japanese, 1-3 sentences), meanings "
        "(the context-appropriate equivalent in en/de/it/ja), equivalents (how the selection would be "
        "rendered in a natural translation of this sentence, per language), ipa (if known, else null), "
        "grammar (list of name/value features such as case, gender, number, tense, mood, person, "
        "conjugation, particle function), 1-2 short examples with Japanese translations, notes "
        "(idiom/phrasal verb/register/domain), do_not_translate (true for formulae, units, citations, "
        "abbreviations)."
    )


class _LLMBase(TranslationProvider, WordAnalysisProvider):
    is_mock = False

    def translate(self, sentences: list[str], source: Lang, target: Lang,
                  context_title: str | None = None) -> list[str]:
        if source == target or not sentences:
            return list(sentences)
        out: list[str] = []
        # Chunk to keep each request reasonably small.
        for chunk_start in range(0, len(sentences), 40):
            chunk = sentences[chunk_start : chunk_start + 40]
            batch = self._call(translation_prompt(chunk, source, target, context_title),
                               TranslationBatch)
            by_index = {it.index: it.text for it in batch.items}
            if set(by_index) != set(range(len(chunk))):
                raise ProviderError("translation response did not cover every sentence")
            out.extend(by_index[i] for i in range(len(chunk)))
        return out

    def analyze(self, req: WordAnalysisRequest) -> WordAnalysis:
        return self._call(analysis_prompt(req), WordAnalysis)

    def _call(self, prompt: str, schema: type[T]) -> T:  # pragma: no cover - abstract
        raise NotImplementedError


class AnthropicProvider(_LLMBase):
    def __init__(self, settings: Settings):
        import anthropic

        if not settings.anthropic_api_key:
            raise ProviderError("ANTHROPIC_API_KEY is not set")
        self._anthropic = anthropic
        self.client = anthropic.Anthropic(
            api_key=settings.anthropic_api_key, timeout=settings.llm_timeout_seconds
        )
        self.model = settings.anthropic_model
        self.effort = settings.anthropic_effort
        self.fallbacks = settings.anthropic_fallbacks
        self.id = f"anthropic:{self.model}"

    def _call(self, prompt: str, schema: type[T]) -> T:
        extra: dict = {}
        if self.fallbacks:
            extra["extra_headers"] = {"anthropic-beta": "server-side-fallback-2026-07-01"}
            extra["extra_body"] = {"fallbacks": self.fallbacks}
        a = self._anthropic
        try:
            resp = self.client.messages.parse(
                model=self.model,
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
                output_format=schema,
                output_config={"effort": self.effort},
                **extra,
            )
        except a.AuthenticationError as e:
            raise ProviderError(f"Anthropic authentication failed: {e}") from e
        except a.RateLimitError as e:
            raise ProviderError(f"Anthropic rate limit: {e}") from e
        except a.APIStatusError as e:
            raise ProviderError(f"Anthropic API error {e.status_code}: {e}") from e
        except a.APIConnectionError as e:
            raise ProviderError(f"Cannot reach Anthropic API: {e}") from e
        if resp.stop_reason == "refusal":
            raise ProviderError("The model declined this request")
        if resp.parsed_output is None:
            raise ProviderError(f"No structured output (stop_reason={resp.stop_reason})")
        return resp.parsed_output


class OpenAICompatibleProvider(_LLMBase):
    """Local or self-hosted LLMs via an OpenAI-compatible /chat/completions endpoint."""

    def __init__(self, settings: Settings, client: httpx.Client | None = None):
        if not settings.openai_compat_base_url:
            raise ProviderError("MLP_OPENAI_COMPAT_BASE_URL is not set")
        self.base_url = settings.openai_compat_base_url.rstrip("/")
        self.model = settings.openai_compat_model
        self.api_key = settings.openai_compat_api_key
        self.timeout = settings.llm_timeout_seconds
        self.http = client or httpx.Client(timeout=self.timeout)
        self.id = f"openai-compatible:{self.model}"

    def _call(self, prompt: str, schema: type[T]) -> T:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT + "\nRespond with JSON only matching "
                 "this JSON schema:\n" + json.dumps(schema.model_json_schema())},
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        }
        try:
            r = self.http.post(f"{self.base_url}/chat/completions", json=body, headers=headers)
            r.raise_for_status()
            content = r.json()["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
            raise ProviderError(f"OpenAI-compatible endpoint failed: {e}") from e
        try:
            return schema.model_validate_json(_strip_fences(content))
        except ValidationError as e:
            raise ProviderError(f"LLM output failed validation: {e}") from e


def _strip_fences(s: str) -> str:
    s = s.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1] if "\n" in s else s
        s = s.rsplit("```", 1)[0]
    return s.strip()
