from __future__ import annotations

from functools import lru_cache

from ..config import get_settings
from .base import TTSProvider
from .espeak import EspeakTTS

_override: TTSProvider | None = None


def set_tts_provider(p: TTSProvider | None) -> None:
    global _override
    _override = p


@lru_cache
def _default() -> TTSProvider | None:
    s = get_settings()
    if s.tts_provider == "none":
        return None
    p = EspeakTTS(s.espeak_binary)
    return p if p.available() else None


def get_tts_provider() -> TTSProvider | None:
    return _override if _override is not None else _default()
