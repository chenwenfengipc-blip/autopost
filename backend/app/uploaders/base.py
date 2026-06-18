"""Abstract base uploader for uploading processed media back to social platforms."""

from abc import ABC, abstractmethod
from pathlib import Path


class BaseUploader(ABC):
    """Abstract interface for platform-specific uploaders."""

    @abstractmethod
    async def upload_media(
        self, file_path: Path, caption: str = "", media_type: str = "image"
    ) -> dict:
        """Upload a media file to the platform.

        Returns a dict with at least {"success": bool, "url": str|None, "error": str|None}.
        """
        ...
