from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import AudioAsset
from ..providers.base import LANGS
from ..schemas import AudioAssetOut, TTSRequest, ZipRequest
from ..services.audio import build_zip, download_name, synthesize
from ..tts.base import TTSError
from ..tts.registry import get_tts_provider

router = APIRouter(prefix="/api", tags=["audio"])


def _out(a: AudioAsset, cached: bool = False) -> AudioAssetOut:
    o = AudioAssetOut.model_validate(a)
    o.url = f"/api/audio/{a.id}/file"
    o.cached = cached
    return o


@router.get("/tts/voices")
def voices() -> dict:
    tts = get_tts_provider()
    if tts is None:
        return {"provider": None, "can_generate_files": False, "voices": {}, "default_engine": {}}
    voices = {lang: [v.model_dump() for v in tts.voices(lang)] for lang in LANGS}
    return {"provider": tts.id, "can_generate_files": tts.can_generate_files, "voices": voices,
            "default_engine": {lang: (vs[0]["engine"] if vs else None) for lang, vs in voices.items()}}


@router.post("/tts", response_model=AudioAssetOut)
def tts(req: TTSRequest, db: Session = Depends(get_session)) -> AudioAssetOut:
    provider = get_tts_provider()
    if provider is None:
        raise HTTPException(503, "サーバーTTSが設定されていません"
                                 "（Piper の音声モデル・macOS の say・espeak-ng のいずれもありません）。"
                                 "ブラウザ音声での再生のみ利用できます。")
    try:
        asset, cached = synthesize(db, provider, req)
    except TTSError as e:
        raise HTTPException(500, str(e)) from e
    return _out(asset, cached)


@router.get("/audio", response_model=list[AudioAssetOut])
def list_audio(db: Session = Depends(get_session)) -> list[AudioAssetOut]:
    rows = db.scalars(select(AudioAsset).order_by(AudioAsset.created_at.desc())).all()
    return [_out(a) for a in rows]


@router.get("/audio/{asset_id}/file")
def audio_file(asset_id: int, download: bool = False, db: Session = Depends(get_session)):
    a = db.get(AudioAsset, asset_id)
    if a is None or not Path(a.file_path).exists():
        raise HTTPException(404, "audio not found")
    media = "audio/mpeg" if a.format == "mp3" else "audio/wav"
    return FileResponse(a.file_path, media_type=media,
                        filename=download_name(a) if download else None,
                        content_disposition_type="attachment" if download else "inline")


@router.delete("/audio/{asset_id}", status_code=204)
def delete_audio(asset_id: int, db: Session = Depends(get_session)) -> None:
    a = db.get(AudioAsset, asset_id)
    if a is None:
        raise HTTPException(404, "audio not found")
    Path(a.file_path).unlink(missing_ok=True)
    db.delete(a)
    db.commit()


@router.post("/audio/zip")
def audio_zip(req: ZipRequest, db: Session = Depends(get_session)) -> Response:
    assets = db.scalars(select(AudioAsset).where(AudioAsset.id.in_(req.ids))).all()
    if not assets:
        raise HTTPException(404, "no audio found")
    data = build_zip(list(assets))
    return Response(data, media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="audio_export.zip"'})
