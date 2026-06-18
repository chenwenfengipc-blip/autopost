"""Instagram uploader using instagrapi (reuses cached session from downloader)."""

import asyncio
import json
import logging
from pathlib import Path

from app.uploaders.base import BaseUploader

logger = logging.getLogger(__name__)

SESSION_FILE = Path("data") / "instagram_session.json"


class InstagramUploader(BaseUploader):
    """Upload processed media to Instagram using a cached instagrapi session.

    Requires that the user has logged in via Settings → Instagram Login.
    """

    def __init__(self):
        self._client = None

    def _get_client(self):
        """Return a cached instagrapi client with the saved session."""
        if self._client is not None:
            return self._client

        from instagrapi import Client

        cl = Client()
        cl.delay_range = [3, 6]

        if SESSION_FILE.exists():
            try:
                settings = json.loads(SESSION_FILE.read_text())
                cl.set_settings(settings)
                cl.get_timeline_feed()
                self._client = cl
                return cl
            except Exception as e:
                logger.warning("Instagram: cached session invalid (%s)", e)

        self._client = cl
        return cl

    async def upload_media(
        self, file_path: Path, caption: str = "", media_type: str = "image"
    ) -> dict:
        return await asyncio.to_thread(
            self._sync_upload, file_path, caption, media_type
        )

    def _sync_upload(
        self, file_path: Path, caption: str, media_type: str
    ) -> dict:
        cl = self._get_client()

        # Check if logged in
        try:
            cl.get_timeline_feed()
        except Exception:
            return {
                "success": False,
                "url": None,
                "error": "Not logged in. Go to Settings → Instagram Login first.",
            }

        try:
            if media_type == "image":
                result = cl.photo_upload(str(file_path), caption)
                url = f"https://www.instagram.com/p/{result.code}/" if result else None
                logger.info("Uploaded photo to Instagram: %s", url)
                return {"success": True, "url": url, "error": None}

            elif media_type == "video":
                result = cl.video_upload(str(file_path), caption)
                url = f"https://www.instagram.com/p/{result.code}/" if result else None
                logger.info("Uploaded video to Instagram: %s", url)
                return {"success": True, "url": url, "error": None}

            else:
                return {
                    "success": False,
                    "url": None,
                    "error": f"Unsupported media type: {media_type}",
                }

        except Exception as e:
            logger.exception("Instagram upload failed")
            return {"success": False, "url": None, "error": str(e)}
