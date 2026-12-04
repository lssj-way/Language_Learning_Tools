from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..db import get_session
from ..models import Document, Segment
from ..nlp.langdetect import detect_language
from ..providers.base import ProviderError
from ..providers.registry import get_translation_provider
from ..schemas import (
    DetectRequest,
    DetectResult,
    DocumentCreate,
    DocumentDetail,
    DocumentSummary,
    DocumentUpdate,
    TranslateRequest,
    TranslateResult,
)
from ..services import documents as svc

router = APIRouter(prefix="/api", tags=["documents"])


@router.post("/detect-language", response_model=DetectResult)
def detect(req: DetectRequest) -> DetectResult:
    d = detect_language(req.text)
    return DetectResult(lang=d.lang, confidence=d.confidence, scores=d.scores)


@router.get("/documents", response_model=list[DocumentSummary])
def list_documents(db: Session = Depends(get_session)) -> list[DocumentSummary]:
    docs = db.scalars(
        select(Document).order_by(Document.updated_at.desc())
        .options(selectinload(Document.segments).selectinload(Segment.translations))
    ).all()
    return [svc.summarize(d) for d in docs]


@router.post("/documents", response_model=DocumentDetail, status_code=201)
def create_document(data: DocumentCreate, db: Session = Depends(get_session)) -> DocumentDetail:
    if not data.text.strip():
        raise HTTPException(422, "text is empty")
    doc = svc.create_document(db, data)
    return svc.to_detail(svc.load_document(db, doc.id))  # type: ignore[arg-type]


def _get(db: Session, doc_id: int) -> Document:
    doc = svc.load_document(db, doc_id)
    if doc is None:
        raise HTTPException(404, "document not found")
    return doc


@router.get("/documents/{doc_id}", response_model=DocumentDetail)
def get_document(doc_id: int, db: Session = Depends(get_session)) -> DocumentDetail:
    return svc.to_detail(_get(db, doc_id))


@router.patch("/documents/{doc_id}", response_model=DocumentDetail)
def update_document(doc_id: int, data: DocumentUpdate,
                    db: Session = Depends(get_session)) -> DocumentDetail:
    doc = _get(db, doc_id)
    if data.title is not None:
        doc.title = data.title
    if data.source is not None:
        doc.source = data.source
    if data.source_lang is not None:
        changed = data.source_lang != doc.source_lang
        doc.source_lang = data.source_lang
        doc.lang_manually_set = True
        doc.lang_confidence = 1.0
        if changed:
            svc.resegment(db, doc)
    db.commit()
    db.expire_all()
    return svc.to_detail(_get(db, doc_id))


@router.delete("/documents/{doc_id}", status_code=204)
def delete_document(doc_id: int, db: Session = Depends(get_session)) -> None:
    doc = db.get(Document, doc_id)
    if doc is None:
        raise HTTPException(404, "document not found")
    db.delete(doc)
    db.commit()


@router.post("/documents/{doc_id}/translate", response_model=TranslateResult)
def translate(doc_id: int, req: TranslateRequest,
              db: Session = Depends(get_session)) -> TranslateResult:
    doc = _get(db, doc_id)
    provider = get_translation_provider()
    try:
        n, reused = svc.translate_document(db, doc, req.target_lang, provider, req.force)
    except ProviderError as e:
        raise HTTPException(502, f"翻訳プロバイダーのエラー: {e}") from e
    return TranslateResult(target_lang=req.target_lang, provider=provider.id,
                           is_mock=provider.is_mock and req.target_lang != doc.source_lang,
                           translated=n, cached=reused)
