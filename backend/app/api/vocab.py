from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import LearningRecord, Lexeme
from ..schemas import LearningOut, ReviewGrade, ReviewStats, VocabCreate, VocabOut
from ..services import vocab as svc

router = APIRouter(prefix="/api", tags=["vocabulary"])


def _out(lex: Lexeme) -> VocabOut:
    return VocabOut(
        id=lex.id, lang=lex.lang, lemma=lex.lemma, pos=lex.pos, is_multiword=lex.is_multiword,
        ipa=lex.ipa, created_at=lex.created_at, senses=lex.senses,  # type: ignore[arg-type]
        occurrences=sorted(lex.occurrences, key=lambda o: o.created_at, reverse=True),  # type: ignore[arg-type]
        learning=LearningOut.model_validate(lex.learning_record) if lex.learning_record else None,
    )


@router.post("/vocab", response_model=VocabOut, status_code=201)
def add(data: VocabCreate, db: Session = Depends(get_session)) -> VocabOut:
    if data.segment_id is None and not data.context_text:
        data.context_text = data.surface
    return _out(svc.add_vocab(db, data))


@router.get("/vocab", response_model=list[VocabOut])
def list_(lang: str | None = None, q: str | None = None,
          db: Session = Depends(get_session)) -> list[VocabOut]:
    return [_out(x) for x in svc.list_vocab(db, lang, q)]


@router.get("/vocab/{lexeme_id}", response_model=VocabOut)
def get(lexeme_id: int, db: Session = Depends(get_session)) -> VocabOut:
    lex = svc.get_vocab(db, lexeme_id)
    if lex is None:
        raise HTTPException(404, "not found")
    return _out(lex)


@router.delete("/vocab/{lexeme_id}", status_code=204)
def delete(lexeme_id: int, db: Session = Depends(get_session)) -> None:
    lex = db.get(Lexeme, lexeme_id)
    if lex is None:
        raise HTTPException(404, "not found")
    db.delete(lex)
    db.commit()


@router.get("/review/due", response_model=list[VocabOut])
def due(limit: int = 20, db: Session = Depends(get_session)) -> list[VocabOut]:
    return [_out(r.lexeme) for r in svc.due_records(db, limit)]


@router.get("/review/stats", response_model=ReviewStats)
def stats(db: Session = Depends(get_session)) -> ReviewStats:
    return svc.review_stats(db)


@router.post("/review/{record_id}", response_model=LearningOut)
def review(record_id: int, body: ReviewGrade, db: Session = Depends(get_session)) -> LearningOut:
    rec = db.get(LearningRecord, record_id)
    if rec is None:
        raise HTTPException(404, "not found")
    return LearningOut.model_validate(svc.grade_record(db, rec, body.grade))
