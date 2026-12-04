"""Audio generation, FFmpeg conversion, caching and ZIP export."""

from __future__ import annotations

import hashlib
import io
import json
import re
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
    key = audio_cache_key(tts.id, req, voice)
    existing = db.scalars(select(AudioAsset).where(AudioAsset.cache_key == key)).first()
    if existing and Path(existing.file_path).exists():
        return existing, True

    wav = tts.synthesize_wav(req.text.strip(), req.lang, voice, req.speed)
    duration = wav_duration(wav)
    data = wav if req.format == "wav" else wav_to_mp3(wav)

    path = get_settings().audio_dir / f"{key}.{req.format}"
    path.write_bytes(data)
    if existing:  # file had been deleted from disk: regenerate in place
        existing.file_path, existing.size_bytes = str(path), len(data)
        db.commit()
        return existing, False
    asset = AudioAsset(cache_key=key, text=req.text.strip(), lang=req.lang, voice=voice,
                       speed=req.speed, format=req.format, provider=tts.id,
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
