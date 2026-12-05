"""Route each language to the most natural engine that is installed.

Voice ids are namespaced as "<engine>:<voice>" (e.g. "piper:en_US-lessac-medium",
"macos-say:Kyoko", "espeak-ng:de"), so the user can still pick any engine's voice
in Settings, while "default" means the first (best) engine that covers the language.
"""

from __future__ import annotations

from .base import TTSError, TTSProvider, Voice

SEP = ":"


class MultiEngineTTS(TTSProvider):
    can_generate_files = True

    def __init__(self, engines: list[TTSProvider], ipa_engine: TTSProvider | None = None):
        self.engines = [e for e in engines if e.available()]
        self._by_id = {e.id: e for e in self.engines}
        self._ipa = ipa_engine if ipa_engine is not None and ipa_engine.available() else None
        self.id = " + ".join(e.id for e in self.engines) or "none"

    def available(self) -> bool:
        return bool(self.engines)

    def voices(self, lang: str) -> list[Voice]:
        out = []
        for e in self.engines:
            for v in e.voices(lang):
                out.append(v.model_copy(update={"id": f"{e.id}{SEP}{v.id}", "engine": e.id}))
        return out

    def best_engine(self, lang: str) -> str | None:
        v = self.voices(lang)
        return v[0].engine if v else None

    def _split(self, voice: str) -> tuple[TTSProvider | None, str]:
        eid, _, raw = voice.partition(SEP)
        return self._by_id.get(eid), raw

    def engine_id(self, voice: str) -> str:
        e, _ = self._split(voice)
        return e.id if e else self.id

    def synthesize_wav(self, text: str, lang: str, voice: str | None, speed: float) -> bytes:
        engine, raw = self._split(voice or "")
        if engine is None:
            first = next(iter(self.voices(lang)), None)
            if first is None:
                raise TTSError(f"no TTS engine supports '{lang}'")
            engine, raw = self._split(first.id)
        return engine.synthesize_wav(text, lang, raw, speed)

    def ipa(self, text: str, lang: str) -> str | None:
        return self._ipa.ipa(text, lang) if self._ipa else None
