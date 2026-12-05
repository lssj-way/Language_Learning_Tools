"""Audio generation, FFmpeg conversion, caching and ZIP export."""

from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import struct
import subprocess
import wave
import zipfile
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import AudioAsset
from ..schemas import TTSRequest
from ..tts.base import TTSError, TTSProvider


def audio_cache_key(provider_id: str, req: TTSRequest, voice: str) -> str:
    blob = json.dumps({"p": provider_id, "t": req.text.strip(), "l": req.lang, "v": voice,
                       "s": round(req.speed, 2), "f": req.format}, sort_keys=True,
                      ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def normalize_wav(data: bytes) -> bytes:
    """Rewrite a WAV with a correct header.

    Engines that write WAV to a pipe (espeak-ng --stdout) cannot seek back to fill in
    the sizes, so the header claims ~2 GB of audio. Players and `wave` then report a
    duration of ~48,696 s for a 2 s clip. We walk the chunks, clamp the data chunk to
    the bytes that actually exist and re-emit a clean PCM WAV.
    """
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return data
    pos, fmt, pcm = 12, None, None
    while pos + 8 <= len(data):
        cid, size = data[pos:pos + 4], struct.unpack("<I", data[pos + 4:pos + 8])[0]
        body = data[pos + 8:pos + 8 + size]  # slicing clamps an oversized chunk
        if cid == b"fmt ":
            fmt = body
        elif cid == b"data":
            pcm = body
            break
        pos += 8 + size + (size & 1)
    if fmt is None or pcm is None or len(fmt) < 16:
        return data
    tag, channels, rate, _, align, bits = struct.unpack("<HHIIHH", fmt[:16])
    if tag != 1 or align == 0:  # only plain PCM is rewritten
        return data
    pcm = pcm[: len(pcm) - len(pcm) % align]
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(bits // 8)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def media_duration(path: Path) -> float | None:
    """Duration of any audio file via ffprobe (None when unavailable)."""
    ffmpeg = get_settings().ffmpeg_binary
    probe = shutil.which("ffprobe") or shutil.which(str(Path(ffmpeg).with_name("ffprobe")))
    if not probe:
        return None
    try:
        out = subprocess.run([probe, "-v", "error", "-show_entries", "format=duration",
                              "-of", "default=nw=1:nk=1", str(path)],
                             capture_output=True, text=True, timeout=30, check=True).stdout
        return round(float(out.strip()), 3)
    except (subprocess.SubprocessError, OSError, ValueError):
        return None


# Longer than any clip the 5,000-character limit can produce: such a value is the
# broken-header bug, not a real duration.
_BOGUS_DURATION = 6 * 3600


def repair_audio_durations(db: Session) -> int:
    """Fix assets saved with the broken espeak-ng header (one-off, idempotent)."""
    rows = db.scalars(select(AudioAsset).where(AudioAsset.duration_seconds > _BOGUS_DURATION)).all()
    for a in rows:
        p = Path(a.file_path)
        if p.exists() and a.format == "wav":
            fixed = normalize_wav(p.read_bytes())
            p.write_bytes(fixed)
            a.size_bytes, a.duration_seconds = len(fixed), wav_duration(fixed)
        else:
            a.duration_seconds = media_duration(p) if p.exists() else None
    if rows:
        db.commit()
    return len(rows)


def wav_duration(data: bytes) -> float | None:
    try:
        with wave.open(io.BytesIO(data)) as w:
            return round(w.getnframes() / float(w.getframerate()), 3)
    except (wave.Error, EOFError):
        return None


def wav_to_mp3(data: bytes) -> bytes:
    ffmpeg = get_settings().ffmpeg_binary
    try:
        proc = subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "wav", "-i", "pipe:0",
             "-codec:a", "libmp3lame", "-q:a", "4", "-f", "mp3", "pipe:1"],
            input=data, capture_output=True, timeout=120, check=True,
        )
    except FileNotFoundError as e:
        raise TTSError("FFmpeg is not installed; MP3 export unavailable (WAV still works)") from e
    except subprocess.CalledProcessError as e:
        raise TTSError(f"FFmpeg failed: {e.stderr.decode(errors='ignore')}") from e
    return proc.stdout


def synthesize(db: Session, tts: TTSProvider, req: TTSRequest) -> tuple[AudioAsset, bool]:
    """Return (asset, cached). Sentences/paragraphs are synthesized as one utterance
    (never by concatenating word clips) to keep natural intonation."""
    voices = tts.voices(req.lang)
    voice = req.voice if req.voice and any(v.id == req.voice for v in voices) else (
        voices[0].id if voices else req.lang)
    engine = tts.engine_id(voice)
    key = audio_cache_key(engine, req, voice)
    existing = db.scalars(select(AudioAsset).where(AudioAsset.cache_key == key)).first()
    if existing and Path(existing.file_path).exists():
        return existing, True

    wav = normalize_wav(tts.synthesize_wav(req.text.strip(), req.lang, voice, req.speed))
    duration = wav_duration(wav)
    data = wav if req.format == "wav" else wav_to_mp3(wav)

    path = get_settings().audio_dir / f"{key}.{req.format}"
    path.write_bytes(data)
    if existing:  # file had been deleted from disk: regenerate in place
        existing.file_path, existing.size_bytes = str(path), len(data)
        existing.duration_seconds = duration
        db.commit()
        return existing, False
    asset = AudioAsset(cache_key=key, text=req.text.strip(), lang=req.lang, voice=voice,
                       speed=req.speed, format=req.format, provider=engine,
                       file_path=str(path), size_bytes=len(data), duration_seconds=duration,
                       scope=req.scope, segment_id=req.segment_id)
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset, False


def download_name(asset: AudioAsset) -> str:
    stem = re.sub(r"[^\w\-]+", "_", asset.text[:40], flags=re.UNICODE).strip("_") or "audio"
    return f"{asset.id:04d}_{asset.lang}_{stem}.{asset.format}"


def build_zip(assets: list[AudioAsset]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        manifest = []
        for a in assets:
            p = Path(a.file_path)
            if not p.exists():
                continue
            name = download_name(a)
            zf.write(p, name)
            manifest.append({"file": name, "text": a.text, "lang": a.lang, "voice": a.voice,
                             "speed": a.speed, "provider": a.provider})
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    return buf.getvalue()
