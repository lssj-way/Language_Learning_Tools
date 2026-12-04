"""SQLAlchemy ORM models.

Design notes (see docs/DECISIONS.md for the full rationale):

* All character offsets (`char_start`, `char_end`) are absolute offsets into
  `documents.raw_text`. This keeps tokens, sentences, occurrences and alignments
  addressable against the original source, and is the hook for PDF ingestion
  (`segments.page` / `segments.bbox` hold the original layout position).
* A *lexeme* (lemma + language + POS) is shared across documents; each place it
  appears is stored separately as an *occurrence* with its own context.
* Only portable column types are used (JSON, String, Integer, Float, DateTime)
  so that migrating from SQLite to PostgreSQL is a connection string change.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator):
    """Stores naive UTC, always returns timezone-aware UTC (portable SQLite/PostgreSQL)."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None and value.tzinfo is not None:
            value = value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    def process_result_value(self, value, dialect):
        if value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class Document(TimestampMixin, Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    source: Mapped[str | None] = mapped_column(String(500))  # 出典 (citation / URL / work)
    source_type: Mapped[str] = mapped_column(String(30), default="text")
    source_lang: Mapped[str] = mapped_column(String(8))
    lang_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    lang_manually_set: Mapped[bool] = mapped_column(Boolean, default=False)
    split_lines: Mapped[bool] = mapped_column(Boolean, default=False)
    raw_text: Mapped[str] = mapped_column(Text)
    meta: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), default=utcnow, onupdate=utcnow
    )

    segments: Mapped[list[Segment]] = relationship(
        back_populates="document", cascade="all, delete-orphan", order_by="Segment.position"
    )


class Segment(Base):
    """A paragraph or a sentence. Sentences point to their paragraph via parent_id."""

    __tablename__ = "segments"
    # paragraph -> sentence rows are also removed by the DB-level ON DELETE CASCADE
    __mapper_args__ = {"confirm_deleted_rows": False}

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("segments.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(16))  # paragraph | sentence
    position: Mapped[int] = mapped_column(Integer)  # order within the document (per kind)
    text: Mapped[str] = mapped_column(Text)
    char_start: Mapped[int] = mapped_column(Integer)
    char_end: Mapped[int] = mapped_column(Integer)
    lang: Mapped[str] = mapped_column(String(8))
    # Layout position for future PDF/EPUB ingestion
    page: Mapped[int | None] = mapped_column(Integer)
    bbox: Mapped[list[float] | None] = mapped_column(JSON)

    document: Mapped[Document] = relationship(back_populates="segments")
    tokens: Mapped[list[Token]] = relationship(
        back_populates="segment", cascade="all, delete-orphan", order_by="Token.position"
    )
    translations: Mapped[list[Translation]] = relationship(
        back_populates="segment", cascade="all, delete-orphan"
    )


class Translation(TimestampMixin, Base):
    __tablename__ = "translations"
    __table_args__ = (UniqueConstraint("segment_id", "target_lang", name="uq_translation_seg_lang"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("segments.id", ondelete="CASCADE"))
    target_lang: Mapped[str] = mapped_column(String(8))
    text: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String(60))
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False)

    segment: Mapped[Segment] = relationship(back_populates="translations")


class Token(Base):
    __tablename__ = "tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("segments.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    surface: Mapped[str] = mapped_column(String(200))
    char_start: Mapped[int] = mapped_column(Integer)
    char_end: Mapped[int] = mapped_column(Integer)
    lemma: Mapped[str | None] = mapped_column(String(200))
    pos: Mapped[str | None] = mapped_column(String(40))
    # word | number | punct | symbol | protected (math/unit/citation/abbr/url)
    kind: Mapped[str] = mapped_column(String(16), default="word")
    features: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    segment: Mapped[Segment] = relationship(back_populates="tokens")


class Lexeme(TimestampMixin, Base):
    __tablename__ = "lexemes"
    __table_args__ = (UniqueConstraint("lang", "lemma", "pos", name="uq_lexeme"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    lang: Mapped[str] = mapped_column(String(8))
    lemma: Mapped[str] = mapped_column(String(300))
    pos: Mapped[str] = mapped_column(String(40), default="")
    is_multiword: Mapped[bool] = mapped_column(Boolean, default=False)
    ipa: Mapped[str | None] = mapped_column(String(300))
    features: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    senses: Mapped[list[Sense]] = relationship(back_populates="lexeme", cascade="all, delete-orphan")
    occurrences: Mapped[list[Occurrence]] = relationship(
        back_populates="lexeme", cascade="all, delete-orphan"
    )
    learning_record: Mapped[LearningRecord | None] = relationship(
        back_populates="lexeme", cascade="all, delete-orphan", uselist=False
    )


class Sense(TimestampMixin, Base):
    __tablename__ = "senses"

    id: Mapped[int] = mapped_column(primary_key=True)
    lexeme_id: Mapped[int] = mapped_column(ForeignKey("lexemes.id", ondelete="CASCADE"))
    definition: Mapped[str] = mapped_column(Text)  # context meaning
    glosses: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)  # {en,de,it,ja}
    provider: Mapped[str] = mapped_column(String(60), default="user")
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False)

    lexeme: Mapped[Lexeme] = relationship(back_populates="senses")


