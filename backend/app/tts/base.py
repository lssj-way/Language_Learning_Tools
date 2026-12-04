"""TTS provider interface.

A server TTS provider *generates audio files* (WAV bytes); conversion to MP3 is
done by FFmpeg in `services/audio.py`. Browser speech synthesis lives only in
the frontend and is never presented as a file-producing engine.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from pydantic import BaseModel


class Voice(BaseModel):
    id: str
    name: str
    lang: str
    gender: str | None = None


class TTSProvider(ABC):
    id: str
    can_generate_files: bool = True

    @abstractmethod
    def available(self) -> bool: ...

    @abstractmethod
    def voices(self, lang: str) -> list[Voice]: ...

    @abstractmethod
    def synthesize_wav(self, text: str, lang: str, voice: str | None, speed: float) -> bytes:
        """Synthesize a whole utterance (sentence or paragraph) as WAV bytes."""

    def ipa(self, text: str, lang: str) -> str | None:  # optional capability
        return None


class TTSError(RuntimeError):
    pass
