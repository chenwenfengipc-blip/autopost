"""APScheduler setup — periodically checks overdue accounts."""

import asyncio
import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.store import get_accounts

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()
_in_progress: set[str] = set()  # account IDs currently being scanned


async def check_accounts():
    """Main tick: find overdue accounts and scan them."""
    try:
        accounts = await get_accounts()
    except Exception:
        logger.exception("Failed to read accounts for scheduler tick")
        return

    for account in accounts:
        if not account.get("is_active"):
            continue

        account_id = account["id"]

        # Skip if already being scanned
        if account_id in _in_progress:
            continue

        last = account.get("last_checked_at")
        interval_mins = account.get("check_interval_mins", 60)
        overdue = False

        if last is None:
            overdue = True
        else:
            try:
                last_dt = datetime.fromisoformat(last.replace("Z", "+00:00"))
                now_dt = datetime.now(timezone.utc)
                delta_mins = (now_dt - last_dt).total_seconds() / 60
                overdue = delta_mins >= interval_mins
            except (ValueError, TypeError):
                overdue = True

        if overdue:
            logger.info(
                "Account %s/%s is overdue for scan, triggering...",
                account["platform"],
                account["username"],
            )
            _in_progress.add(account_id)
            asyncio.create_task(_scan_account_safe(account_id))


async def _scan_account_safe(account_id: str):
    """Wrapper that catches all exceptions so a single failure doesn't crash others."""
    try:
        from app.orchestrator import scan_account
        await scan_account(account_id)
    except Exception:
        logger.exception("Scan failed for account %s", account_id)
    finally:
        _in_progress.discard(account_id)


def start_scheduler():
    scheduler.add_job(
        check_accounts,
        trigger=IntervalTrigger(minutes=1),
        id="check_accounts",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started — checking accounts every 60s")


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
