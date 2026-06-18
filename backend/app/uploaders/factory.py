"""Uploader factory — get_uploader(platform) dispatcher."""

import logging

from app.uploaders.base import BaseUploader

logger = logging.getLogger(__name__)


def get_uploader(platform: str) -> BaseUploader:
    """Return the appropriate uploader for the given platform."""
    if platform == "instagram":
        from app.uploaders.instagram import InstagramUploader
        return InstagramUploader()
    elif platform == "tiktok":
        from app.uploaders.tiktok import TikTokUploader
        return TikTokUploader()
    elif platform == "facebook":
        from app.uploaders.facebook import FacebookUploader
        return FacebookUploader()
    elif platform == "youtube":
        from app.uploaders.youtube import YouTubeUploader
        return YouTubeUploader()
    else:
        raise ValueError(f"Unknown platform: {platform}")
