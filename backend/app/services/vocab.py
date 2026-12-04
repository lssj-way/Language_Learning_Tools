"""Vocabulary (word book) and review logic."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..models import LearningRecord, Lexeme, Occurrence, ReviewEvent, Segment, Sense, utcnow
from ..schemas import ReviewStats, VocabCreate
from .srs import SrsState, next_due, proficiency, sm2


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def add_vocab(db: Session, data: VocabCreate) -> Lexeme:
    """Register a word. The lexeme is shared across documents; each call adds a
    new occurrence (context) unless the identical occurrence already exists."""
    lex = db.scalars(select(Lexeme).where(Lexeme.lang == data.lang, Lexeme.lemma == data.lemma,
                                          Lexeme.pos == data.pos)).first()
    if lex is None:
        lex = Lexeme(lang=data.lang, lemma=data.lemma, pos=data.pos,
                     is_multiword=data.is_multiword, ipa=data.ipa, features={})
        db.add(lex)
        db.flush()
    elif data.ipa and not lex.ipa:
        lex.ipa = data.ipa

    sense = None
    if data.context_meaning or data.glosses:
        sense = next((s for s in lex.senses if s.definition == data.context_meaning), None)
        if sense is None:
            sense = Sense(lexeme_id=lex.id, definition=data.context_meaning,
                          glosses=data.glosses, provider=data.provider, is_mock=data.is_mock)
            db.add(sense)
            db.flush()

    seg = db.get(Segment, data.segment_id) if data.segment_id else None
    context = seg.text if seg else (data.context_text or data.surface)
    source_label = None
    doc_id = None
    if seg:
        doc = seg.document
        doc_id = doc.id
        source_label = doc.title + (f" — {doc.source}" if doc.source else "")
    dup = db.scalars(select(Occurrence).where(
        Occurrence.lexeme_id == lex.id, Occurrence.segment_id == (seg.id if seg else None),
        Occurrence.char_start == data.char_start, Occurrence.context_text == context)).first()
    if dup is None:
        db.add(Occurrence(lexeme_id=lex.id, sense_id=sense.id if sense else None,
                          document_id=doc_id, segment_id=seg.id if seg else None,
                          surface=data.surface, context_text=context, source_label=source_label,
                          char_start=data.char_start, char_end=data.char_end))
    if lex.learning_record is None:
        lex.learning_record = LearningRecord(lexeme_id=lex.id, next_review_at=utcnow())
    db.commit()
    db.expire(lex)
    return get_vocab(db, lex.id)  # type: ignore[return-value]


def _vocab_query():
    return select(Lexeme).options(
        selectinload(Lexeme.senses), selectinload(Lexeme.occurrences),
        selectinload(Lexeme.learning_record),
    )


def get_vocab(db: Session, lexeme_id: int) -> Lexeme | None:
    return db.scalars(_vocab_query().where(Lexeme.id == lexeme_id)).first()


def list_vocab(db: Session, lang: str | None = None, q: str | None = None) -> list[Lexeme]:
    stmt = _vocab_query().order_by(Lexeme.created_at.desc())
    if lang:
        stmt = stmt.where(Lexeme.lang == lang)
    if q:
        stmt = stmt.where(Lexeme.lemma.ilike(f"%{q}%"))
    return list(db.scalars(stmt))


def due_records(db: Session, limit: int = 20, now: datetime | None = None) -> list[LearningRecord]:
    now = now or utcnow()
    stmt = (select(LearningRecord)
            .where(LearningRecord.next_review_at <= now)
            .order_by(LearningRecord.next_review_at)
            .limit(limit)
            .options(selectinload(LearningRecord.lexeme).selectinload(Lexeme.senses),
                     selectinload(LearningRecord.lexeme).selectinload(Lexeme.occurrences)))
    return list(db.scalars(stmt))


def grade_record(db: Session, rec: LearningRecord, grade: int,
                 now: datetime | None = None) -> LearningRecord:
    now = now or utcnow()
    prev = SrsState(rec.repetitions, rec.ease_factor, rec.interval_days)
    new = sm2(prev, grade)
    db.add(ReviewEvent(learning_record_id=rec.id, reviewed_at=now, grade=grade,
                       prev_interval_days=prev.interval_days, new_interval_days=new.interval_days,
                       ease_factor=new.ease_factor))
    rec.repetitions, rec.ease_factor, rec.interval_days = (new.repetitions, new.ease_factor,
                                                           new.interval_days)
    rec.review_count += 1
    rec.last_reviewed_at = now
    rec.next_review_at = next_due(now, new.interval_days)
    rec.proficiency = proficiency(new)
    rec.status = "learning" if new.repetitions < 2 else "review"
    db.commit()
    db.refresh(rec)
    return rec


def review_stats(db: Session, now: datetime | None = None) -> ReviewStats:
    now = now or utcnow()
    total = db.scalar(select(func.count(LearningRecord.id))) or 0
    due = db.scalar(select(func.count(LearningRecord.id))
                    .where(LearningRecord.next_review_at <= now)) or 0
    new = db.scalar(select(func.count(LearningRecord.id))
                    .where(LearningRecord.status == "new")) or 0
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today = db.scalar(select(func.count(ReviewEvent.id))
                      .where(ReviewEvent.reviewed_at >= start_of_day)) or 0
    by_lang = dict(db.execute(select(Lexeme.lang, func.count(Lexeme.id))
                              .group_by(Lexeme.lang)).all())
    return ReviewStats(total=total, due=due, new=new, reviewed_today=today, by_lang=by_lang)
