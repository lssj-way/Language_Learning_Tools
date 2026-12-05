"""TTS engines, routing and WAV header repair (no real voices needed)."""

from __future__ import annotations

import io
import json
import os
import stat
import struct
import sys
import textwrap
import wave
from pathlib import Path

import pytest

from app.services.audio import normalize_wav, wav_duration
from app.tts.base import TTSError, TTSProvider, Voice
from app.tts.macos_say import MacSayTTS, parse_voice_list
from app.tts.multi import MultiEngineTTS
from app.tts.piper import PiperTTS


def _wav(seconds: float = 1.0, rate: int = 22050) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x01\x00" * int(seconds * rate))
    return buf.getvalue()


def _piped_wav(seconds: float = 1.9) -> bytes:
    """What espeak-ng --stdout writes: RIFF/data sizes it could not seek back to fill in."""
    good = _wav(seconds)
    bad = bytearray(good)
    bad[4:8] = struct.pack("<I", 0x7FFFFFFF)
    bad[40:44] = struct.pack("<I", 0x7FFFF000)
    return bytes(bad)


def test_normalize_wav_fixes_pipe_header():
    bad = _piped_wav(1.9)
    assert wav_duration(bad) > 40000  # the ~48,696 s bug
    fixed = normalize_wav(bad)
    assert wav_duration(fixed) == pytest.approx(1.9, abs=0.01)
    assert normalize_wav(fixed) == fixed  # idempotent
    assert normalize_wav(b"not a wav") == b"not a wav"


def test_repair_existing_assets(client, tmp_path):
    from app.db import get_session
    from app.models import AudioAsset
    from app.services.audio import repair_audio_durations

    p = tmp_path / "old.wav"
    p.write_bytes(_piped_wav(1.9))
    db = next(get_session())
    a = AudioAsset(cache_key="k-old", text="x", lang="de", voice="de", speed=1.0, format="wav",
                   provider="espeak-ng", file_path=str(p), size_bytes=p.stat().st_size,
                   duration_seconds=48695.7, scope="text")
    db.add(a)
    db.commit()
    assert repair_audio_durations(db) == 1
    assert a.duration_seconds == pytest.approx(1.9, abs=0.01)
    assert wav_duration(p.read_bytes()) == pytest.approx(1.9, abs=0.01)
    assert repair_audio_durations(db) == 0


class FakeEngine(TTSProvider):
    def __init__(self, id: str, langs: set[str]):
        self.id, self.langs, self.calls = id, langs, []

    def available(self) -> bool:
        return True

    def voices(self, lang: str) -> list[Voice]:
        return [Voice(id=f"{self.id}-{lang}", name=self.id, lang=lang)] if lang in self.langs else []

    def synthesize_wav(self, text, lang, voice, speed) -> bytes:
        self.calls.append(voice)
        return _wav(0.1)


def test_multi_engine_routes_each_language_to_best_engine():
    piper, say = FakeEngine("piper", {"en", "de", "it"}), FakeEngine("macos-say", {"en", "ja"})
    m = MultiEngineTTS([piper, say])
    assert m.id == "piper + macos-say"
    assert m.best_engine("de") == "piper" and m.best_engine("ja") == "macos-say"
    assert [v.id for v in m.voices("en")] == ["piper:piper-en", "macos-say:macos-say-en"]
    m.synthesize_wav("hi", "ja", None, 1.0)  # default -> best engine for ja
    assert say.calls == ["macos-say-ja"]
    m.synthesize_wav("hi", "en", "macos-say:macos-say-en", 1.0)  # explicit choice wins
    assert say.calls[-1] == "macos-say-en" and m.engine_id("macos-say:x") == "macos-say"
    m.synthesize_wav("hi", "en", "en-us+f3", 1.0)  # old espeak-style id -> default engine
    assert piper.calls == ["piper-en"]
    with pytest.raises(TTSError):
        MultiEngineTTS([piper]).synthesize_wav("hi", "ja", None, 1.0)


