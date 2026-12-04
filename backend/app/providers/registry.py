"""Chooses concrete providers from settings. The rest of the app depends only on
the abstract interfaces in `base.py`, so providers are swappable."""

from __future__ import annotations

from functools import lru_cache

from ..config import Settings, get_settings
from .base import TranslationProvider, WordAnalysisProvider
from .mock import MockTranslationProvider, MockWordAnalysisProvider


def resolve_llm_kind(settings: Settings) -> str:
    kind = settings.llm_provider
    if kind == "auto":
        if settings.anthropic_api_key:
            return "anthropic"
        if settings.openai_compat_base_url:
            return "openai_compatible"
        return "mock"
    return kind


@lru_cache
def _build(kind: str):
    settings = get_settings()
    if kind == "anthropic":
        from .llm import AnthropicProvider

        p = AnthropicProvider(settings)
        return p, p
    if kind == "openai_compatible":
        from .llm import OpenAICompatibleProvider

        p = OpenAICompatibleProvider(settings)
        return p, p
    return MockTranslationProvider(), MockWordAnalysisProvider()


_override: tuple[TranslationProvider, WordAnalysisProvider] | None = None


def set_providers(translation: TranslationProvider, analysis: WordAnalysisProvider) -> None:
    """Test hook / runtime override."""
    global _override
    _override = (translation, analysis)


def clear_override() -> None:
    global _override
    _override = None


def get_translation_provider() -> TranslationProvider:
    if _override:
        return _override[0]
    return _build(resolve_llm_kind(get_settings()))[0]


def get_analysis_provider() -> WordAnalysisProvider:
    if _override:
        return _override[1]
    return _build(resolve_llm_kind(get_settings()))[1]
