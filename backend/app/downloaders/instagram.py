"""Instagram downloader using instagrapi.

Instagram blocks all unauthenticated programmatic access in 2026.
This downloader optionally uses a cached login session for reliable access.

- If an instagrapi session file exists → use it (credentials were entered once)
- If not → fall back to public extraction (will likely return empty — logged as warning)
- The session file is stored at data/instagram_session.json — no passwords stored.
"""

import asyncio
import json
import logging
import pickle
from datetime import datetime, timezone
from pathlib import Path

from app.downloaders.base import BaseDownloader, PostData

logger = logging.getLogger(__name__)

SESSION_FILE = Path("data") / "instagram_session.json"


class InstagramDownloader(BaseDownloader):
    def __init__(self, storage_dir: Path):
        super().__init__(storage_dir)
        self._client = None

    def _get_client(self):
        """Return a cached or new instagrapi client with optional session."""
        if self._client is not None:
            return self._client

        from instagrapi import Client
        cl = Client()
        cl.delay_range = [3, 6]  # polite delays

        # Try to load cached session
        if SESSION_FILE.exists():
            try:
                settings = json.loads(SESSION_FILE.read_text())
                cl.set_settings(settings)
                cl.get_timeline_feed()  # verify session is still valid
                logger.info("Instagram: loaded cached session")
                self._client = cl
                return cl
            except Exception as e:
                logger.warning("Instagram: cached session invalid (%s), will try public", e)
                # Don't clear the session file — keep it for retry later

        self._client = cl
        return cl

    @staticmethod
    def save_session(username: str, password: str) -> bool:
        """One-time login to create a cached session file.
        Returns True if login succeeded. The password is NOT stored —
        only the session cookie data is saved.
        """
        from instagrapi import Client
        cl = Client()
        try:
            cl.login(username, password)
            settings = cl.get_settings()
            SESSION_FILE.write_text(json.dumps(settings, indent=2, default=str))
            logger.info("Instagram session saved for @%s", username)
            return True
        except Exception as e:
            logger.error("Instagram login failed for @%s: %s", username, e)
            return False

    @staticmethod
    def clear_session():
        if SESSION_FILE.exists():
            SESSION_FILE.unlink()
            logger.info("Instagram session cleared")

    async def validate_connection(self) -> bool:
        try:
            from instagrapi import Client
            return True
        except Exception:
            return False

    async def get_recent_posts(
        self, username: str, since: datetime | None = None, max_posts: int = 30
    ) -> list[PostData]:
        return await asyncio.to_thread(self._sync_get_posts, username, since, max_posts)

    def _sync_get_posts(
        self, username: str, since: datetime | None, max_posts: int = 30
    ) -> list[PostData]:
        cl = self._get_client()
        posts: list[PostData] = []

        try:
            user_id = cl.user_id_from_username(username)
            medias = cl.user_medias(user_id, amount=max_posts)

            for media in medias:
                post_date = media.taken_at.replace(tzinfo=timezone.utc) if media.taken_at else None
                if since and post_date and post_date <= since:
                    continue

                media_type = "image"
                if media.media_type == 2:
                    media_type = "video"
                elif media.media_type == 8:
                    media_type = "carousel"

                pd = PostData(
                    platform_post_id=str(media.id),
                    platform="instagram",
                    media_type=media_type,
                    url=f"https://www.instagram.com/p/{media.code}/",
                    caption=(media.caption_text or "")[:2000],
                    thumbnail_url=str(media.thumbnail_url) if media.thumbnail_url else None,
                    media_count=media.media_count if hasattr(media, 'media_count') else 1,
                )
                posts.append(pd)

        except Exception as e:
            if "login_required" in str(e).lower() or "not authorized" in str(e).lower():
                logger.warning(
                    "Instagram: login required for @%s. "
                    "Go to Settings → Instagram Login to set up credentials (one-time).", username
                )
            else:
                logger.warning("Instagram: could not fetch posts for @%s: %s", username, e)

        return posts

    async def download_media(
        self, post: PostData, target_dir: Path
    ) -> list[Path]:
        return await asyncio.to_thread(self._sync_download, post, target_dir)

    def _sync_download(self, post: PostData, target_dir: Path) -> list[Path]:
        cl = self._get_client()
        target_dir.mkdir(parents=True, exist_ok=True)
        downloaded: list[Path] = []

        try:
            media_pk = int(post.platform_post_id)
            media = cl.media_info(media_pk)

            if media.media_type == 1:  # Image
                path = cl.photo_download(media_pk, str(target_dir))
                if path:
                    downloaded.append(Path(path))

            elif media.media_type == 2:  # Video
                path = cl.video_download(media_pk, str(target_dir))
                if path:
                    downloaded.append(Path(path))

            elif media.media_type == 8:  # Carousel
                paths = cl.album_download(media_pk, str(target_dir))
                for p in (paths or []):
                    downloaded.append(Path(p))

            # Rename files to consistent naming
            for i, f in enumerate(sorted(downloaded)):
                ext = f.suffix.lower()
                new_name = target_dir / f"media_{i+1}{ext}"
                if f != new_name:
                    f.rename(new_name)
                    downloaded[i] = new_name

        except Exception as e:
            logger.warning("Instagram: failed to download post %s: %s", post.platform_post_id, e)

        return downloaded

    async def download_thumbnail(
        self, post: PostData, target_dir: Path
    ) -> Path | None:
        if not post.thumbnail_url:
            return None
        target_dir.mkdir(parents=True, exist_ok=True)
        fname = target_dir / f"thumb_{post.platform_post_id}.jpg"
        try:
            import requests
            resp = requests.get(post.thumbnail_url, timeout=30, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            })
            resp.raise_for_status()
            fname.write_bytes(resp.content)
            return fname
        except Exception:
            return None
