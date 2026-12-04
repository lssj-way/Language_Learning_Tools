"""API request/response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .providers.base import Lang

SourceType = Literal["text", "paper", "news", "book", "chat", "lyrics", "other"]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------- documents --

class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    text: str = Field(min_length=1, max_length=200_000)
    source: str | None = None
    source_type: SourceType = "text"
    source_lang: Lang | None = None  # None -> auto detect
    split_lines: bool | None = None  # None -> True for lyrics


class DocumentUpdate(BaseModel):
    title: str | None = None
    source: str | None = None
    source_lang: Lang | None = None  # manual correction -> re-segment


class TokenOut(ORM):
    id: int
    surface: str
    char_start: int
    char_end: int
    lemma: str | None
    pos: str | None
    kind: str
    features: dict[str, Any]


class TermOut(BaseModel):
    start: int
    end: int
    text: str
    source: str
    abbr: str | None = None


class TranslationOut(ORM):
    target_lang: str
    text: str
    provider: str
    is_mock: bool


class SentenceOut(BaseModel):
    id: int
    position: int
    text: str
    char_start: int
    char_end: int
    tokens: list[TokenOut]
    terms: list[TermOut]
    translations: dict[str, TranslationOut]


class ParagraphOut(BaseModel):
    id: int
    position: int
    char_start: int
    char_end: int
    sentences: list[SentenceOut]


class DocumentSummary(ORM):
    id: int
    title: str
    source: str | None
    source_type: str
    source_lang: str
    lang_confidence: float
    lang_manually_set: bool
    created_at: datetime
    updated_at: datetime
    sentence_count: int = 0
    preview: str = ""
    translated_langs: list[str] = []


class DocumentDetail(DocumentSummary):
    raw_text: str
    split_lines: bool
    paragraphs: list[ParagraphOut]


class TranslateRequest(BaseModel):
    target_lang: Lang
    force: bool = False


class TranslateResult(BaseModel):
    target_lang: str
    provider: str
    is_mock: bool
    translated: int
    cached: int


class DetectRequest(BaseModel):
    text: str


class DetectResult(BaseModel):
    lang: str
    confidence: float
    scores: dict[str, float]


# ----------------------------------------------------------------- analysis --

class AnalyzeRequest(BaseModel):
    """Either point at a stored sentence (segment_id) or pass ad-hoc context."""

    segment_id: int | None = None
    context: str | None = None
    lang: Lang | None = None
    # offsets: absolute document offsets when segment_id is given, otherwise
    # offsets inside `context`.
    start: int = Field(ge=0)
    end: int = Field(gt=0)


# -------------------------------------------------------------------- audio --

class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    lang: Lang
    voice: str | None = None
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    format: Literal["mp3", "wav"] = "mp3"
    scope: Literal["word", "sentence", "paragraph", "text"] = "text"
    segment_id: int | None = None


class AudioAssetOut(ORM):
    id: int
    text: str
    lang: str
    voice: str
    speed: float
    format: str
    provider: str
    size_bytes: int
    duration_seconds: float | None
    scope: str
    created_at: datetime
    url: str = ""
    cached: bool = False


class ZipRequest(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=500)


# --------------------------------------------------------------- vocabulary --

class VocabCreate(BaseModel):
    lang: Lang
    lemma: str = Field(min_length=1, max_length=300)
    surface: str = Field(min_length=1, max_length=300)
    pos: str = ""
    is_multiword: bool = False
    context_meaning: str = ""
    glosses: dict[str, str] = Field(default_factory=dict)
    ipa: str | None = None
    provider: str = "user"
    is_mock: bool = False
    segment_id: int | None = None
    context_text: str | None = None  # required when segment_id is absent
    char_start: int | None = None
    char_end: int | None = None


class OccurrenceOut(ORM):
    id: int
    surface: str
    context_text: str
    source_label: str | None
    document_id: int | None
    segment_id: int | None
    char_start: int | None
    char_end: int | None
    created_at: datetime


class SenseOut(ORM):
    id: int
    definition: str
    glosses: dict[str, str]
    provider: str
    is_mock: bool


class LearningOut(ORM):
    id: int
    status: str
    review_count: int
    repetitions: int
    ease_factor: float
    interval_days: float
    proficiency: int
    last_reviewed_at: datetime | None
    next_review_at: datetime


class VocabOut(ORM):
    id: int
    lang: str
    lemma: str
    pos: str
    is_multiword: bool
    ipa: str | None
    created_at: datetime
    senses: list[SenseOut]
    occurrences: list[OccurrenceOut]
    learning: LearningOut | None


class ReviewGrade(BaseModel):
    grade: int = Field(ge=0, le=5)


class ReviewStats(BaseModel):
    total: int
    due: int
    new: int
    reviewed_today: int
    by_lang: dict[str, int]
