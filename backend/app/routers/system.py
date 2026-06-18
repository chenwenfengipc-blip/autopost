"""Health check and stats endpoints."""

from fastapi import APIRouter

from app.store import get_accounts, get_posts, get_jobs, get_config, get_account

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "ok"}


async def _enrich_account_info(job: dict) -> dict:
    """Fill in platform/username from the account if missing."""
    if job.get("platform") and job.get("username"):
        return job
    account_id = job.get("account_id")
    if account_id:
        acct = await get_account(account_id)
        if acct:
            if not job.get("platform"):
                job["platform"] = acct.get("platform")
            if not job.get("username"):
                job["username"] = acct.get("display_name") or acct.get("username")
    return job


@router.get("/stats")
async def stats():
    accounts = await get_accounts()
    posts = await get_posts(limit=1000000)
    recent_jobs = await get_jobs(limit=5)
    enriched_jobs = [await _enrich_account_info(j) for j in recent_jobs]

    return {
        "total_accounts": len(accounts),
        "active_accounts": len([a for a in accounts if a.get("is_active")]),
        "total_posts": len(posts),
        "downloaded_posts": len([p for p in posts if p.get("is_downloaded")]),
        "processed_posts": len([p for p in posts if p.get("is_processed")]),
        "recent_jobs": enriched_jobs,
    }
