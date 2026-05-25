"""
Pulse AI Scheduler
Background tasks that periodically check for proactive triggers and due reminders.
"""
import asyncio
import logging
from datetime import datetime, timedelta
from core.database import get_database
from pulse.concurrent_limiter import request_limiter

logger = logging.getLogger(__name__)

# Run every 2 hours (as per spec)
PULSE_SCHEDULER_INTERVAL = 7200  # seconds
BATCH_SIZE = 500  # Process users in batches to prevent DB overload
CONCURRENT_BATCHES = 3  # Max parallel batch workers


async def _run_proactive_triggers():
    """
    Run proactive triggers for active users.
    Checks: decision deadlines, overdue tasks, events starting soon, mentions, etc.

    REFACTORED: Batched processing with concurrency limits to prevent DB overload.
    """
    db = await get_database()
    now = datetime.utcnow()

    # Get active users: those who've logged in within last 30 days
    cutoff = now - timedelta(days=30)
    total_users = await db.users.count_documents({"last_login": {"$gte": cutoff}})

    if total_users == 0:
        logger.info("No active users for proactive triggers")
        return

    logger.info(f"Running proactive triggers for {total_users} active users (batch_size={BATCH_SIZE})")

    from services.pulse.proactive_service import check_proactive_triggers

    # Fetch users in batches
    processed = 0
    errors = 0
    semaphore = asyncio.Semaphore(CONCURRENT_BATCHES)

    async def process_batch(skip: int):
        nonlocal processed, errors
        async with semaphore:
            users = await db.users.find(
                {"last_login": {"$gte": cutoff}},
                {"_id": 1}
            ).skip(skip).limit(BATCH_SIZE).to_list(BATCH_SIZE)

            for user_doc in users:
                user_id = str(user_doc["_id"])
                # Use concurrent limiter per user
                if request_limiter.acquire(user_id):
                    try:
                        await check_proactive_triggers(user_id)
                        processed += 1
                    except Exception as e:
                        logger.error(f"Error checking proactive triggers for user {user_id}: {e}")
                        errors += 1
                    finally:
                        request_limiter.release(user_id)

    # Process batches in parallel with semaphore control
    batch_offsets = list(range(0, total_users, BATCH_SIZE))
    tasks = [process_batch(offset) for offset in batch_offsets]

    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)

    logger.info(f"Proactive triggers complete: {processed} processed, {errors} errors")


async def _dispatch_pulse_reminders():
    """
    Check for due Pulse AI personal reminders and send notifications.
    Reminders are stored in pulse_reminders collection.
    """
    db = await get_database()
    now = datetime.utcnow()

    # Find reminders where reminder_at <= now and not yet notified
    # Note: field 'notified' may not exist on older reminders; query matches both
    reminders = await db.pulse_reminders.find({
        "reminder_at": {"$lte": now},
        "notified": {"$ne": True}
    }).to_list(100)

    if not reminders:
        return

    logger.info(f"Dispatching {len(reminders)} Pulse AI reminders")

    from services.pulse.proactive_service import send_pulse_notification
    for rem in reminders:
        user_id = rem["user_id"]
        if not request_limiter.acquire(user_id):
            logger.warning(f"Rate limit hit for reminder dispatch: user {user_id}")
            continue
        try:
            text = rem.get("text", "")
            trigger = {
                "type": "reminder",
                "urgency": "medium",
                "title": "Reminder",
                "message": text,
                "action_url": None,
            }
            try:
                await send_pulse_notification(user_id, trigger)
                # Mark as notified to avoid duplicate
                await db.pulse_reminders.update_one(
                    {"_id": rem["_id"]},
                    {"$set": {"notified": True}}
                )
            except Exception as e:
                logger.error(f"Failed to send reminder {rem['_id']} to user {user_id}: {e}")
        finally:
            request_limiter.release(user_id)


async def _pulse_ai_scheduler_loop():
    """Main scheduler loop with crash recovery."""
    logger.info("Pulse AI scheduler loop started")
    # Initial delay to allow server startup
    await asyncio.sleep(30)

    from pulse.exceptions import LLMServiceError
    consecutive_failures = 0
    MAX_CONSECUTIVE_FAILURES = 5

    while True:
        try:
            await _run_proactive_triggers()
            await _dispatch_pulse_reminders()
            consecutive_failures = 0  # Reset on success
        except LLMServiceError as e:
            consecutive_failures += 1
            logger.error(f"Pulse AI scheduler LLM error ({consecutive_failures}/{MAX_CONSECUTIVE_FAILURES}): {e}")
            if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                logger.critical(f"Too many consecutive failures ({MAX_CONSECUTIVE_FAILURES}). "
                               f"Backing off for 300 seconds.")
                await asyncio.sleep(300)
                consecutive_failures = 0
        except Exception as e:
            consecutive_failures += 1
            logger.error(f"Pulse AI scheduler error ({consecutive_failures}): {e}", exc_info=True)
            if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                logger.critical(f"Too many consecutive failures. Backing off for 300 seconds.")
                await asyncio.sleep(300)
                consecutive_failures = 0

        await asyncio.sleep(PULSE_SCHEDULER_INTERVAL)


def start_pulse_ai_scheduler():
    """Start the Pulse AI scheduler as a background task."""
    asyncio.create_task(_pulse_ai_scheduler_loop())
    logger.info("Pulse AI scheduler background task created")
