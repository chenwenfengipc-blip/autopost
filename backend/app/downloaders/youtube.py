"""YouTube downloader using yt-dlp."""

import asyncio
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

from app.downloaders.base import BaseDownloader, PostData

logger = logging.getLogger(__name__)


class YouTubeDownloader(BaseDownloader):
    """Download videos from YouTube channels using yt-dlp."""

    async def validate_connection(self) -> bool:
        try:
            import yt_dlp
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
        import yt_dlp

        # Normalize username: if it doesn't start with @ or UC, treat as handle
        channel_ref = username.strip()
        if channel_ref.startswith("http"):
            url = channel_ref
        elif channel_ref.startswith("UC") and len(channel_ref) == 24:
            url = f"https://www.youtube.com/channel/{channel_ref}"
        else:
            # Treat as handle
            handle = channel_ref.lstrip("@")
            url = f"https://www.youtube.com/@{handle}"

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": True,
            "force_generic_extractor": False,
            "playlistend": max_posts,
            "extractor_args": {"youtube": {"skip": ["dash", "hls"]}},
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except Exception as e:
            logger.warning("YouTube fetch failed for %s: %s", username, e)
            return []

        if not info:
            return []

        # yt-dlp returns playlist/video entries
        entries = info.get("entries", [info] if info.get("id") else [])
        results: list[PostData] = []

        for entry in entries:
            if not entry or not entry.get("id"):
                continue

            video_id = entry["id"]

            # YouTube video IDs are exactly 11 chars — skip channel/playlist entries
            if len(video_id) != 11:
                continue

            upload_date_str = entry.get("upload_date")  # YYYYMMDD format
            uploaded_at = None
            if upload_date_str and len(upload_date_str) == 8:
                try:
                    uploaded_at = datetime.strptime(upload_date_str, "%Y%m%d").replace(
                        tzinfo=timezone.utc
                    )
                except ValueError:
                    pass

            # Filter by since if provided
            if since and uploaded_at and uploaded_at < since:
                continue

            title = entry.get("title", "")
            description = entry.get("description", "")
            # Combine title and description as caption (truncated)
            caption = title
            if description:
                caption = f"{title}\n\n{description}"
            if len(caption) > 2000:
                caption = caption[:2000]

            thumb = entry.get("thumbnail") or entry.get("thumbnails", [{}])[0].get("url") if entry.get("thumbnails") else None

            results.append(PostData(
                platform_post_id=video_id,
                platform="youtube",
                media_type="video",
                url=f"https://www.youtube.com/watch?v={video_id}",
                caption=caption,
                thumbnail_url=thumb,
                media_count=1,
            ))

        logger.info("YouTube: found %d videos for %s", len(results), username)
        return results

    async def download_media(self, post: PostData, output_dir: Path) -> list[Path]:
        """Download a single YouTube video."""
        return await asyncio.to_thread(self._sync_download, post, output_dir)

    def _sync_download(self, post: PostData, output_dir: Path) -> list[Path]:
        import yt_dlp

        output_dir.mkdir(parents=True, exist_ok=True)
        output_template = str(output_dir / "%(id)s.%(ext)s")

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "outtmpl": output_template,
            "format": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
            "merge_output_format": "mp4",
            "extractor_args": {"youtube": {"skip": ["dash", "hls"]}},
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([post.url])
        except Exception as e:
            logger.warning("YouTube download failed for %s: %s", post.platform_post_id, e)
            return []

        # Find downloaded file
        files = sorted(output_dir.iterdir())
        if files:
            # Rename to a clean filename
            video_path = files[-1]
            new_path = output_dir / f"video{video_path.suffix}"
            if video_path != new_path:
                video_path.rename(new_path)
            return [new_path]
        return []

    async def download_thumbnail(self, post: PostData, output_dir: Path) -> Path | None:
        """Download YouTube video thumbnail."""
        import yt_dlp

        output_dir.mkdir(parents=True, exist_ok=True)
        thumb_path = output_dir / "thumb.jpg"

        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "outtmpl": str(output_dir / "%(id)s.%(ext)s"),
            "writethumbnail": True,
            "skip_download": True,
            "extractor_args": {"youtube": {"skip": ["dash", "hls"]}},
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([post.url])
            # Find downloaded thumbnail
            for f in output_dir.iterdir():
                if f.suffix in (".jpg", ".png", ".webp") and "thumb" not in f.name:
                    f.rename(thumb_path)
                    return thumb_path if thumb_path.exists() else None
        except Exception:
            pass
        return None
