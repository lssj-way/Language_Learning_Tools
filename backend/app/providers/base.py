"""Provider interfaces and the Pydantic models that validate every AI output.

Every provider (mock, Anthropic, OpenAI-compatible/local LLM) returns these
models. LLM responses are parsed *into* them, so malformed AI output fails
validation instead of leaking into the database or UI.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel, Field

Lang = Literal["en", "de", "it", "ja"]
LANGS: tuple[Lang, ...] = ("en", "de", "it", "ja")
LANG_NAMES = {"en": "English", "de": "German", "it": "Italian", "ja": "Japanese"}


# --------------------------------------------------------------- outputs ---

class TranslatedItem(BaseModel):
    index: int = Field(description="Index of the input sentence")
    text: str = Field(description="Translation of that sentence")


class TranslationBatch(BaseModel):
    items: list[TranslatedItem]


class Meanings(BaseModel):
    en: str = ""
    de: str = ""
    it: str = ""
    ja: str = ""


class Example(BaseModel):
    text: str
    translation: str = ""


class GrammarFeature(BaseModel):
    name: str = Field(description="e.g. case, gender, number, tense, mood, person, conjugation")
    value: str


class WordAnalysis(BaseModel):
    """Analysis of a selected word or multi-word expression in its context."""

    surface: str
    lemma: str
    pos: str = Field(description="Universal POS tag, or PHRASE / TERM for multi-word units")
    is_multiword: bool = False
    context_meaning: str = Field(description="Meaning in this specific context, explained in Japanese")
    meanings: Meanings = Field(description="Contextually appropriate equivalent in each language")
    equivalents: Meanings = Field(
        default_factory=Meanings,
        description="The expression that corresponds to the selection in a translation of the sentence",
    )
    ipa: str | None = None
    grammar: list[GrammarFeature] = Field(default_factory=list)
    examples: list[Example] = Field(default_factory=list)
    notes: str | None = Field(default=None, description="Idioms, phrasal verbs, register, domain")
    do_not_translate: bool = False


class AnalysisEnvelope(BaseModel):
    """What the API returns: the analysis plus provenance."""

    analysis: WordAnalysis
    provider: str
    is_mock: bool
    cached: bool = False
    sources: dict[str, str] = Field(
        default_factory=dict, description="Which subsystem produced each field (e.g. ipa: espeak-ng)"
    )


# ------------------------------------------------------------- requests ---

class WordAnalysisRequest(BaseModel):
    context: str = Field(description="The sentence the selection appears in")
    lang: Lang
    start: int = Field(ge=0, description="Selection start offset inside `context`")
    end: int = Field(gt=0)
    document_title: str | None = None
    token_hints: list[dict] = Field(default_factory=list)  # local tokenizer output for the span

    @property
    def selection(self) -> str:
        return self.context[self.start : self.end]


# ------------------------------------------------------------ interfaces ---

class TranslationProvider(ABC):
    id: str
    is_mock: bool = False

    @abstractmethod
    def translate(self, sentences: list[str], source: Lang, target: Lang,
                  context_title: str | None = None) -> list[str]:
        """Translate sentences, preserving order and count."""


class WordAnalysisProvider(ABC):
    id: str
    is_mock: bool = False

    @abstractmethod
    def analyze(self, req: WordAnalysisRequest) -> WordAnalysis: ...


class ProviderError(RuntimeError):
    """Raised when an external provider fails or returns invalid output."""
