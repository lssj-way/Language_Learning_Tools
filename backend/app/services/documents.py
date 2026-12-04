"""Document ingestion: language detection -> segmentation -> tokenisation -> terms."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Document, ProcessingJob, Segment, Token, Translation, utcnow
from ..nlp.langdetect import detect_language
from ..nlp.segmenter import split_paragraphs, split_sentences
from ..nlp.terms import extract_terms
from ..nlp.tokenizer import tokenize
from ..providers.base import LANGS, ProviderError, TranslationProvider
from ..schemas import (
    DocumentCreate,
    DocumentDetail,
    DocumentSummary,
    ParagraphOut,
    SentenceOut,
    TermOut,
    TokenOut,
    TranslationOut,
)


def create_document(db: Session, data: DocumentCreate) -> Document:
    text = data.text.replace("\r\n", "\n").replace("\r", "\n")
    if data.source_lang:
        lang, conf, manual = data.source_lang, 1.0, True
    else:
        det = detect_language(text)
        lang, conf, manual = det.lang, det.confidence, False
    split_lines = data.split_lines if data.split_lines is not None else data.source_type == "lyrics"
    doc = Document(
        title=data.title.strip(), source=data.source, source_type=data.source_type,
        source_lang=lang, lang_confidence=conf, lang_manually_set=manual,
        split_lines=split_lines, raw_text=text, meta={},
    )
    db.add(doc)
    db.flush()
    job = ProcessingJob(job_type="ingest", status="running", document_id=doc.id,
                        params={"lang": lang})
    db.add(job)
    _segment(db, doc)
    job.status, job.finished_at = "done", utcnow()
    db.commit()
    db.refresh(doc)
    return doc


def resegment(db: Session, doc: Document) -> None:
    for seg in list(doc.segments):
        db.delete(seg)
    db.flush()
    db.expire(doc, ["segments"])
    _segment(db, doc)


def _segment(db: Session, doc: Document) -> None:
    text = doc.raw_text
    sent_pos = 0
    for p_idx, para in enumerate(split_paragraphs(text)):
        p = Segment(document_id=doc.id, kind="paragraph", position=p_idx, text=para.text,
                    char_start=para.start, char_end=para.end, lang=doc.source_lang)
        db.add(p)
        db.flush()
        for sent in split_sentences(para.text, doc.source_lang, base=para.start,
                                    split_lines=doc.split_lines):
            s = Segment(document_id=doc.id, parent_id=p.id, kind="sentence", position=sent_pos,
                        text=sent.text, char_start=sent.start, char_end=sent.end,
                        lang=doc.source_lang)
            sent_pos += 1
            db.add(s)
            db.flush()
            for t_idx, tok in enumerate(tokenize(sent.text, doc.source_lang, base=sent.start)):
                db.add(Token(segment_id=s.id, position=t_idx, surface=tok.surface,
                             char_start=tok.start, char_end=tok.end, lemma=tok.lemma,
                             pos=tok.pos, kind=tok.kind, features=tok.features))


def load_document(db: Session, doc_id: int) -> Document | None:
    stmt = (
        select(Document)
        .where(Document.id == doc_id)
        .options(
            selectinload(Document.segments).selectinload(Segment.tokens),
            selectinload(Document.segments).selectinload(Segment.translations),
        )
    )
    return db.scalars(stmt).first()


def sentences_of(doc: Document) -> list[Segment]:
    return sorted((s for s in doc.segments if s.kind == "sentence"), key=lambda s: s.position)


def summarize(doc: Document) -> DocumentSummary:
    sents = sentences_of(doc)
    langs = sorted({t.target_lang for s in sents for t in s.translations})
    return DocumentSummary(
        id=doc.id, title=doc.title, source=doc.source, source_type=doc.source_type,
        source_lang=doc.source_lang, lang_confidence=doc.lang_confidence,
        lang_manually_set=doc.lang_manually_set, created_at=doc.created_at,
        updated_at=doc.updated_at, sentence_count=len(sents),
        preview=doc.raw_text[:160], translated_langs=langs,
    )


def to_detail(doc: Document) -> DocumentDetail:
    paragraphs: list[ParagraphOut] = []
    paras = sorted((s for s in doc.segments if s.kind == "paragraph"), key=lambda s: s.position)
    sents = sentences_of(doc)
    for p in paras:
        out_sents = []
        for s in (x for x in sents if x.parent_id == p.id):
            terms = extract_terms(s.text, doc.source_lang, base=s.char_start)
            out_sents.append(SentenceOut(
                id=s.id, position=s.position, text=s.text, char_start=s.char_start,
                char_end=s.char_end,
                tokens=[TokenOut.model_validate(t) for t in s.tokens],
                terms=[TermOut(start=t.start, end=t.end, text=t.text, source=t.source,
                               abbr=t.abbr) for t in terms],
                translations={t.target_lang: TranslationOut.model_validate(t)
                              for t in s.translations},
            ))
        paragraphs.append(ParagraphOut(id=p.id, position=p.position, char_start=p.char_start,
                                       char_end=p.char_end, sentences=out_sents))
    summary = summarize(doc)
    return DocumentDetail(**summary.model_dump(), raw_text=doc.raw_text,
                          split_lines=doc.split_lines, paragraphs=paragraphs)


def translate_document(db: Session, doc: Document, target: str, provider: TranslationProvider,
                       force: bool = False) -> tuple[int, int]:
    """Translate all sentences of `doc` into `target`. Returns (translated, reused)."""
    assert target in LANGS
    sents = sentences_of(doc)
    todo = []
    reused = 0
    for s in sents:
        existing = next((t for t in s.translations if t.target_lang == target), None)
        if existing and not force and existing.provider == provider.id:
            reused += 1
            continue
        todo.append((s, existing))
    if not todo:
        return 0, reused
    job = ProcessingJob(job_type="translate", status="running", document_id=doc.id,
                        params={"target": target, "provider": provider.id, "count": len(todo)})
    db.add(job)
    db.commit()
    try:
        texts = provider.translate([s.text for s, _ in todo], doc.source_lang, target, doc.title)  # type: ignore[arg-type]
    except ProviderError as e:
        job.status, job.error, job.finished_at = "failed", str(e), utcnow()
        db.commit()
        raise
    is_mock = provider.is_mock and doc.source_lang != target
    for (s, existing), txt in zip(todo, texts, strict=True):
        if existing:
            existing.text, existing.provider, existing.is_mock = txt, provider.id, is_mock
        else:
            db.add(Translation(segment_id=s.id, target_lang=target, text=txt,
                               provider=provider.id, is_mock=is_mock))
    job.status, job.finished_at = "done", utcnow()
    job.result = {"translated": len(todo)}
    db.commit()
    return len(todo), reused
