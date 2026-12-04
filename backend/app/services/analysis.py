"""Word / phrase analysis orchestration: provider call + local enrichment + cache."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import Alignment, Segment
from ..nlp.tokenizer import tokenize
from ..providers.base import (
    AnalysisEnvelope,
    WordAnalysis,
    WordAnalysisProvider,
    WordAnalysisRequest,
)
from ..tts.registry import get_tts_provider
from .cache import cache_get, cache_key, cache_put

ANALYSIS_VERSION = 2  # bump to invalidate cached analyses after prompt/schema changes


def build_request(db: Session, *, segment_id: int | None, context: str | None, lang: str | None,
                  start: int, end: int) -> tuple[WordAnalysisRequest, Segment | None]:
    seg = None
    if segment_id is not None:
        seg = db.get(Segment, segment_id)
        if seg is None:
            raise LookupError("segment not found")
        if not (seg.char_start <= start < end <= seg.char_end):
            raise ValueError("selection is outside the sentence")
        context, lang = seg.text, seg.lang
        start, end = start - seg.char_start, end - seg.char_start
    if not context or not lang:
        raise ValueError("context and lang are required without segment_id")
    if end > len(context) or start >= end:
        raise ValueError("invalid selection offsets")
    hints = [
        {"surface": t.surface, "lemma": t.lemma, "pos": t.pos, "kind": t.kind,
         **{k: v for k, v in t.features.items() if k != "analyzer"}}
        for t in tokenize(context[start:end], lang)
        if t.kind != "punct"
    ]
    title = seg.document.title if seg is not None else None
    req = WordAnalysisRequest(context=context, lang=lang, start=start, end=end,  # type: ignore[arg-type]
                              document_title=title, token_hints=hints)
    return req, seg


def analyze(db: Session, provider: WordAnalysisProvider, req: WordAnalysisRequest,
            seg: Segment | None = None) -> AnalysisEnvelope:
    params = {"v": ANALYSIS_VERSION, "lang": req.lang, "context": req.context,
              "start": req.start, "end": req.end}
    key = cache_key("word_analysis", provider.id, params)
    cached = cache_get(db, key)
    if cached is not None:
        env = AnalysisEnvelope.model_validate(cached)
        env.cached = True
        return env

    analysis: WordAnalysis = provider.analyze(req)
    sources = {"analysis": provider.id}

    # Local enrichment: IPA from espeak-ng when the provider did not supply one.
    if not analysis.ipa and not analysis.do_not_translate:
        tts = get_tts_provider()
        if tts is not None:
            ipa = tts.ipa(analysis.surface, req.lang)
            if ipa:
                analysis.ipa = ipa
                sources["ipa"] = f"{tts.id} (自動生成・参考)"
    elif analysis.ipa:
        sources["ipa"] = provider.id

    env = AnalysisEnvelope(analysis=analysis, provider=provider.id, is_mock=provider.is_mock,
                           sources=sources)
    cache_put(db, key, "word_analysis", provider.id, env.model_dump())

    # Persist cross-language correspondences (alignment) for the selection.
    if seg is not None and not provider.is_mock:
        for lang, text in analysis.equivalents.model_dump().items():
            if text and lang != req.lang:
                db.add(Alignment(segment_id=seg.id, target_lang=lang,
                                 source_start=seg.char_start + req.start,
                                 source_end=seg.char_start + req.end,
                                 target_text=text, provider=provider.id, is_mock=False))
        db.commit()
    return env
