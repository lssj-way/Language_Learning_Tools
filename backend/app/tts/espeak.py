"""eSpeak NG provider: fully local, free, supports en/de/it/ja.

Quality is robotic but it produces real audio files offline, which makes it a
good default for development. Japanese text is converted to a katakana
pronunciation with MeCab first, because espeak-ng cannot read kanji.
"""

from __future__ import annotations

import shutil
import subprocess

from ..nlp.tokenizer import ja_reading
from .base import TTSError, TTSProvider, Voice

DEFAULT_VOICES = {
    "en": [("en-us", "English (US)"), ("en-gb", "English (UK)")],
    "de": [("de", "Deutsch")],
    "it": [("it", "Italiano")],
    "ja": [("ja", "日本語")],
}
VARIANTS = [("", "標準 (男性)"), ("+f3", "女性 f3"), ("+m3", "男性 m3")]
BASE_WPM = 165


class EspeakTTS(TTSProvider):
    id = "espeak-ng"
    can_generate_files = True

    def __init__(self, binary: str = "espeak-ng"):
        self.binary = binary
        self._available = shutil.which(binary) is not None

    def available(self) -> bool:
        return self._available

    def voices(self, lang: str) -> list[Voice]:
        out = []
        for vid, vname in DEFAULT_VOICES.get(lang, []):
            for suffix, label in VARIANTS:
                out.append(Voice(id=vid + suffix, name=f"eSpeak（機械的） — {vname} — {label}", lang=lang,
                                 gender="female" if "f" in suffix else "male", engine=self.id))
        return out

    def _prepare(self, text: str, lang: str) -> str:
        return ja_reading(text) if lang == "ja" else text

    def synthesize_wav(self, text: str, lang: str, voice: str | None, speed: float) -> bytes:
        if not self.available():
            raise TTSError("espeak-ng is not installed")
        v = voice or DEFAULT_VOICES[lang][0][0]
        wpm = max(60, min(450, int(BASE_WPM * speed)))
        try:
            proc = subprocess.run(
                [self.binary, "-v", v, "-s", str(wpm), "--stdout", self._prepare(text, lang)],
                capture_output=True, timeout=60, check=True,
            )
        except subprocess.CalledProcessError as e:
            raise TTSError(f"espeak-ng failed: {e.stderr.decode(errors='ignore')}") from e
        except subprocess.TimeoutExpired as e:
            raise TTSError("espeak-ng timed out") from e
        if not proc.stdout.startswith(b"RIFF"):
            raise TTSError("espeak-ng did not return WAV data")
        return proc.stdout

    def ipa(self, text: str, lang: str) -> str | None:
        if not self.available():
            return None
        v = DEFAULT_VOICES.get(lang, [(lang, "")])[0][0]
        try:
            proc = subprocess.run(
                [self.binary, "-q", "--ipa", "-v", v, self._prepare(text, lang)],
                capture_output=True, timeout=15, check=True, text=True,
            )
        except (subprocess.SubprocessError, OSError):
            return None
        ipa = " ".join(proc.stdout.split())
        if "(en)" in ipa or "(ja)" in ipa:  # espeak switched language: unreliable
            return None
        return ipa or None
