"""Account CRUD + scan trigger endpoints."""

from fastapi import APIRouter, HTTPException

from app.schemas import AccountCreate, AccountUpdate, AccountResponse
from app.store import (
    get_accounts,
    get_account,
    save_account,
    delete_account,
    is_duplicate_account,
    get_post_count,
)

router = APIRouter()


@router.get("/accounts", response_model=list[AccountResponse])
async def list_accounts(platform: str | None = None):
    accounts = await get_accounts(platform=platform)
    result = []
    for a in accounts:
        count = await get_post_count(a["id"])
        result.append({**a, "post_count": count})
    return result


@router.post("/accounts", response_model=AccountResponse, status_code=201)
async def create_account(data: AccountCreate):
    if await is_duplicate_account(data.platform, data.username):
        raise HTTPException(
            status_code=409,
            detail=f"Account {data.username} on {data.platform} already exists.",
        )
    account = await save_account(data.model_dump())
    return {**account, "post_count": 0}


@router.get("/accounts/{account_id}", response_model=AccountResponse)
async def get_account_detail(account_id: str):
    account = await get_account(account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    count = await get_post_count(account_id)
    return {**account, "post_count": count}


@router.post("/accounts/{account_id}/scan")
async def scan_account_endpoint(account_id: str):
    """Trigger an immediate scan for this account."""
    account = await get_account(account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    from app.orchestrator import scan_account

    # Fire and forget so the request doesn't hang
    import asyncio
    asyncio.create_task(scan_account(account_id))
    return {"status": "started", "account_id": account_id}


@router.put("/accounts/{account_id}", response_model=AccountResponse)
async def update_account(account_id: str, data: AccountUpdate):
    existing = await get_account(account_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Account not found")

    # Check for duplicate if platform or username changes
    new_platform = data.platform or existing["platform"]
    new_username = data.username or existing["username"]
    if (
        new_platform != existing["platform"]
        or new_username.lower() != existing["username"].lower()
    ):
        if await is_duplicate_account(new_platform, new_username, exclude_id=account_id):
            raise HTTPException(
                status_code=409,
                detail=f"Account {new_username} on {new_platform} already exists.",
            )

    updates = data.model_dump(exclude_unset=True)
    updated = {**existing, **updates}
    await save_account(updated)
    count = await get_post_count(account_id)
    return {**updated, "post_count": count}


@router.delete("/accounts/{account_id}", status_code=204)
async def delete_account_endpoint(account_id: str):
    account = await get_account(account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    # Delete associated posts and their media files
    from app.store import get_posts_by_account, delete_post
    import shutil
    from app.config import settings as app_settings

    posts = await get_posts_by_account(account_id)
    for post in posts:
        # Delete media files
        for path_key in ("original_path", "processed_path"):
            file_path = post.get(path_key)
            if file_path:
                full_path = app_settings.STORAGE_DIR / file_path
                if full_path.exists():
                    full_path.unlink()
        await delete_post(post["id"])

    # Delete account
    await delete_account(account_id)
