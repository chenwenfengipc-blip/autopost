"""Orchestrator — ties together downloaders, processors, and storage.

Pipeline: scan → download → process, with job tracking.
"""

import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings
from app.downloaders.factory import get_downloader
from app.store import (
    get_account,
    save_account,
    get_posts,
    save_post,
    append_job,
    update_job,
    get_config,
    is_duplicate_post,
)

logger = logging.getLogger(__name__)


async def scan_account(account_id: str) -> dict:
    """Full pipeline for one account: fetch metadata → download new → process.

    Returns the completed job dict.
    """
    account = await get_account(account_id)
    if not account:
        raise ValueError(f"Account {account_id} not found")

    platform = account["platform"]
    username = account["username"]

    # Create job
    job = await append_job({
        "account_id": account_id,
        "platform": platform,
        "username": username,
        "job_type": "scan",
        "status": "running",
        "started_at": _now(),
    })

    try:
        downloader = get_downloader(platform, settings.originals_dir)

        # Parse last_checked_at for the since filter
        since = None
        if account.get("last_checked_at"):
            try:
                since = datetime.fromisoformat(
                    account["last_checked_at"].replace("Z", "+00:00")
                )
            except (ValueError, TypeError):
                pass

        max_posts = account.get("max_posts", 30)

        # 1. Fetch metadata
        post_data_list = await downloader.get_recent_posts(
            username, since=since, max_posts=max_posts
        )
        logger.info("Fetched %d posts for %s/%s", len(post_data_list), platform, username)

        new_post_ids = []
        for pd in post_data_list:
            # Skip duplicates
            if await is_duplicate_post(pd.platform, pd.platform_post_id):
                continue

            # Create post record
            post_dict = {
                "account_id": account_id,
                "platform": pd.platform,
                "platform_post_id": pd.platform_post_id,
                "media_type": pd.media_type,
                "url": pd.url,
                "caption": pd.caption or "",
                "thumbnail_url": pd.thumbnail_url,
                "media_count": pd.media_count,
            }
            saved = await save_post(post_dict)
            new_post_ids.append(saved["id"])

        # 2. Download media for new posts (one at a time, with polite delays)
        config = await get_config()
        downloaded_ids = []
        for post_id in new_post_ids:
            result = await download_post(post_id)
            if result is not None:
                downloaded_ids.append(post_id)

                # 3. Auto-process if enabled
                if config.get("auto_process", True):
                    try:
                        await process_post(post_id)
                    except Exception as e:
                        logger.warning("Auto-process failed for post %s: %s", post_id, e)

                # 3b. Auto-upload if enabled (cross-platform posting)
                if config.get("auto_upload_enabled", False):
                    try:
                        await auto_upload_post(post_id, config, platform)
                    except Exception as e:
                        logger.warning("Auto-upload failed for post %s: %s", post_id, e)
            else:
                logger.warning("Skipping post %s — download failed", post_id)

        # 4. Update account's last_checked_at
        account["last_checked_at"] = _now()
        await save_account(account)

        # 5. Mark job completed
        await update_job(job["id"], {
            "status": "completed",
            "completed_at": _now(),
            "post_ids": new_post_ids,
            "details": {
                "total_posts_fetched": len(post_data_list),
                "new_posts_found": len(new_post_ids),
                "downloaded": len(downloaded_ids),
            },
        })
        logger.info(
            "Scan complete for %s/%s: %d new posts",
            platform, username, len(new_post_ids),
        )
        return await _get_job_safe(job["id"]) or job

    except Exception as e:
        logger.exception("Scan failed for account %s", account_id)
        await update_job(job["id"], {
            "status": "failed",
            "completed_at": _now(),
            "error": str(e),
        })
        raise


