"""Content-addressed cache for provider responses (avoids duplicate API calls)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from sqlalchemy.orm import Session

from ..models import AnalysisCache


def cache_key(kind: str, provider: str, params: dict[str, Any]) -> str:
    blob = json.dumps({"k": kind, "p": provider, "params": params}, sort_keys=True,
                      ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def cache_get(db: Session, key: str) -> dict[str, Any] | None:
    row = db.get(AnalysisCache, key)
    return row.payload if row else None


def cache_put(db: Session, key: str, kind: str, provider: str, payload: dict[str, Any]) -> None:
    row = db.get(AnalysisCache, key)
    if row:
        row.payload = payload
    else:
        db.add(AnalysisCache(key=key, kind=kind, provider=provider, payload=payload))
    db.commit()
