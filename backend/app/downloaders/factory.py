"""Downloader factory — maps platform string to downloader class."""

from pathlib import Path

from app.downloaders.base import BaseDownloader
from app.downloaders.instagram import InstagramDownloader
from app.downloaders.facebook import FacebookDownloader
from app.downloaders.tiktok import TikTokDownloader
from app.downloaders.youtube import YouTubeDownloader

_registry: dict[str, type[BaseDownloader]] = {
    "instagram": InstagramDownloader,
    "facebook": FacebookDownloader,
    "tiktok": TikTokDownloader,
    "youtube": YouTubeDownloader,
}


def get_downloader(platform: str, storage_dir: Path) -> BaseDownloader:
    """Create a downloader instance for the given platform."""
    cls = _registry.get(platform.lower())
    if not cls:
        raise ValueError(f"Unsupported platform: {platform}. Supported: {list(_registry.keys())}")
    return cls(storage_dir)


def supported_platforms() -> list[str]:
    return list(_registry.keys())
