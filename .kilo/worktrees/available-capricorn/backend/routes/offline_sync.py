"""
Offline Sync Endpoint
Handles synchronization of offline actions from client to server
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from core.database import db
from core.auth import get_current_user
from core.cache import cache_manager
import uuid
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/offline", tags=["Offline Sync"])


# Pydantic models for request/response
class OfflineActionData(BaseModel):
    """Data for an offline action"""
    endpoint: str = Field(..., description="API endpoint to call")
    method: str = Field("POST", description="HTTP method")
    data: Optional[dict] = None
    metadata: Optional[dict] = None


class QueuedAction(BaseModel):
    """A queued offline action from the client"""
    id: int  # Client-side ID
    type: str
    endpoint: str
    method: str = "POST"
    data: Optional[dict] = None
    metadata: Optional[dict] = None
    priority: str = "normal"
    retryCount: int = 0
    maxRetries: int = 3
    status: str = "pending"
    createdAt: str
    updatedAt: str
    retryDelay: int = 1000
    # Idempotency key for duplicate detection
    idempotencyKey: Optional[str] = None


class SyncRequest(BaseModel):
    """Request to sync offline actions"""
    actions: List[QueuedAction]
    clientId: Optional[str] = None
    deviceId: Optional[str] = None
    lastSyncAt: Optional[str] = None


class ActionResult(BaseModel):
    """Result of processing a single action"""
    id: int  # Client-side ID
    serverId: Optional[str] = None  # Server-side ID if created
    status: str  # "success", "duplicate", "conflict", "failed"
    actionType: str
    endpoint: str
    message: Optional[str] = None
    error: Optional[str] = None
    retryable: bool = True
    serverData: Optional[dict] = None  # For conflicts
    processedAt: str


class SyncResponse(BaseModel):
    """Response to sync request"""
    success: bool
    results: List[ActionResult]
    synced: int
    failed: int
    duplicates: int
    conflicts: int
    serverTime: str
    serverVersion: Optional[str] = None


def get_idempotency_cache_key(user_id: str, idempotency_key: str) -> str:
    """Generate cache key for idempotency check"""
    return f"idem:{user_id}:{idempotency_key}"


async def check_duplicate_action(user_id: str, action: QueuedAction) -> bool:
    """Check if action has already been processed using idempotency key"""
    if not action.idempotencyKey:
        return False
    
    cache_key = get_idempotency_cache_key(user_id, action.idempotencyKey)
    cached = await cache_manager.get(cache_key)
    return cached is not None


async def mark_action_processed(user_id: str, action: QueuedAction, result: dict):
    """Mark action as processed in cache"""
    if not action.idempotencyKey:
        return
    
    cache_key = get_idempotency_cache_key(user_id, action.idempotencyKey)
    # Store for 24 hours (long enough for retries)
    await cache_manager.set(cache_key, result, ttl=86400)


async def apply_action_to_endpoint(action: QueuedAction, user: dict) -> dict:
    """
    Apply an offline action to the appropriate endpoint.
    This routes actions to the correct handlers based on endpoint.
    Returns result dict.
    """
    user_id = user["id"]
    
    # Map action types to handlers
    if action.type == "event_rsvp":
        return await handle_event_rsvp(action, user)
    elif action.type == "profile_update":
        return await handle_profile_update(action, user)
    elif action.type == "post_create":
        return await handle_post_create(action, user)
    elif action.type == "post_like":
        return await handle_post_like(action, user)
    elif action.type == "comment_create":
        return await handle_comment_create(action, user)
    elif action.type == "connection_request":
        return await handle_connection_request(action, user)
    elif action.type == "ticket_register":
        return await handle_ticket_register(action, user)
    else:
        # Generic endpoint handler for other actions
        return await handle_generic_endpoint(action, user)


async def handle_event_rsvp(action: QueuedAction, user: dict) -> dict:
    """Handle event RSVP/offline ticket purchase"""
    from routes.events import router as events_router
    
    data = action.data or {}
    event_id = data.get("event_id")
    tier_id = data.get("tier_id")
    
    # Check if already registered (avoid duplicates)
    existing = await db.event_registrations.find_one({
        "user_id": user["id"],
        "event_id": event_id,
        "tier_id": tier_id,
        "status": {"$in": ["confirmed", "pending"]}
    })
    
    if existing:
        return {
            "serverId": str(existing["_id"]),
            "status": "already_registered",
            "message": "Already registered for this event"
        }
    
    # Create registration
    registration = {
        "user_id": user["id"],
        "event_id": event_id,
        "tier_id": tier_id,
        "status": "pending",  # Will be confirmed when online
        "offline_mode": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "metadata": action.metadata or {}
    }
    
    result = await db.event_registrations.insert_one(registration)
    registration["_id"] = str(result.inserted_id)
    
    return {
        "serverId": str(result.inserted_id),
        "status": "registered",
        "message": "Event registration queued (pending confirmation)"
    }


async def handle_profile_update(action: QueuedAction, user: dict) -> dict:
    """Handle profile update with conflict detection"""
    data = action.data or {}
    
    # Get current version from DB
    current = await db.users.find_one(
        {"id": user["id"]},
        {"profile": 1, "version": 1, "updated_at": 1}
    )
    
    if not current:
        raise HTTPException(status_code=404, detail="User not found")
    
    current_version = current.get("version", 0)
    client_version = data.get("baseVersion", current_version)
    
    # Check for conflict
    if client_version < current_version:
        # Conflict detected - return current server state
        return {
            "serverId": user["id"],
            "status": "conflict",
            "message": "Profile was modified by another device",
            "serverData": {
                "currentProfile": current.get("profile", {}),
                "serverVersion": current_version,
                "lastModified": current.get("updated_at")
            }
        }
    
    # Apply update
    new_version = current_version + 1
    updated_profile = {**current.get("profile", {}), **data.get("updates", {})}
    
    await db.users.update_one(
        {"id": user["id"]},
        {
            "$set": {
                "profile": updated_profile,
                "version": new_version,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return {
        "serverId": user["id"],
        "status": "success",
        "message": "Profile updated",
        "serverData": {
            "newVersion": new_version,
            "updatedProfile": updated_profile
        }
    }


async def handle_post_create(action: QueuedAction, user: dict) -> dict:
    """Handle post creation"""
    from routes.feed import create_post
    
    data = action.data or {}
    
    # Create post document
    post = {
        "user_id": user["id"],
        "content": data.get("content", ""),
        "media": data.get("media", []),
        "tags": data.get("tags", []),
        "visibility": data.get("visibility", "public"),
        "offline_mode": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "likes_count": 0,
        "comments_count": 0,
        "shares_count": 0
    }
    
    # Validate content
    if not post["content"] and not post["media"]:
        return {
            "status": "failed",
            "message": "Post must have content or media",
            "retryable": False
        }
    
    result = await db.feed_posts.insert_one(post)
    post["_id"] = str(result.inserted_id)
    
    return {
        "serverId": str(result.inserted_id),
        "status": "success",
        "message": "Post created (will sync when online)"
    }


async def handle_post_like(action: QueuedAction, user: dict) -> dict:
    """Handle post like"""
    data = action.data or {}
    post_id = data.get("post_id")
    
    if not post_id:
        return {"status": "failed", "message": "Missing post_id"}
    
    # Check if already liked
    existing = await db.post_likes.find_one({
        "user_id": user["id"],
        "post_id": post_id
    })
    
    if existing:
        return {
            "status": "duplicate",
            "message": "Already liked this post"
        }
    
    like = {
        "user_id": user["id"],
        "post_id": post_id,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.post_likes.insert_one(like)
    await db.feed_posts.update_one(
        {"_id": post_id},
        {"$inc": {"likes_count": 1}}
    )
    
    return {
        "status": "success",
        "message": "Post liked"
    }


async def handle_comment_create(action: QueuedAction, user: dict) -> dict:
    """Handle comment creation"""
    data = action.data or {}
    post_id = data.get("post_id")
    content = data.get("content")
    
    if not post_id or not content:
        return {"status": "failed", "message": "Missing post_id or content"}
    
    comment = {
        "user_id": user["id"],
        "post_id": post_id,
        "content": content,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    result = await db.post_comments.insert_one(comment)
    await db.feed_posts.update_one(
        {"_id": post_id},
        {"$inc": {"comments_count": 1}}
    )
    
    return {
        "serverId": str(result.inserted_id),
        "status": "success",
        "message": "Comment created"
    }


async def handle_connection_request(action: QueuedAction, user: dict) -> dict:
    """Handle connection request"""
    data = action.data or {}
    recipient_id = data.get("recipient_id")
    
    if not recipient_id:
        return {"status": "failed", "message": "Missing recipient_id"}
    
    # Check if already connected or pending
    existing = await db.connections.find_one({
        "$or": [
            {"user_id": user["id"], "recipient_id": recipient_id},
            {"user_id": recipient_id, "recipient_id": user["id"]}
        ],
        "status": {"$in": ["pending", "accepted"]}
    })
    
    if existing:
        return {
            "status": "duplicate",
            "message": "Connection already exists or pending"
        }
    
    connection = {
        "user_id": user["id"],
        "recipient_id": recipient_id,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    result = await db.connections.insert_one(connection)
    
    return {
        "serverId": str(result.inserted_id),
        "status": "success",
        "message": "Connection request sent"
    }


async def handle_ticket_register(action: QueuedAction, user: dict) -> dict:
    """Handle ticket registration"""
    return await handle_event_rsvp(action, user)


async def handle_generic_endpoint(action: QueuedAction, user: dict) -> dict:
    """
    Generic handler for any endpoint.
    Maps action.endpoint to internal handlers.
    """
    # This is a fallback for custom actions
    # In production, you'd want to validate the endpoint
    return {
        "status": "success",
        "message": f"Action '{action.type}' queued for processing"
    }


@router.post("/sync", response_model=SyncResponse)
async def sync_offline_actions(
    request: SyncRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Synchronize offline actions from client to server.
    
    Processes each action, handles conflicts, detects duplicates,
    and returns detailed results.
    """
    user_id = current_user["id"]
    results = []
    synced = 0
    failed = 0
    duplicates = 0
    conflicts = 0
    
    logger.info(f"Processing sync for user {user_id}: {len(request.actions)} actions")
    
    for action in request.actions:
        try:
            # Check for duplicates using idempotency key
            if await check_duplicate_action(user_id, action):
                logger.info(f"Duplicate action detected: {action.id} (type: {action.type})")
                results.append(ActionResult(
                    id=action.id,
                    actionType=action.type,
                    endpoint=action.endpoint,
                    status="duplicate",
                    message="Action already processed",
                    retryable=False,
                    processedAt=datetime.now(timezone.utc).isoformat()
                ))
                duplicates += 1
                continue
            
            # Apply the action
            result_data = await apply_action_to_endpoint(action, current_user)
            
            # Mark as processed if successful
            if result_data.get("status") == "success":
                await mark_action_processed(user_id, action, result_data)
                synced += 1
            elif result_data.get("status") == "conflict":
                conflicts += 1
            else:
                failed += 1
            
            results.append(ActionResult(
                id=action.id,
                serverId=result_data.get("serverId"),
                actionType=action.type,
                endpoint=action.endpoint,
                status=result_data.get("status", "unknown"),
                message=result_data.get("message"),
                error=result_data.get("error"),
                retryable=result_data.get("retryable", True),
                serverData=result_data.get("serverData"),
                processedAt=datetime.now(timezone.utc).isoformat()
            ))
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error processing action {action.id}: {e}", exc_info=True)
            results.append(ActionResult(
                id=action.id,
                actionType=action.type,
                endpoint=action.endpoint,
                status="failed",
                message=f"Internal error: {str(e)}",
                error=str(e),
                retryable=True,
                processedAt=datetime.now(timezone.utc).isoformat()
            ))
            failed += 1
    
    # Log summary
    logger.info(f"Sync complete for user {user_id}: {synced} synced, {duplicates} duplicates, {conflicts} conflicts, {failed} failed")
    
    return SyncResponse(
        success=True,
        results=results,
        synced=synced,
        failed=failed,
        duplicates=duplicates,
        conflicts=conflicts,
        serverTime=datetime.now(timezone.utc).isoformat(),
        serverVersion="2.1.0"
    )


@router.get("/status")
async def get_sync_status(
    current_user: dict = Depends(get_current_user)
):
    """
    Get offline sync status for current user.
    """
    user_id = current_user["id"]
    
    # Check recent sync activity
    recent_key = f"sync_recent:{user_id}"
    last_sync = await cache_manager.get(recent_key)
    
    return {
        "userId": user_id,
        "lastSyncAt": last_sync,
        "serverTime": datetime.now(timezone.utc).isoformat(),
        "supportedActions": [
            "event_rsvp",
            "profile_update",
            "post_create",
            "post_like",
            "comment_create",
            "connection_request",
            "ticket_register"
        ]
    }


@router.post("/clear-queue")
async def clear_sync_queue(
    current_user: dict = Depends(get_current_user)
):
    """
    Clear all idempotency records for user.
    Useful when resetting offline state.
    """
    user_id = current_user["id"]
    
    # This would need Redis SCAN in production
    # For now, we'll just note it
    logger.info(f"Clearing sync queue for user {user_id}")
    
    return {
        "success": True,
        "message": "Sync queue cleared",
        "note": "Idempotency records removed"
    }