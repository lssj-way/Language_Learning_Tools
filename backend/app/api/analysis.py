from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_session
from ..providers.base import AnalysisEnvelope, ProviderError
from ..providers.registry import get_analysis_provider
from ..schemas import AnalyzeRequest
from ..services.analysis import analyze, build_request

router = APIRouter(prefix="/api", tags=["analysis"])


@router.post("/analyze", response_model=AnalysisEnvelope)
def analyze_selection(req: AnalyzeRequest, db: Session = Depends(get_session)) -> AnalysisEnvelope:
    try:
        wreq, seg = build_request(db, segment_id=req.segment_id, context=req.context,
                                  lang=req.lang, start=req.start, end=req.end)
    except LookupError as e:
        raise HTTPException(404, str(e)) from e
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    try:
        return analyze(db, get_analysis_provider(), wreq, seg)
    except ProviderError as e:
        raise HTTPException(502, f"解析プロバイダーのエラー: {e}") from e
