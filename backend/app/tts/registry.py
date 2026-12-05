from __future__ import annotations

from functools import lru_cache

from ..config import get_settings
from .base import TTSProvider
from .espeak import EspeakTTS
from .macos_say import MacSayTTS
from .multi import MultiEngineTTS
from .piper import PiperTTS

_override: TTSProvider | None = None


def set_tts_provider(p: TTSProvider | None) -> None:
    global _override
    _override = p


def build_engine(name: str) -> TTSProvider | None:
    s = get_settings()
    if name == "piper":
        return PiperTTS(s.resolved_piper_voices_dir)
    if name in ("say", "macos-say"):
        return MacSayTTS(s.say_binary)
    if name in ("espeak", "espeak-ng"):
        return EspeakTTS(s.espeak_binary)
    return None


@lru_cache
def _default() -> TTSProvider | None:
    s = get_settings()
    if s.tts_provider == "none":
        return None
    names = [n.strip() for n in s.tts_engines.split(",") if n.strip()] if s.tts_provider == "auto" \
        else [s.tts_provider]
    engines = [e for e in (build_engine(n) for n in names) if e is not None]
    espeak = next((e for e in engines if isinstance(e, EspeakTTS)), None) or EspeakTTS(s.espeak_binary)
    p = MultiEngineTTS(engines, ipa_engine=espeak)
    return p if p.available() else None


def reset_tts_cache() -> None:
    """Re-scan engines and voices (e.g. after downloading Piper models)."""
    _default.cache_clear()


def get_tts_provider() -> TTSProvider | None:
    return _override if _override is not None else _default()
