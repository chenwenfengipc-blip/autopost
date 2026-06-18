"""Audio library management endpoints."""

import shutil
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File

from app.config import settings as app_settings

router = APIRouter()

ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".ogg", ".m4a", ".flac"}


@router.get("/audio")
async def list_audio():
    tracks = []
    # Built-in
    builtin_dir = app_settings.BUILTIN_AUDIO_DIR
    if builtin_dir.exists():
        for f in builtin_dir.iterdir():
            if f.suffix.lower() in ALLOWED_AUDIO_EXTENSIONS:
                tracks.append({
                    "name": f.name,
                    "path": str(f.relative_to(app_settings.STORAGE_DIR.parent)),
                    "source": "builtin",
                    "size_bytes": f.stat().st_size,
                })
    # User-uploaded
    user_dir = app_settings.user_audio_dir
    if user_dir.exists():
        for f in user_dir.iterdir():
            if f.suffix.lower() in ALLOWED_AUDIO_EXTENSIONS:
                tracks.append({
                    "name": f.name,
                    "path": str(f),
                    "source": "uploaded",
                    "size_bytes": f.stat().st_size,
                })
    return tracks


@router.post("/audio/upload", status_code=201)
async def upload_audio(file: UploadFile = File(...)):
    ext = Path(file.filename or "unknown").suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format '{ext}'. Allowed: {', '.join(ALLOWED_AUDIO_EXTENSIONS)}",
        )

    app_settings.user_audio_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename).name  # basic sanitization
    dest = app_settings.user_audio_dir / safe_name

    content = await file.read()
    with open(dest, "wb") as f:
        f.write(content)

    return {
        "name": safe_name,
        "path": str(dest),
        "source": "uploaded",
        "size_bytes": len(content),
    }


@router.delete("/audio/{filename}", status_code=204)
async def delete_audio(filename: str):
    file_path = app_settings.user_audio_dir / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")
    file_path.unlink()
