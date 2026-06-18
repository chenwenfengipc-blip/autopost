"""Pydantic schemas for API request/response validation."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


# ── Account ────────────────────────────────────────────────────────────────

class AccountCreate(BaseModel):
    platform: Literal["instagram", "facebook", "tiktok", "youtube"]
    username: str = Field(..., min_length=1, max_length=255)
    display_name: str | None = None
    check_interval_mins: int = Field(default=60, ge=1, le=1440)
    max_posts: int = Field(default=30, ge=1, le=200)


class AccountUpdate(BaseModel):
    platform: str | None = None
    username: str | None = None
    display_name: str | None = None
    is_active: bool | None = None
    check_interval_mins: int | None = Field(default=None, ge=1, le=1440)
    max_posts: int | None = Field(default=None, ge=1, le=200)


class AccountResponse(BaseModel):
    id: str
    platform: str
    username: str
    display_name: str | None = None
    is_active: bool = True
    check_interval_mins: int = 60
    max_posts: int = 30
    last_checked_at: str | None = None
    created_at: str
    post_count: int = 0


# ── Post ───────────────────────────────────────────────────────────────────

class PostResponse(BaseModel):
    id: str
    account_id: str
    platform: str
    platform_post_id: str
    media_type: str  # image, video, carousel
    url: str
    caption: str | None = None
    thumbnail_url: str | None = None
    is_downloaded: bool = False
    is_processed: bool = False
    is_uploaded: bool = False
    original_path: str | None = None
    processed_path: str | None = None
    media_count: int = 1
    downloaded_at: str | None = None
    processed_at: str | None = None
    uploaded_at: str | None = None
    uploaded_platform: str | None = None
    created_at: str


# ── Job ────────────────────────────────────────────────────────────────────

class JobResponse(BaseModel):
    id: str
    account_id: str | None = None
    job_type: str  # account_scan, download, process
    status: str  # pending, running, completed, failed
    post_ids: list[str] = []
    error: str | None = None
    details: dict[str, Any] | None = None
    started_at: str | None = None
    completed_at: str | None = None
    created_at: str


# ── Settings ───────────────────────────────────────────────────────────────

class ProcessingConfigUpdate(BaseModel):
    brightness_variance: float | None = Field(default=None, ge=0.0, le=0.5)
    contrast_variance: float | None = Field(default=None, ge=0.0, le=0.5)
    saturation_variance: float | None = Field(default=None, ge=0.0, le=0.5)
    hue_variance: float | None = Field(default=None, ge=0.0, le=0.3)
    auto_process: bool | None = None
    default_audio_track: str | None = None
    audio_volume_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    auto_upload_enabled: bool | None = None
    auto_upload_rules: dict[str, str] | None = None
    # AI Caption
    ai_provider: str | None = None
    openai_api_key: str | None = None
    gemini_api_key: str | None = None
    claude_api_key: str | None = None
    deepseek_api_key: str | None = None
    openrouter_api_key: str | None = None
    groq_api_key: str | None = None
    ai_caption_prompt: str | None = None


class ProcessingConfigResponse(BaseModel):
    brightness_variance: float
    contrast_variance: float
    saturation_variance: float
    hue_variance: float
    auto_process: bool
    default_audio_track: str | None = None
    audio_volume_ratio: float
    auto_upload_enabled: bool = False
    auto_upload_rules: dict[str, str] = {}
    # AI Caption
    ai_provider: str | None = None
    openai_api_key: str = ""
    gemini_api_key: str = ""
    claude_api_key: str = ""
    deepseek_api_key: str = ""
    openrouter_api_key: str = ""
    groq_api_key: str = ""
    ai_caption_prompt: str = ""


# ── Stats ──────────────────────────────────────────────────────────────────

class StatsResponse(BaseModel):
    total_accounts: int
    active_accounts: int
    total_posts: int
    downloaded_posts: int
    processed_posts: int
    recent_jobs: list[dict]


# ── Audio ──────────────────────────────────────────────────────────────────

class AudioTrackResponse(BaseModel):
    name: str
    path: str
    source: str  # "builtin" or "uploaded"
    size_bytes: int
