"""macOS `say` provider: the system voices of the Mac (free, local, all 4 languages).

Recommended for Japanese (Kyoko / Otoya), where Piper has no official voice and
espeak-ng sounds robotic. Much better still are the free "Enhanced" / "Premium"
voices: System Settings > Accessibility > Spoken Content > System Voice >
Manage Voices... Downloaded voices appear here automatically (they are ranked first).
"""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .base import TTSError, TTSProvider, Voice

BASE_WPM = 180
# Novelty / effect voices that are useless for pronunciation practice.
NOVELTY = {
    "Albert", "Bad News", "Bahh", "Bells", "Boing", "Bubbles", "Cellos", "Good News", "Jester",
    "Organ", "Superstar", "Trinoids", "Whisper", "Wobble", "Zarvox", "Fred", "Junior", "Ralph",
}
# Old formant ("Eloquence") voices: still robotic, so ranked last.
ELOQUENCE = {"Eddy", "Flo", "Grandma", "Grandpa", "Reed", "Rocko", "Sandy", "Shelley"}
_LINE = re.compile(r"^(?P<name>.+?)\s+(?P<locale>[a-z]{2,3}[_-][A-Za-z0-9]+)\s+#")


def parse_voice_list(output: str) -> list[tuple[str, str]]:
    """Parse `say -v ?` output into (name, locale) pairs."""
    out = []
    for line in output.splitlines():
        m = _LINE.match(line.strip())
        if m:
            out.append((m["name"].strip(), m["locale"].replace("-", "_")))
    return out


def _base_name(name: str) -> str:
    return name.split(" (")[0].strip()


def _rank(name: str) -> int:
    if "Premium" in name:
        return 0
    if "Enhanced" in name:
        return 1
    if _base_name(name) in ELOQUENCE:
        return 3
    return 2


class MacSayTTS(TTSProvider):
    id = "macos-say"
    can_generate_files = True

    def __init__(self, binary: str = "say"):
        self.binary = binary
        self._path = shutil.which(binary)
        self._voices: dict[str, list[Voice]] | None = None

    def available(self) -> bool:
        return self._path is not None and bool(self._all_voices())

    def _all_voices(self) -> dict[str, list[Voice]]:
        if self._voices is None:
            self._voices = {}
            if self._path is None:
                return self._voices
            try:
                proc = subprocess.run([self._path, "-v", "?"], capture_output=True, text=True,
                                      timeout=15, check=True)
            except (subprocess.SubprocessError, OSError):
                return self._voices
            pairs = [(n, loc) for n, loc in parse_voice_list(proc.stdout)
                     if _base_name(n) not in NOVELTY]
            for name, locale in sorted(pairs, key=lambda p: (_rank(p[0]), p[0])):
                lang = locale.split("_")[0].lower()
                if lang not in ("en", "de", "it", "ja"):
                    continue
                self._voices.setdefault(lang, []).append(
                    Voice(id=name, name=f"macOS — {name} ({locale})", lang=lang, engine=self.id))
        return self._voices

    def languages(self) -> set[str]:
        return set(self._all_voices())

    def voices(self, lang: str) -> list[Voice]:
        return list(self._all_voices().get(lang, []))

    def synthesize_wav(self, text: str, lang: str, voice: str | None, speed: float) -> bytes:
        if self._path is None:
            raise TTSError("macOS `say` is not available")
        known = self.voices(lang)
        v = voice if any(x.id == voice for x in known) else (known[0].id if known else None)
        if v is None:
            raise TTSError(f"no macOS voice installed for '{lang}'")
        rate = max(80, min(400, int(BASE_WPM * speed)))
        with tempfile.TemporaryDirectory(prefix="mlp-say-") as tmp:
            src, out = Path(tmp) / "in.txt", Path(tmp) / "out.wav"
            src.write_text(text, encoding="utf-8")  # via file: text may start with "-"
            try:
                subprocess.run(
                    [self._path, "-v", v, "-r", str(rate), "-f", str(src), "-o", str(out),
                     "--file-format=WAVE", "--data-format=LEI16@24000"],
                    capture_output=True, timeout=120, check=True,
                )
            except subprocess.CalledProcessError as e:
                raise TTSError(f"say failed: {e.stderr.decode(errors='ignore')}") from e
            except subprocess.TimeoutExpired as e:
                raise TTSError("say timed out") from e
            data = out.read_bytes() if out.exists() else b""
        if not data.startswith(b"RIFF"):
            raise TTSError("say did not return WAV data")
        return data