SAY_LIST = """\
Alice               it_IT    # Ciao! Mi chiamo Alice.
Anna                de_DE    # Hallo! Ich heiße Anna.
Bad News            en_US    # Hello! My name is Bad News.
Eddy (German (Germany)) de_DE    # Hallo! Ich heiße Eddy.
Kyoko               ja_JP    # こんにちは! 私の名前はKyokoです。
Kyoko (Enhanced)    ja_JP    # こんにちは! 私の名前はKyokoです。
Samantha            en_US    # Hello! My name is Samantha.
Thomas              fr_FR    # Bonjour, je m’appelle Thomas.
"""


def test_parse_say_voice_list():
    pairs = parse_voice_list(SAY_LIST)
    assert ("Eddy (German (Germany))", "de_DE") in pairs and ("Kyoko (Enhanced)", "ja_JP") in pairs


@pytest.fixture()
def fake_say(tmp_path: Path) -> Path:
    """A stand-in for macOS `say` that lists voices and writes a WAV for -o."""
    (tmp_path / "list.txt").write_text(SAY_LIST, encoding="utf-8")
    script = tmp_path / "say"
    script.write_text(textwrap.dedent(f"""\
        #!{sys.executable}
        import sys, wave, json
        a = sys.argv[1:]
        if a[:2] == ["-v", "?"]:
            print(open({str(tmp_path / 'list.txt')!r}, encoding="utf-8").read(), end="")
            sys.exit(0)
        out = a[a.index("-o") + 1]
        json.dump(a, open(out + ".args", "w"))
        w = wave.open(out, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
        w.writeframes(b"\\0\\0" * 24000); w.close()
        """), encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script


@pytest.mark.skipif(os.name == "nt", reason="shebang script")
def test_macos_say_voices_and_synthesis(fake_say: Path, monkeypatch):
    say = MacSayTTS(str(fake_say))
    assert say.available() and say.languages() == {"en", "de", "it", "ja"}
    ja = [v.id for v in say.voices("ja")]
    assert ja == ["Kyoko (Enhanced)", "Kyoko"]  # downloaded enhanced voice first
    assert [v.id for v in say.voices("de")] == ["Anna", "Eddy (German (Germany))"]  # Eloquence last
    assert all(v.id != "Bad News" for v in say.voices("en"))
    captured = {}
    real_run = __import__("subprocess").run

    def spy(cmd, **kw):
        res = real_run(cmd, **kw)
        if "-o" in cmd:
            out = cmd[cmd.index("-o") + 1]
            captured["args"] = json.load(open(out + ".args"))
            captured["text"] = Path(cmd[cmd.index("-f") + 1]).read_text(encoding="utf-8")
        return res

    monkeypatch.setattr("app.tts.macos_say.subprocess.run", spy)
    data = say.synthesize_wav("-東京で学びました。", "ja", None, 0.5)
    assert wav_duration(data) == pytest.approx(1.0)
    assert captured["args"][:4] == ["-v", "Kyoko (Enhanced)", "-r", "90"]
    assert captured["text"] == "-東京で学びました。"


def test_piper_discovers_models(tmp_path: Path):
    (tmp_path / "en_US-lessac-medium.onnx").write_bytes(b"")
    (tmp_path / "en_US-lessac-medium.onnx.json").write_text(json.dumps(
        {"language": {"code": "en_US"}, "dataset": "lessac", "audio": {"quality": "medium"}}))
    (tmp_path / "de_DE-thorsten-high.onnx").write_bytes(b"")
    (tmp_path / "de_DE-thorsten-high.onnx.json").write_text(json.dumps(
        {"language": {"code": "de_DE"}, "dataset": "thorsten", "audio": {"quality": "high"}}))
    (tmp_path / "fr_FR-x-low.onnx").write_bytes(b"")  # unsupported language
    (tmp_path / "fr_FR-x-low.onnx.json").write_text(json.dumps({"language": {"code": "fr_FR"}}))
    (tmp_path / "orphan.onnx").write_bytes(b"")  # no config
    p = PiperTTS(tmp_path)
    assert p.languages() == {"en", "de"}
    assert p.available()  # piper-tts is a regular dependency
    assert [v.id for v in p.voices("de")] == ["de_DE-thorsten-high"]
    assert "thorsten" in p.voices("de")[0].name
    assert PiperTTS(tmp_path / "missing").available() is False
