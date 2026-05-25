"""
GCN SSE (Server-Sent Events) Endpoint
SSE fallback for clients without WebSocket support

Author: GCN Development Team
"""

import asyncio
import json
import logging
import os
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
import jwt

from core.database import db
from core.cache import cache_manager

logger = logging.getLogger(__name__)

router = APIRouter()

# JWT Configuration - use the same secret as main auth
JWT_SECRET = os.environ.get("JWT_SECRET", "gcn-jwt-secret-key-2026-secure-production-ready-64chars-ok")
JWT_ALGORITHM = "HS256"


async def verify_sse_token(token: str) -> Optional[dict]:
    """Verify JWT token for SSE connection"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        
        if not user_id:
            return None
        
        user = await db.users.find_one({"id": user_id})
        if not user:
            return None
        # Check if password was changed (session invalidation)
        token_pwd_changed = payload.get("pwd_changed_at")
        db_pwd_changed = user.get("password_changed_at")
        if db_pwd_changed is not None and token_pwd_changed != db_pwd_changed:
            return None
        return user
        
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


async def sse_generator(user_id: str, user_channels: list):
    """
    Generate SSE events for the client
    
    Events are sent in the format:
    data: {"event": "...", "channel": "...", "timestamp": "...", "data": {...}}
    """
    import json
    
    yield f"data: {json.dumps({'event': 'connected', 'channel': 'sse', 'timestamp': datetime.now(timezone.utc).isoformat(), 'data': {'status': 'connected', 'user_id': user_id}})}\n\n"
    
    # Subscribe to Redis channel for feed events
    pubsub = None
    if cache_manager.is_available:
        try:
            from core.cache import cache_manager as cm
            pubsub = await cm.subscribe("gcn:sse:feed")
            if pubsub:
                logger.info(f"SSE user {user_id} subscribed to feed events channel")
        except Exception as e:
            logger.warning(f"Failed to subscribe to feed events: {e}")
    
    try:
        heartbeat_counter = 0
        while True:
            # Check for Redis messages with short timeout
            if pubsub:
                try:
                    message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=0.5)
                    if message and message['type'] == 'message':
                        # Redis returns bytes; decode to string
                        raw_data = message['data']
                        if isinstance(raw_data, bytes):
                            raw_data = raw_data.decode('utf-8')
                        data = json.loads(raw_data)
                        # Forward the event to client
                        yield f"data: {json.dumps({'event': data.get('event', 'feed_event'), 'channel': 'feed', 'timestamp': data.get('timestamp', datetime.now(timezone.utc).isoformat()), 'data': data.get('data', {})})}\n\n"
                except asyncio.TimeoutError:
                    pass
                except Exception as e:
                    logger.error(f"Error reading from pubsub: {e}")
            
            # Send heartbeat every 30 seconds
            heartbeat_counter += 1
            if heartbeat_counter >= 30:  # 30 * 0.5s ≈ 15s, but we'll use actual time
                yield f"data: {json.dumps({'event': 'heartbeat', 'channel': 'sse', 'timestamp': datetime.now(timezone.utc).isoformat(), 'data': {'status': 'alive'}})}\n\n"
                heartbeat_counter = 0
            
            await asyncio.sleep(0.5)  # Short sleep to avoid busy loop
            
    except asyncio.CancelledError:
        yield f"data: {json.dumps({'event': 'disconnected', 'channel': 'sse', 'timestamp': datetime.now(timezone.utc).isoformat(), 'data': {'status': 'disconnected'}})}\n\n"
        logger.info(f"SSE connection closed for user {user_id}")
    finally:
        if pubsub:
            try:
                await pubsub.unsubscribe()
                await pubsub.close()
            except Exception:
                pass


@router.get("/sse/{token}")
async def sse_endpoint(token: str):
    """
    SSE endpoint for real-time updates
    
    Used as fallback when WebSocket is unavailable
    """
    user = await verify_sse_token(token)
    
    if not user:
        return {"error": "Invalid or expired token"}
    
    user_id = user["id"]
    
    # Get user's relevant channels
    user_channels = []
    
    # Get user missions
    try:
        missions = await db.missions.find(
            {"members": user_id, "status": {"$in": ["active", "in_review"]}}
        ).to_list(length=50)
        user_channels.extend([f"mission:{str(m.get('_id') or m.get('id'))}" for m in missions])
    except Exception:
        pass
    
    # Get user hubs
    try:
        hubs = await db.hubs.find(
            {"members": user_id, "status": "active"}
        ).to_list(length=50)
        user_channels.extend([f"hub:{str(h.get('_id') or h.get('id'))}" for h in hubs])
    except Exception:
        pass
    
    logger.info(f"SSE connection for user {user_id}, channels: {len(user_channels)}")
    
    return StreamingResponse(
        sse_generator(user_id, user_channels),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )