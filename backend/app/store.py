"""
JSON file store — all persistence in human-readable files.
Uses asyncio.Lock + atomic writes (tmp → rename) for safety.
"""

import json
import asyncio
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import settings

_lock = asyncio.Lock()


# ---------------------------------------------------------------------------
# Low-level primitives
# ---------------------------------------------------------------------------

async def _read_json(path: Path) -> list | dict:
    """Read a JSON file. Return [] for missing file, [] or {} otherwise."""
    if not path.exists():
        return [] if path.suffix == ".json" else {}
    content = await asyncio.to_thread(path.read_text, encoding="utf-8")
    return json.loads(content) if content.strip() else ([] if path.suffix == ".json" else {})


async def _write_json(path: Path, data: list | dict):
    """Atomically write a JSON file: write to .tmp, then os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    text = json.dumps(data, indent=2, ensure_ascii=False, default=str)
    await asyncio.to_thread(tmp.write_text, text, encoding="utf-8")
    await asyncio.to_thread(os.replace, str(tmp), str(path))


async def _append_jsonl(path: Path, entry: dict):
    """Append one JSON object as a single line to a JSONL file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(entry, ensure_ascii=False, default=str) + "\n"
    await asyncio.to_thread(_append_line, path, line)


def _append_line(path: Path, line: str):
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)


async def _read_jsonl(path: Path) -> list[dict]:
    """Read a JSONL file, return list of dicts. Empty list if missing."""
    if not path.exists():
        return []
    entries: list[dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uid() -> str:
    import uuid
    return uuid.uuid4().hex[:12]


# ---------------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------------

async def get_accounts(platform: str | None = None) -> list[dict]:
    async with _lock:
        accounts: list[dict] = await _read_json(settings.accounts_file)  # type: ignore[assignment]
    if platform:
        accounts = [a for a in accounts if a["platform"] == platform]
    return accounts


async def get_account(account_id: str) -> dict | None:
    accounts = await get_accounts()
    for a in accounts:
        if a["id"] == account_id:
            return a
    return None


async def save_account(account: dict) -> dict:
    """Create or update an account. Returns the saved account."""
    async with _lock:
        accounts: list[dict] = await _read_json(settings.accounts_file)  # type: ignore[assignment]
        if "id" not in account:
            # Create
            account["id"] = _uid()
            account["created_at"] = _now()
            account["last_checked_at"] = None
            account.setdefault("display_name", account["username"])
            account.setdefault("is_active", True)
            account.setdefault("check_interval_mins", 60)
            account.setdefault("max_posts", 30)
            accounts.append(account)
        else:
            # Update
            for i, a in enumerate(accounts):
                if a["id"] == account["id"]:
                    accounts[i] = account
                    break
            else:
                raise ValueError(f"Account {account['id']} not found")
        await _write_json(settings.accounts_file, accounts)
    return account


async def delete_account(account_id: str) -> bool:
    async with _lock:
        accounts: list[dict] = await _read_json(settings.accounts_file)  # type: ignore[assignment]
        new_accounts = [a for a in accounts if a["id"] != account_id]
        if len(new_accounts) == len(accounts):
            return False
        await _write_json(settings.accounts_file, new_accounts)
    return True


async def is_duplicate_account(platform: str, username: str, exclude_id: str | None = None) -> bool:
    accounts = await get_accounts()
    for a in accounts:
        if a["platform"] == platform and a["username"].lower() == username.lower():
            if exclude_id is None or a["id"] != exclude_id:
                return True
    return False


# ---------------------------------------------------------------------------
# Posts
# ---------------------------------------------------------------------------

async def get_posts(
    account_id: str | None = None,
    platform: str | None = None,
    media_type: str | None = None,
    processed: bool | None = None,
    uploaded: bool | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    async with _lock:
        posts: list[dict] = await _read_json(settings.posts_file)  # type: ignore[assignment]
    # Filter
    if account_id:
        posts = [p for p in posts if p["account_id"] == account_id]
    if platform:
        posts = [p for p in posts if p["platform"] == platform]
    if media_type:
        posts = [p for p in posts if p["media_type"] == media_type]
    if processed is not None:
        posts = [p for p in posts if p["is_processed"] == processed]
    if uploaded is not None:
        posts = [p for p in posts if p.get("is_uploaded", False) == uploaded]
    # Sort newest first
    posts.sort(key=lambda p: p.get("created_at", ""), reverse=True)
    return posts[offset : offset + limit]


async def get_post(post_id: str) -> dict | None:
    async with _lock:
        posts: list[dict] = await _read_json(settings.posts_file)  # type: ignore[assignment]
    for p in posts:
        if p["id"] == post_id:
            return p
    return None


async def get_post_count(account_id: str) -> int:
    """Count posts for an account without loading the full list."""
    posts = await get_posts(account_id=account_id, limit=1000000)
    return len(posts)


async def is_duplicate_post(platform: str, platform_post_id: str) -> bool:
    async with _lock:
        posts: list[dict] = await _read_json(settings.posts_file)  # type: ignore[assignment]
    for p in posts:
        if p["platform"] == platform and p["platform_post_id"] == platform_post_id:
            return True
    return False


async def save_post(post: dict) -> dict:
    """Create or update a post."""
    async with _lock:
        posts: list[dict] = await _read_json(settings.posts_file)  # type: ignore[assignment]
        if "id" not in post:
            post["id"] = _uid()
            post["created_at"] = _now()
            post.setdefault("is_downloaded", False)
            post.setdefault("is_processed", False)
            post.setdefault("is_uploaded", False)
            post.setdefault("media_count", 1)
            post.setdefault("caption", "")
            post.setdefault("thumbnail_url", None)
            post.setdefault("original_path", None)
            post.setdefault("processed_path", None)
            post.setdefault("downloaded_at", None)
            post.setdefault("processed_at", None)
            post.setdefault("uploaded_at", None)
            post.setdefault("uploaded_platform", None)
            posts.append(post)
        else:
            for i, p in enumerate(posts):
                if p["id"] == post["id"]:
                    posts[i] = post
                    break
            else:
                raise ValueError(f"Post {post['id']} not found")
        await _write_json(settings.posts_file, posts)
    return post


async def delete_post(post_id: str) -> bool:
    async with _lock:
        posts: list[dict] = await _read_json(settings.posts_file)  # type: ignore[assignment]
        new_posts = [p for p in posts if p["id"] != post_id]
        if len(new_posts) == len(posts):
            return False
        await _write_json(settings.posts_file, new_posts)
    return True


async def get_posts_by_account(account_id: str) -> list[dict]:
    """Get all posts for an account (for cascading delete)."""
    return await get_posts(account_id=account_id, limit=1000000)


# ---------------------------------------------------------------------------
# Jobs (append-only JSONL log)
# ---------------------------------------------------------------------------

async def append_job(job: dict) -> dict:
    """Append a job entry to the JSONL log."""
    job["id"] = _uid()
    job.setdefault("status", "pending")
    job.setdefault("error", None)
    job.setdefault("post_ids", [])
    job.setdefault("details", {})
    job["created_at"] = _now()
    await _append_jsonl(settings.jobs_file, job)
    return job


async def update_job(job_id: str, updates: dict) -> dict | None:
    """Update a job entry. Since JSONL is append-only, we read all, modify, rewrite."""
    async with _lock:
        jobs = await _read_jsonl(settings.jobs_file)
        for i, j in enumerate(jobs):
            if j["id"] == job_id:
                jobs[i] = {**j, **updates}
                # Rewrite entire JSONL
                path = settings.jobs_file
                text = "\n".join(
                    json.dumps(j, ensure_ascii=False, default=str) for j in jobs
                ) + "\n"
                await asyncio.to_thread(path.write_text, text, encoding="utf-8")
                return jobs[i]
    return None


async def get_jobs(limit: int = 50, status: str | None = None) -> list[dict]:
    """Get recent jobs, newest first."""
    jobs = await _read_jsonl(settings.jobs_file)
    if status:
        jobs = [j for j in jobs if j.get("status") == status]
    jobs.sort(key=lambda j: j.get("created_at", ""), reverse=True)
    return jobs[:limit]


async def get_job(job_id: str) -> dict | None:
    jobs = await _read_jsonl(settings.jobs_file)
    for j in jobs:
        if j["id"] == job_id:
            return j
    return None


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

DEFAULT_CONFIG: dict[str, Any] = {
    "brightness_variance": 0.15,
    "contrast_variance": 0.15,
    "saturation_variance": 0.15,
    "hue_variance": 0.05,
    "auto_process": True,
    "default_audio_track": None,
    "audio_volume_ratio": 0.3,
    "auto_upload_enabled": False,
    "auto_upload_rules": {
        "tiktok": "instagram",
        "instagram": "facebook",
        "facebook": "instagram",
    },
    # AI Caption Generation
    "ai_provider": None,  # None, "openai", "gemini", "claude", "deepseek", "openrouter", "groq"
    "openai_api_key": "",
    "gemini_api_key": "",
    "claude_api_key": "",
    "deepseek_api_key": "",
    "openrouter_api_key": "",
    "groq_api_key": "",
    "ai_caption_prompt": "",
}


async def get_config() -> dict:
    async with _lock:
        cfg: dict = await _read_json(settings.config_file)  # type: ignore[assignment]
    if not cfg:
        cfg = {**DEFAULT_CONFIG}
        await save_config(cfg)
    else:
        # Merge any missing default keys (e.g. after adding new features)
        merged = False
        for key, val in DEFAULT_CONFIG.items():
            if key not in cfg:
                cfg[key] = val
                merged = True
        if merged:
            await _write_json(settings.config_file, cfg)
    return cfg


async def save_config(config: dict) -> dict:
    async with _lock:
        await _write_json(settings.config_file, config)
    return config


# ---------------------------------------------------------------------------
# Startup: seed data files
# ---------------------------------------------------------------------------

async def seed_data_files():
    """Ensure all data files exist with valid defaults on startup."""
    async with _lock:
        # Config
        if not settings.config_file.exists():
            await _write_json(settings.config_file, DEFAULT_CONFIG)

        # Accounts
        if not settings.accounts_file.exists():
            await _write_json(settings.accounts_file, [])

        # Posts
        if not settings.posts_file.exists():
            await _write_json(settings.posts_file, [])

        # Jobs
        if not settings.jobs_file.exists():
            settings.jobs_file.write_text("", encoding="utf-8")
