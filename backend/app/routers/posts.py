"""Post listing, detail, streaming, reprocess, delete, upload endpoints."""

import asyncio
import shutil
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.config import settings as app_settings
from app.store import (
    get_posts,
    get_post,
    save_post,
    delete_post,
)


class UploadRequest(BaseModel):
    platform: str  # "instagram", "tiktok", "facebook"
    caption: str | None = None  # optional custom caption

router = APIRouter()


@router.get("/posts")
async def list_posts(
    account_id: str | None = None,
    platform: str | None = None,
    media_type: str | None = None,
    processed: bool | None = None,
    uploaded: bool | None = None,
    limit: int = 50,
    offset: int = 0,
):
    posts = await get_posts(
        account_id=account_id,
        platform=platform,
        media_type=media_type,
        processed=processed,
        uploaded=uploaded,
        limit=limit,
        offset=offset,
    )
    return posts


@router.get("/posts/{post_id}")
async def get_post_detail(post_id: str):
    post = await get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


@router.get("/posts/{post_id}/original")
async def stream_original(post_id: str):
    post = await get_post(post_id)
    if not post or not post.get("original_path"):
        raise HTTPException(status_code=404, detail="Original file not found")
    file_path = app_settings.STORAGE_DIR / post["original_path"]
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Original file missing on disk")
    return FileResponse(str(file_path))


@router.get("/posts/{post_id}/processed")
async def stream_processed(post_id: str):
    post = await get_post(post_id)
    if not post or not post.get("processed_path"):
        raise HTTPException(status_code=404, detail="Processed file not found")
    file_path = app_settings.STORAGE_DIR / post["processed_path"]
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Processed file missing on disk")
    return FileResponse(str(file_path))


@router.get("/posts/{post_id}/thumbnail")
async def stream_thumbnail(post_id: str):
    """Get a thumbnail for a post. For videos, extracts a frame on-the-fly (cached)."""
    post = await get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    # For images, use the original/processed file directly
    if post.get("media_type") == "image":
        src_path = post.get("original_path")
        if not src_path:
            raise HTTPException(status_code=404, detail="No media file")
        full = app_settings.STORAGE_DIR / src_path
        if not full.exists():
            raise HTTPException(status_code=404, detail="File missing")
        return FileResponse(str(full))

    # For videos, extract a cached thumbnail frame
    if post.get("media_type") == "video":
        video_path = post.get("original_path")
        if not video_path:
            raise HTTPException(status_code=404, detail="Video not downloaded yet")

        full_video = app_settings.STORAGE_DIR / video_path
        if not full_video.exists():
            raise HTTPException(status_code=404, detail="Video file missing")

        # Cached thumbnail path
        thumb_dir = app_settings.STORAGE_DIR / "thumbnails"
        thumb_dir.mkdir(parents=True, exist_ok=True)
        thumb_path = thumb_dir / f"{post_id}.jpg"

        if not thumb_path.exists():
            try:
                from moviepy import VideoFileClip

                def _extract():
                    clip = VideoFileClip(str(full_video))
                    t = min(1.0, max(0.1, clip.duration * 0.15))
                    clip.save_frame(str(thumb_path), t=t)
                    clip.close()

                await asyncio.to_thread(_extract)
            except Exception as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Thumbnail generation failed: {e}",
                )

        return FileResponse(str(thumb_path), media_type="image/jpeg")

    raise HTTPException(status_code=404, detail="No thumbnail available")


@router.post("/posts/{post_id}/reprocess")
async def reprocess_post(post_id: str):
    post = await get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if not post.get("is_downloaded"):
        raise HTTPException(status_code=400, detail="Post must be downloaded first")

    from app.orchestrator import process_post as run_process
    await run_process(post_id)
    post = await get_post(post_id)
    return post


class GenerateCaptionRequest(BaseModel):
    custom_prompt: str | None = None


@router.post("/posts/{post_id}/generate-caption")
async def generate_caption_endpoint(post_id: str, req: GenerateCaptionRequest):
    """Generate an AI caption for a post."""
    from app.ai_caption import generate_caption as ai_gen
    from app.store import get_config

    post = await get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    config = await get_config()
    provider = config.get("ai_provider")
    if not provider:
        return {
            "success": False,
            "caption": None,
            "error": "No AI provider configured. Set one up in Settings → AI Caption.",
        }

    api_key = config.get(f"{provider}_api_key", "")
    if not api_key:
        return {
            "success": False,
            "caption": None,
            "error": f"API key for {provider} not configured. Set it in Settings → AI Caption.",
        }

    custom_prompt = req.custom_prompt or config.get("ai_caption_prompt")
    caption = await ai_gen(post, provider, api_key, custom_prompt)
    return {"success": True, "caption": caption, "error": None}


@router.post("/posts/{post_id}/upload")
async def upload_post(post_id: str, req: UploadRequest):
    """Upload a processed post to a social media platform."""
    post = await get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    processed_path = post.get("processed_path") or post.get("original_path")
    if not processed_path:
        raise HTTPException(status_code=400, detail="No media file to upload")

    file_path = app_settings.STORAGE_DIR / processed_path
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Media file missing on disk")

    from app.uploaders.factory import get_uploader

    uploader = get_uploader(req.platform)
    # Use custom caption if provided, otherwise fall back to stored caption
    caption = req.caption if req.caption else post.get("caption", "")
    result = await uploader.upload_media(
        file_path=file_path,
        caption=caption,
        media_type=post.get("media_type", "image"),
    )

    if result.get("success"):
        post["is_uploaded"] = True
        post["uploaded_at"] = __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat()
        post["uploaded_platform"] = req.platform
        await save_post(post)

    return result


@router.delete("/posts/{post_id}", status_code=204)
async def delete_post_endpoint(post_id: str):
    post = await get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    # Delete media files
    for path_key in ("original_path", "processed_path"):
        file_path = post.get(path_key)
        if file_path:
            full_path = app_settings.STORAGE_DIR / file_path
            if full_path.exists():
                full_path.unlink()
            # Clean up empty parent dirs
            parent = full_path.parent
            if parent.exists() and not any(parent.iterdir()):
                shutil.rmtree(parent)

    await delete_post(post_id)
