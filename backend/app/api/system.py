from __future__ import annotations

import shutil

from fastapi import APIRouter

from ..config import get_settings
from ..providers.base import LANGS
from ..providers.registry import get_analysis_provider, get_translation_provider, resolve_llm_kind
from ..tts.registry import get_tts_provider

router = APIRouter(prefix="/api", tags=["system"])


def _default_engine(tts, lang: str) -> str | None:
    voices = tts.voices(lang)
    return voices[0].engine if voices else None


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/system/status")
def status() -> dict:
    s = get_settings()
    tr, an, tts = get_translation_provider(), get_analysis_provider(), get_tts_provider()
    return {
        "app": "Multilingual Learning Platform",
        "version": "0.1.0",
        "llm": {
            "configured_kind": s.llm_provider,
            "resolved_kind": resolve_llm_kind(s),
            "translation_provider": tr.id,
            "analysis_provider": an.id,
            "is_mock": tr.is_mock or an.is_mock,
        },
        "tts": {
            "provider": tts.id if tts else None,
            "can_generate_files": bool(tts and tts.can_generate_files),
            # engine used by default for each language (the first voice in /api/tts/voices)
            "engines": {lang: _default_engine(tts, lang) for lang in LANGS} if tts else {},
            "ffmpeg": shutil.which(s.ffmpeg_binary) is not None,
            "formats": (["wav", "mp3"] if shutil.which(s.ffmpeg_binary) else ["wav"]) if tts else [],
        },
        "languages": ["en", "de", "it", "ja"],
        "database": s.resolved_database_url.split("://")[0],
    }
