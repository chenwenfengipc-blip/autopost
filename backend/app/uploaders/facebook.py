"""Facebook uploader using Graph API.

Requires a Facebook Page Access Token (long-lived) and Page ID,
configured in Settings -> Facebook Login.
"""

import asyncio
import json
import logging
from pathlib import Path

from app.uploaders.base import BaseUploader

logger = logging.getLogger(__name__)

AUTH_FILE = Path("data") / "facebook_auth.json"
GRAPH_VERSION = "v22.0"


class FacebookUploader(BaseUploader):
    """Upload media to a Facebook Page via the Graph API."""

    def __init__(self):
        self.page_id = None
        self.access_token = None
        self._load_auth()

    def _load_auth(self):
        if AUTH_FILE.exists():
            try:
                data = json.loads(AUTH_FILE.read_text())
                self.page_id = data.get("page_id", "")
                self.access_token = data.get("access_token", "")
            except Exception as e:
                logger.warning("Failed to load Facebook auth: %s", e)

    @staticmethod
    def save_auth(page_id: str, access_token: str):
        AUTH_FILE.write_text(
            json.dumps({"page_id": page_id, "access_token": access_token}, indent=2)
        )
        logger.info("Facebook auth saved (page_id=%s)", page_id)

    @staticmethod
    def clear_auth():
        if AUTH_FILE.exists():
            AUTH_FILE.unlink()
            logger.info("Facebook auth cleared")

    @staticmethod
    def get_status() -> dict:
        if AUTH_FILE.exists():
            try:
                data = json.loads(AUTH_FILE.read_text())
                return {
                    "configured": True,
                    "page_id": data.get("page_id", ""),
                    "has_token": bool(data.get("access_token")),
                }
            except Exception:
                pass
        return {"configured": False, "page_id": None, "has_token": False}

    async def upload_media(
        self, file_path: Path, caption: str = "", media_type: str = "image"
    ) -> dict:
        self._load_auth()
        if not self.access_token or not self.page_id:
            return {
                "success": False,
                "url": None,
                "error": "Facebook not configured. Go to Settings → Facebook Login to set up.",
            }
        return await asyncio.to_thread(
            self._sync_upload, file_path, caption, media_type
        )

    def _sync_upload(
        self, file_path: Path, caption: str, media_type: str
    ) -> dict:
        import requests

        endpoint = f"https://graph.facebook.com/{GRAPH_VERSION}/{self.page_id}/"
        if media_type == "image":
            endpoint += "photos"
            file_key = "source"
        elif media_type == "video":
            endpoint += "videos"
            file_key = "file"
        else:
            return {
                "success": False,
                "url": None,
                "error": f"Unsupported media type: {media_type}",
            }

        try:
            with open(file_path, "rb") as f:
                files = {file_key: f}
                data = {
                    "access_token": self.access_token,
                    "caption": caption[:2000],
                }
                resp = requests.post(endpoint, files=files, data=data, timeout=300)

            if resp.ok:
                result = resp.json()
                post_id = result.get("id", "")
                post_url = f"https://facebook.com/{post_id}"
                logger.info("Uploaded %s to Facebook: %s", media_type, post_url)
                return {"success": True, "url": post_url, "error": None}
            else:
                err_body = resp.text[:500]
                logger.warning("Facebook upload failed: %s", err_body)
                return {
                    "success": False,
                    "url": None,
                    "error": f"Facebook API error: {err_body}",
                }

        except Exception as e:
            logger.exception("Facebook upload exception")
            return {"success": False, "url": None, "error": str(e)}
