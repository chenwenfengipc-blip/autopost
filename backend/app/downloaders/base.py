"""Abstract base downloader and PostData dataclass."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class PostData:
    """Lightweight data object for a scraped post, before persistence."""
    platform_post_id: str
    platform: str
    media_type: str  # "image", "video", "carousel"
    url: str
    caption: str | None = None
    thumbnail_url: str | None = None
    media_count: int = 1
    children: list["PostData"] = field(default_factory=list)


class BaseDownloader(ABC):
    """Abstract interface for platform-specific downloaders."""

    def __init__(self, storage_dir: Path):
        self.storage_dir = storage_dir

    @abstractmethod
    async def validate_connection(self) -> bool:
        """Check if the platform is reachable."""
        ...

    @abstractmethod
    async def get_recent_posts(
        self, username: str, since: datetime | None = None, max_posts: int = 30
    ) -> list[PostData]:
        """Fetch metadata for recent posts since the given timestamp."""
        ...

    @abstractmethod
    async def download_media(
        self, post: PostData, target_dir: Path
    ) -> list[Path]:
        """Download all media items for a post. Returns local file paths."""
        ...

    @abstractmethod
    async def download_thumbnail(
        self, post: PostData, target_dir: Path
    ) -> Path | None:
        """Download a thumbnail for gallery preview."""
        ...
