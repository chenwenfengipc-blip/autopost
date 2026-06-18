"""Processing configuration + login endpoints (Instagram, Facebook, TikTok)."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.schemas import ProcessingConfigUpdate, ProcessingConfigResponse
from app.store import get_config, save_config
from app.downloaders.instagram import InstagramDownloader

router = APIRouter()


@router.get("/settings", response_model=ProcessingConfigResponse)
async def get_settings():
    return await get_config()


@router.put("/settings", response_model=ProcessingConfigResponse)
async def update_settings(data: ProcessingConfigUpdate):
    current = await get_config()
    updates = data.model_dump(exclude_unset=True)
    merged = {**current, **updates}
    return await save_config(merged)


# ── Instagram Login (optional, one-time setup) ─────────

class InstagramLoginRequest(BaseModel):
    username: str
    password: str


class InstagramStatusResponse(BaseModel):
    logged_in: bool
    username: str | None = None


@router.post("/settings/instagram/login")
async def instagram_login(data: InstagramLoginRequest):
    """One-time Instagram login to create a cached session.
    The password is NOT stored — only the session cookie is saved locally.
    """
    success = InstagramDownloader.save_session(data.username, data.password)
    if not success:
        raise HTTPException(
            status_code=401,
            detail="Instagram login failed. Check your credentials or try again later.",
        )
    return {"status": "ok", "username": data.username}


@router.delete("/settings/instagram/login")
async def instagram_logout():
    """Clear the cached Instagram session."""
    InstagramDownloader.clear_session()
    return {"status": "ok"}


@router.get("/settings/instagram/status", response_model=InstagramStatusResponse)
async def instagram_status():
    """Check if an Instagram session exists."""
    from pathlib import Path
    session_file = Path("data") / "instagram_session.json"
    if session_file.exists():
        import json
        try:
            settings = json.loads(session_file.read_text())
            username = settings.get("username") or settings.get("authorization_data", {}).get("ds_user_id", "unknown")
            return {"logged_in": True, "username": str(username)[:20]}
        except Exception:
            pass
    return {"logged_in": False, "username": None}


# ── Facebook Login ────────────────────────────────────

class FacebookAuthRequest(BaseModel):
    page_id: str
    access_token: str


@router.post("/settings/facebook/login")
async def facebook_login(data: FacebookAuthRequest):
    """Save Facebook Page ID and Access Token."""
    from app.uploaders.facebook import FacebookUploader
    FacebookUploader.save_auth(data.page_id, data.access_token)
    return {"status": "ok", "page_id": data.page_id}


@router.delete("/settings/facebook/login")
async def facebook_logout():
    """Clear Facebook auth."""
    from app.uploaders.facebook import FacebookUploader
    FacebookUploader.clear_auth()
    return {"status": "ok"}


@router.get("/settings/facebook/status")
async def facebook_status():
    """Check if Facebook is configured."""
    from app.uploaders.facebook import FacebookUploader
    return FacebookUploader.get_status()


# ── TikTok Login ──────────────────────────────────────

@router.post("/settings/tiktok/login")
async def tiktok_login():
    """Open a browser window for TikTok login, wait for the user to log in,
    then save the session cookies."""
    from app.uploaders.tiktok import TikTokUploader
    success = TikTokUploader.login_via_browser()
    if not success:
        raise HTTPException(
            status_code=401,
            detail="TikTok login failed or was cancelled.",
        )
    return {"status": "ok", "message": "TikTok login successful"}


@router.delete("/settings/tiktok/login")
async def tiktok_logout():
    """Clear TikTok session cookies."""
    from app.uploaders.tiktok import TikTokUploader
    TikTokUploader.clear_cookies()
    return {"status": "ok"}


@router.get("/settings/tiktok/status")
async def tiktok_status():
    """Check if TikTok is logged in."""
    from app.uploaders.tiktok import TikTokUploader
    return TikTokUploader.get_status()


class CookieImportRequest(BaseModel):
    cookies: str  # JSON string of cookies


@router.post("/settings/tiktok/cookies")
async def tiktok_import_cookies(data: CookieImportRequest):
    """Import TikTok cookies manually (e.g. from browser extension)."""
    from app.uploaders.tiktok import TikTokUploader
    result = TikTokUploader.import_cookies(data.cookies)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Import failed"))
    return {"status": "ok", "count": result["count"]}


# ── YouTube Login ───────────────────────────────────────

@router.post("/settings/youtube/login")
async def youtube_login():
    """Open a browser window for YouTube login, wait for the user to log in,
    then save the session cookies."""
    from app.uploaders.youtube import YouTubeUploader
    success = YouTubeUploader.login_via_browser()
    if not success:
        raise HTTPException(
            status_code=401,
            detail="YouTube login failed or was cancelled.",
        )
    return {"status": "ok", "message": "YouTube login successful"}


@router.delete("/settings/youtube/login")
async def youtube_logout():
    """Clear YouTube session cookies."""
    from app.uploaders.youtube import YouTubeUploader
    YouTubeUploader.clear_cookies()
    return {"status": "ok"}


@router.get("/settings/youtube/status")
async def youtube_status():
    """Check if YouTube is logged in."""
    from app.uploaders.youtube import YouTubeUploader
    return YouTubeUploader.get_status()


@router.post("/settings/youtube/cookies")
async def youtube_import_cookies(data: CookieImportRequest):
    """Import YouTube cookies manually (e.g. from browser extension)."""
    from app.uploaders.youtube import YouTubeUploader
    result = YouTubeUploader.import_cookies(data.cookies)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Import failed"))
    return {"status": "ok", "count": result["count"]}
