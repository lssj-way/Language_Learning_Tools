"""Piper provider: local, free neural TTS (VITS models run with ONNX Runtime).

Much smoother and more natural than espeak-ng for English, German and Italian.
Voice models are not bundled: download them once with `scripts/setup_piper.sh`
(or drop any `*.onnx` + `*.onnx.json` pair into `MLP_PIPER_VOICES_DIR`).
Piper has no official Japanese voice, so Japanese falls through to the next
engine (macOS `say`, then espeak-ng) unless you add a Japanese Piper model.
"""

from __future__ import annotations

import io
import json
import logging
import threading
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .base import TTSError, TTSProvider, Voice

_LOGGER = logging.getLogger(__name__)

# Piper language codes look like "en_US", "de_DE", "it_IT", "ja_JP".
_LANG_PREFIX = {"en": "en", "de": "de", "it": "it", "ja": "ja"}
_QUALITY_RANK = {"high": 0, "medium": 1, "low": 2, "x_low": 3}
# Voices that sound best for learners first (clear, neutral reading voices).
_PREFERRED = ["en_US-lessac", "en_GB-alba", "de_DE-thorsten", "it_IT-paola", "it_IT-riccardo"]


@dataclass
class _Model:
    id: str
    path: Path
    lang: str  # our 2-letter code
    locale: str  # e.g. en_US
    speaker: str
    quality: str


def _piper_api() -> Any | None:
    try:
        import piper_tts  # noqa: F401
        from piper_tts import PiperVoice, SynthesisConfig
    except Exception:  # pragma: no cover - depends on the install
        return None
    return PiperVoice, SynthesisConfig


def _describe(onnx: Path) -> _Model | None:
    cfg_path = onnx.with_name(onnx.name + ".json")
    if not cfg_path.exists():
        return None
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    locale = (cfg.get("language") or {}).get("code") or (cfg.get("espeak") or {}).get("voice") or ""
    lang, _, region = locale.replace("-", "_").partition("_")
    lang = lang.lower()
    locale = f"{lang}_{region.upper()}" if region else lang
    if lang not in _LANG_PREFIX:
        return None
    stem = onnx.name[: -len(".onnx")]
    parts = stem.split("-")
    speaker = (cfg.get("dataset") or (parts[-2] if len(parts) >= 3 else stem)).replace("_", " ")
    quality = (cfg.get("audio") or {}).get("quality") or (parts[-1] if len(parts) > 2 else "")
    return _Model(id=stem, path=onnx, lang=lang, locale=locale, speaker=speaker, quality=quality)


def _rank(m: _Model) -> tuple:
    pref = next((i for i, p in enumerate(_PREFERRED) if m.id.startswith(p)), len(_PREFERRED))
    return (pref, _QUALITY_RANK.get(m.quality, 9), m.id)


class PiperTTS(TTSProvider):
    id = "piper"
    can_generate_files = True

    def __init__(self, voices_dir: Path):
        self.voices_dir = Path(voices_dir)
        self._api = _piper_api()
        self._loaded: dict[str, Any] = {}
        self._lock = threading.Lock()
        self._models = self._scan()

    def _scan(self) -> dict[str, _Model]:
        if not self.voices_dir.is_dir():
            return {}
        found = (_describe(p) for p in sorted(self.voices_dir.rglob("*.onnx")))
        return {m.id: m for m in sorted((m for m in found if m), key=_rank)}

    def available(self) -> bool:
        return self._api is not None and bool(self._models)

    def languages(self) -> set[str]:
        return {m.lang for m in self._models.values()}

    def voices(self, lang: str) -> list[Voice]:
        return [Voice(id=m.id, name=f"Piper（自然） — {m.speaker} ({m.locale}, {m.quality})",
                      lang=lang, engine=self.id)
                for m in self._models.values() if m.lang == lang]

    def _voice(self, model: _Model) -> Any:
        with self._lock:
            if model.id not in self._loaded:
                piper_voice, _ = self._api
                self._loaded[model.id] = piper_voice.load(model.path)
            return self._loaded[model.id]

    def synthesize_wav(self, text: str, lang: str, voice: str | None, speed: float) -> bytes:
        if self._api is None:
            raise TTSError("piper-tts is not installed (run `uv sync` in backend/)")
        model = self._models.get(voice or "") or next(
            (m for m in self._models.values() if m.lang == lang), None)
        if model is None:
            raise TTSError(f"no Piper voice installed for '{lang}'")
        _, synthesis_config = self._api
        # length_scale > 1 is slower; keep a short pause between sentences for clarity.
        cfg = synthesis_config(length_scale=1.0 / max(0.5, min(2.0, speed)), sentence_silence=0.25)
        buf = io.BytesIO()
        try:
            pv = self._voice(model)
            with wave.open(buf, "wb") as wf:
                pv.synthesize_wav(text, wf, syn_config=cfg)
        except Exception as e:  # onnxruntime / phonemizer errors
            _LOGGER.exception("Piper synthesis failed")
            raise TTSError(f"Piper failed: {e}") from e
        return buf.getvalue()
