"""Job history endpoints (read-only)."""

from fastapi import APIRouter, HTTPException

from app.store import get_jobs, get_job, get_account

router = APIRouter()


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


@router.get("/jobs")
async def list_jobs(status: str | None = None, limit: int = 50):
    jobs = await get_jobs(limit=limit, status=status)
    enriched = [await _enrich_account_info(j) for j in jobs]
    return enriched


@router.get("/jobs/{job_id}")
async def get_job_detail(job_id: str):
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return await _enrich_account_info(job)