class Occurrence(TimestampMixin, Base):
    __tablename__ = "occurrences"

    id: Mapped[int] = mapped_column(primary_key=True)
    lexeme_id: Mapped[int] = mapped_column(ForeignKey("lexemes.id", ondelete="CASCADE"))
    sense_id: Mapped[int | None] = mapped_column(ForeignKey("senses.id", ondelete="SET NULL"))
    document_id: Mapped[int | None] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL")
    )
    segment_id: Mapped[int | None] = mapped_column(ForeignKey("segments.id", ondelete="SET NULL"))
    surface: Mapped[str] = mapped_column(String(300))
    context_text: Mapped[str] = mapped_column(Text)  # sentence snapshot (survives doc deletion)
    source_label: Mapped[str | None] = mapped_column(String(500))  # 教材の出典 snapshot
    char_start: Mapped[int | None] = mapped_column(Integer)
    char_end: Mapped[int | None] = mapped_column(Integer)

    lexeme: Mapped[Lexeme] = relationship(back_populates="occurrences")
    sense: Mapped[Sense | None] = relationship()


class Alignment(TimestampMixin, Base):
    """Correspondence between a span of a source segment and a span of a translation."""

    __tablename__ = "alignments"

    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("segments.id", ondelete="CASCADE"))
    translation_id: Mapped[int | None] = mapped_column(
        ForeignKey("translations.id", ondelete="CASCADE")
    )
    target_lang: Mapped[str] = mapped_column(String(8))
    source_start: Mapped[int] = mapped_column(Integer)
    source_end: Mapped[int] = mapped_column(Integer)
    target_text: Mapped[str] = mapped_column(Text)
    target_start: Mapped[int | None] = mapped_column(Integer)
    target_end: Mapped[int | None] = mapped_column(Integer)
    score: Mapped[float | None] = mapped_column(Float)
    provider: Mapped[str] = mapped_column(String(60))
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False)


class AudioAsset(TimestampMixin, Base):
    __tablename__ = "audio_assets"

    id: Mapped[int] = mapped_column(primary_key=True)
    cache_key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    text: Mapped[str] = mapped_column(Text)
    lang: Mapped[str] = mapped_column(String(8))
    voice: Mapped[str] = mapped_column(String(80))
    speed: Mapped[float] = mapped_column(Float, default=1.0)
    format: Mapped[str] = mapped_column(String(8))  # mp3 | wav
    provider: Mapped[str] = mapped_column(String(60))
    file_path: Mapped[str] = mapped_column(String(500))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[float | None] = mapped_column(Float)
    scope: Mapped[str] = mapped_column(String(16), default="text")  # word|sentence|paragraph|text
    segment_id: Mapped[int | None] = mapped_column(ForeignKey("segments.id", ondelete="SET NULL"))
    lexeme_id: Mapped[int | None] = mapped_column(ForeignKey("lexemes.id", ondelete="SET NULL"))


class LearningRecord(TimestampMixin, Base):
    __tablename__ = "learning_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    lexeme_id: Mapped[int] = mapped_column(
        ForeignKey("lexemes.id", ondelete="CASCADE"), unique=True
    )
    status: Mapped[str] = mapped_column(String(16), default="new")  # new|learning|review
    review_count: Mapped[int] = mapped_column(Integer, default=0)
    repetitions: Mapped[int] = mapped_column(Integer, default=0)  # consecutive successes (SM-2)
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5)
    interval_days: Mapped[float] = mapped_column(Float, default=0.0)
    proficiency: Mapped[int] = mapped_column(Integer, default=0)  # 0..5
    last_reviewed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    next_review_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)

    lexeme: Mapped[Lexeme] = relationship(back_populates="learning_record")
    events: Mapped[list[ReviewEvent]] = relationship(
        back_populates="record", cascade="all, delete-orphan"
    )


class ReviewEvent(Base):
    __tablename__ = "review_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    learning_record_id: Mapped[int] = mapped_column(
        ForeignKey("learning_records.id", ondelete="CASCADE")
    )
    reviewed_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    grade: Mapped[int] = mapped_column(Integer)  # 0..5
    prev_interval_days: Mapped[float] = mapped_column(Float)
    new_interval_days: Mapped[float] = mapped_column(Float)
    ease_factor: Mapped[float] = mapped_column(Float)

    record: Mapped[LearningRecord] = relationship(back_populates="events")


class ProcessingJob(TimestampMixin, Base):
    __tablename__ = "processing_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_type: Mapped[str] = mapped_column(String(40))  # ingest|translate|analyze|tts
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending|running|done|failed
    document_id: Mapped[int | None] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE")
    )
    params: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    error: Mapped[str | None] = mapped_column(Text)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime())


class AnalysisCache(TimestampMixin, Base):
    """Cache of provider responses keyed by a hash of (kind, provider, params)."""

    __tablename__ = "analysis_cache"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(40))
    provider: Mapped[str] = mapped_column(String(60))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
