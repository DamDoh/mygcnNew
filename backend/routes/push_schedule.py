"""
Scheduled Push Notifications

Admins can schedule push broadcasts to be sent later. A background loop polls
every 60 seconds for due jobs and dispatches them via the existing push
infrastructure.
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List, Literal
from datetime import datetime, timezone, timedelta
import uuid
import asyncio
import logging

from core.database import db
from core.auth import get_current_user
from routes.push import send_push_notification_to_user

router = APIRouter(prefix="/push/schedule", tags=["Push Notifications"])
logger = logging.getLogger(__name__)


# ============== SCHEMAS ==============

class ScheduledPushAudience(BaseModel):
    """Audience filter for the scheduled push."""
    type: Literal["all", "role", "sector", "user"] = "all"
    value: Optional[str] = None  # role name, sector slug, or user_id


class ScheduledPushCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    body: str = Field(..., min_length=1, max_length=500)
    send_at: datetime  # ISO datetime, UTC
    audience: ScheduledPushAudience = Field(default_factory=ScheduledPushAudience)
    icon: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    tag: Optional[str] = None


class ScheduledPushOut(BaseModel):
    id: str
    title: str
    body: str
    send_at: datetime
    audience: ScheduledPushAudience
    status: str  # scheduled | sending | sent | cancelled | failed
    created_by: str
    created_at: datetime
    sent_at: Optional[datetime] = None
    delivered_count: int = 0
    failed_count: int = 0
    error: Optional[str] = None


# ============== HELPERS ==============

def _require_admin(user: dict):
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")


async def _resolve_audience(audience: ScheduledPushAudience) -> List[str]:
    """Resolve audience filter to a list of user_ids."""
    query: Dict[str, Any] = {}
    if audience.type == "all":
        pass
    elif audience.type == "role" and audience.value:
        query["role"] = audience.value
    elif audience.type == "sector" and audience.value:
        query["sector"] = audience.value
    elif audience.type == "user" and audience.value:
        return [audience.value]
    else:
        raise HTTPException(status_code=400, detail="Invalid audience filter")

    cursor = db.users.find(query, {"_id": 0, "id": 1})
    users = await cursor.to_list(length=100000)
    return [u["id"] for u in users if u.get("id")]


# ============== ENDPOINTS ==============

@router.post("", status_code=201)
async def create_scheduled_push(
    payload: ScheduledPushCreate,
    current_user: dict = Depends(get_current_user)
):
    _require_admin(current_user)

    send_at = payload.send_at
    if send_at.tzinfo is None:
        send_at = send_at.replace(tzinfo=timezone.utc)

    if send_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="send_at must be in the future")

    doc = {
        "id": str(uuid.uuid4()),
        "title": payload.title,
        "body": payload.body,
        "send_at": send_at,
        "audience": payload.audience.model_dump(),
        "icon": payload.icon,
        "data": payload.data,
        "tag": payload.tag,
        "status": "scheduled",
        "created_by": current_user["id"],
        "created_at": datetime.now(timezone.utc),
        "sent_at": None,
        "delivered_count": 0,
        "failed_count": 0,
        "error": None,
    }
    await db.scheduled_pushes.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


@router.get("")
async def list_scheduled_pushes(
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    _require_admin(current_user)
    query = {}
    if status:
        query["status"] = status
    cursor = db.scheduled_pushes.find(query, {"_id": 0}).sort("send_at", 1)
    items = await cursor.to_list(length=500)
    return {"items": items, "count": len(items)}


@router.delete("/{schedule_id}")
async def cancel_scheduled_push(
    schedule_id: str,
    current_user: dict = Depends(get_current_user)
):
    _require_admin(current_user)
    result = await db.scheduled_pushes.update_one(
        {"id": schedule_id, "status": "scheduled"},
        {"$set": {"status": "cancelled"}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Scheduled push not found or already processed")
    return {"message": "Scheduled push cancelled"}


# ============== BACKGROUND SCHEDULER ==============

_scheduler_task: Optional[asyncio.Task] = None
_scheduler_stop = asyncio.Event()


async def _process_due_pushes():
    """Find scheduled pushes that are due and dispatch them."""
    now = datetime.now(timezone.utc)
    cursor = db.scheduled_pushes.find({
        "status": "scheduled",
        "send_at": {"$lte": now},
    }, {"_id": 0})

    due = await cursor.to_list(length=50)
    if not due:
        return

    for push in due:
        push_id = push["id"]
        # Atomically claim the job
        claim = await db.scheduled_pushes.update_one(
            {"id": push_id, "status": "scheduled"},
            {"$set": {"status": "sending"}}
        )
        if claim.matched_count == 0:
            continue  # Already claimed by another worker / cancelled

        try:
            audience = ScheduledPushAudience(**(push.get("audience") or {"type": "all"}))
            user_ids = await _resolve_audience(audience)
            delivered = 0
            failed = 0
            for uid in user_ids:
                try:
                    ok = await send_push_notification_to_user(
                        user_id=uid,
                        title=push["title"],
                        body=push["body"],
                        icon=push.get("icon"),
                        data=push.get("data"),
                        tag=push.get("tag"),
                    )
                    if ok:
                        delivered += 1
                    else:
                        failed += 1
                except Exception as e:
                    logger.warning(f"Push to {uid} failed: {e}")
                    failed += 1

            await db.scheduled_pushes.update_one(
                {"id": push_id},
                {"$set": {
                    "status": "sent",
                    "sent_at": datetime.now(timezone.utc),
                    "delivered_count": delivered,
                    "failed_count": failed,
                }}
            )
            logger.info(f"Scheduled push {push_id} sent: delivered={delivered}, failed={failed}")
        except Exception as e:
            logger.exception(f"Failed to send scheduled push {push_id}")
            await db.scheduled_pushes.update_one(
                {"id": push_id},
                {"$set": {"status": "failed", "error": str(e)[:500]}}
            )


async def _scheduler_loop():
    """Poll every 60s for due scheduled pushes."""
    logger.info("Scheduled push background loop started")
    while not _scheduler_stop.is_set():
        try:
            await _process_due_pushes()
        except Exception:
            logger.exception("Scheduler iteration failed")
        try:
            await asyncio.wait_for(_scheduler_stop.wait(), timeout=60)
        except asyncio.TimeoutError:
            pass
    logger.info("Scheduled push background loop stopped")


def start_scheduler():
    """Call from FastAPI startup."""
    global _scheduler_task
    if _scheduler_task and not _scheduler_task.done():
        return
    _scheduler_stop.clear()
    _scheduler_task = asyncio.create_task(_scheduler_loop())


def stop_scheduler():
    """Call from FastAPI shutdown."""
    _scheduler_stop.set()