async def download_post(post_id: str) -> Path | None:
    """Download media for a single post. Returns None on failure."""
    from app.store import get_post

    post = await get_post(post_id)
    if not post:
        raise ValueError(f"Post {post_id} not found")

    downloader = get_downloader(post["platform"], settings.originals_dir)

    # Build PostData from stored post
    from app.downloaders.base import PostData
    pd = PostData(
        platform_post_id=post["platform_post_id"],
        platform=post["platform"],
        media_type=post["media_type"],
        url=post["url"],
        caption=post.get("caption"),
        thumbnail_url=post.get("thumbnail_url"),
        media_count=post.get("media_count", 1),
    )

    # Download to storage/originals/{account_id}/{post_id}/
    post_dir = settings.originals_dir / post["account_id"] / post_id
    try:
        downloaded_files = await downloader.download_media(pd, post_dir)
    except Exception as e:
        logger.warning("Download failed for post %s: %s", post_id, e)
        return None

    if downloaded_files:
        rel_path = str(downloaded_files[0].relative_to(settings.STORAGE_DIR))
        post["original_path"] = rel_path
        post["is_downloaded"] = True
        post["downloaded_at"] = _now()

    # Try thumbnail
    try:
        thumb = await downloader.download_thumbnail(pd, post_dir)
        if thumb:
            post["thumbnail_url"] = str(thumb)
    except Exception:
        pass  # thumbnail is optional

    await save_post(post)
    return downloaded_files[0] if downloaded_files else None


async def process_post(post_id: str) -> Path | None:
    """Run the appropriate processor on a downloaded post."""
    from app.store import get_post

    post = await get_post(post_id)
    if not post:
        raise ValueError(f"Post {post_id} not found")
    if not post.get("is_downloaded") or not post.get("original_path"):
        raise ValueError(f"Post {post_id} not downloaded yet")

    config = await get_config()
    original_path = settings.STORAGE_DIR / post["original_path"]
    output_dir = settings.processed_dir / post["account_id"] / post_id
    output_dir.mkdir(parents=True, exist_ok=True)

    media_type = post["media_type"]

    try:
        if media_type == "image":
            from app.processors.image import process_image
            result = process_image(
                original_path,
                output_dir,
                brightness_variance=config.get("brightness_variance", 0.15),
                contrast_variance=config.get("contrast_variance", 0.15),
                saturation_variance=config.get("saturation_variance", 0.15),
                hue_variance=config.get("hue_variance", 0.05),
            )
        elif media_type in ("video", "carousel"):
            from app.processors.video import process_video
            result = process_video(
                original_path,
                output_dir,
                audio_track_path=config.get("default_audio_track"),
                audio_volume_ratio=config.get("audio_volume_ratio", 0.3),
            )
        else:
            raise ValueError(f"Unknown media type: {media_type}")
    except Exception as e:
        logger.warning("Processing failed for post %s: %s", post_id, e)
        return None

    rel_path = str(result.relative_to(settings.STORAGE_DIR))
    post["processed_path"] = rel_path
    post["is_processed"] = True
    post["processed_at"] = _now()
    await save_post(post)

    return result


async def auto_upload_post(post_id: str, config: dict, source_platform: str):
    """Auto-upload a processed post to another platform (cross-post)."""
    rules = config.get("auto_upload_rules", {})
    target_platform = rules.get(source_platform)
    if not target_platform:
        logger.info("No auto-upload target for %s, skipping", source_platform)
        return

    post = await _get_post_safe(post_id)
    if not post:
        return

    # Use processed file if available, fall back to original
    media_path = post.get("processed_path") or post.get("original_path")
    if not media_path:
        logger.warning("No media file for auto-upload post %s", post_id)
        return

    file_path = settings.STORAGE_DIR / media_path
    if not file_path.exists():
        logger.warning("Media file missing for auto-upload: %s", file_path)
        return

    from app.uploaders.factory import get_uploader
    uploader = get_uploader(target_platform)
    result = await uploader.upload_media(
        file_path=file_path,
        caption=post.get("caption", ""),
        media_type=post.get("media_type", "image"),
    )

    if result.get("success"):
        post["is_uploaded"] = True
        post["uploaded_at"] = _now()
        post["uploaded_platform"] = target_platform
        await save_post(post)
        logger.info("Auto-uploaded post %s to %s", post_id, target_platform)
    else:
        logger.warning(
            "Auto-upload to %s failed for post %s: %s",
            target_platform, post_id, result.get("error"),
        )


async def _get_post_safe(post_id: str) -> dict | None:
    from app.store import get_post
    return await get_post(post_id)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _get_job_safe(job_id: str) -> dict | None:
    from app.store import get_job
    return await get_job(job_id)
