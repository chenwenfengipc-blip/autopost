"""Application configuration via pydantic-settings (env vars with defaults)."""

from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Server
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    LOG_LEVEL: str = "info"

    # Paths — relative to backend/ directory
    DATA_DIR: Path = Path("data")
    STORAGE_DIR: Path = Path("storage")
    STATIC_DIR: Path = Path("app/static")
    BUILTIN_AUDIO_DIR: Path = Path("app/static/audio")

    # Storage subdirectories
    @property
    def originals_dir(self) -> Path:
        return self.STORAGE_DIR / "originals"

    @property
    def processed_dir(self) -> Path:
        return self.STORAGE_DIR / "processed"

    @property
    def user_audio_dir(self) -> Path:
        return self.STORAGE_DIR / "audio"

    @property
    def accounts_file(self) -> Path:
        return self.DATA_DIR / "accounts.json"

    @property
    def posts_file(self) -> Path:
        return self.DATA_DIR / "posts.json"

    @property
    def jobs_file(self) -> Path:
        return self.DATA_DIR / "jobs.jsonl"

    @property
    def config_file(self) -> Path:
        return self.DATA_DIR / "config.json"

    model_config = {"env_prefix": "AUTOPOST_", "case_sensitive": True}


settings = Settings()
