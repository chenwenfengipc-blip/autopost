"""Facebook downloader using yt-dlp (best-effort for public pages/videos)."""

import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path

from app.downloaders.base import BaseDownloader, PostData

logger = logging.getLogger(__name__)


class FacebookDownloader(BaseDownloader):
    """Facebook public page downloader.

    NOTE: Facebook aggressively limits unauthenticated access.
    This downloader works best for public video pages and may not
    return all posts. For reliable access, cookie-based auth would
    be needed (future enhancement).
    """

    async def validate_connection(self) -> bool:
        try:
            import yt_dlp
            return True
        except Exception:
            return False

    async def get_recent_posts(
        self, username: str, since: datetime | None = None, max_posts: int = 20
    ) -> list[PostData]:
        return await asyncio.to_thread(self._sync_get_posts, username, since, max_posts)

    def _sync_get_posts(
        self, username: str, since: datetime | None, max_posts: int = 20
    ) -> list[PostData]:
        import yt_dlp

        # Try both page URL formats
        page_url = f"https://www.facebook.com/{username}/videos/"
        posts: list[PostData] = []

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": True,
            "playlistend": max_posts,
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(page_url, download=False)
                if not info:
                    return posts

                entries = info.get("entries") or []
                for entry in entries:
                    if not entry:
                        continue

                    post_id = entry.get("id", "")
                    if not post_id:
                        continue

                    pd = PostData(
                        platform_post_id=post_id,
                        platform="facebook",
                        media_type="video",
                        url=entry.get("url") or entry.get("webpage_url", ""),
                        caption=(entry.get("title") or entry.get("description", ""))[:2000],
                        thumbnail_url=entry.get("thumbnail"),
                    )
                    posts.append(pd)

        except yt_dlp.utils.DownloadError as e:
            logger.warning("yt-dlp error for Facebook page '%s': %s", username, e)
        except Exception as e:
            logger.exception("Unexpected error fetching Facebook posts for '%s'", username)

        return posts

    async def download_media(
        self, post: PostData, target_dir: Path
    ) -> list[Path]:
        return await asyncio.to_thread(self._sync_download, post, target_dir)

    def _sync_download(self, post: PostData, target_dir: Path) -> list[Path]:
        import yt_dlp

        target_dir.mkdir(parents=True, exist_ok=True)
        output_template = str(target_dir / "video.%(ext)s")

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "outtmpl": output_template,
            "format": "best[ext=mp4]/best",
            "merge_output_format": "mp4",
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([post.url])
            for f in target_dir.iterdir():
                if f.suffix.lower() in (".mp4", ".webm", ".mkv"):
                    return [f]
            return []
        except Exception as e:
            logger.exception("Failed to download Facebook video %s", post.platform_post_id)
            return []

    async def download_thumbnail(
        self, post: PostData, target_dir: Path
    ) -> Path | None:
        return await asyncio.to_thread(self._sync_thumbnail, post, target_dir)

    def _sync_thumbnail(self, post: PostData, target_dir: Path) -> Path | None:
        if not post.thumbnail_url:
            return None
        target_dir.mkdir(parents=True, exist_ok=True)
        fname = target_dir / f"thumb_{post.platform_post_id}.jpg"
        try:
            import requests
            resp = requests.get(post.thumbnail_url, timeout=30, headers={
                "User-Agent": "Mozilla/5.0"
            })
            resp.raise_for_status()
            fname.write_bytes(resp.content)
            return fname
        except Exception:
            return None
