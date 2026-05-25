"""
GCN WebSocket Routes
WebSocket endpoint integration with existing FastAPI server

Provides:
- Real-time WebSocket endpoint with JWT authentication (token in URL)
- Real-time WebSocket endpoint with cookie authentication (CSRF-compatible)
- Channel subscription management
- Message handling
- Admin status endpoint

Author: GCN Development Team
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
import jwt

from core.database import db
from core.realtime_manager import realtime_manager
from core.config import settings
JWT_SECRET = settings.JWT_SECRET
JWT_ALGORITHM = settings.JWT_ALGORITHM

logger = logging.getLogger(__name__)

# JWT Configuration (imported from server)
# JWT_SECRET and JWT_ALGORITHM are imported from core.config

# Router
router = APIRouter()


# ============== AUTHENTICATION ==============

async def verify_ws_token(token: str) -> Optional[dict]:
    """
    Verify JWT token for WebSocket connection
    
    Args:
        token: JWT token from WebSocket connection URL or cookie
        
    Returns:
        User document if valid, None otherwise
    """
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
        logger.warning("WebSocket token expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"WebSocket token invalid: {e}")
        return None
    except Exception as e:
        logger.error(f"WebSocket token verification error: {e}")
        return None


async def get_current_user_from_token(websocket: WebSocket, token: str) -> dict:
    """
    Get current user from WebSocket connection token
    
    Raises:
        WebSocketClose: If token is invalid or expired
    """
    user = await verify_ws_token(token)
    
    if not user:
        await websocket.close(code=4001, reason="Invalid or expired token")
        raise ValueError("Invalid token")
    
    return user


# ============== WEBSOCKET CONNECTION HANDLER ==============

async def _handle_websocket_connection(websocket: WebSocket, user_id: str):
    """
    Shared WebSocket connection handler for both token and cookie auth
    
    Args:
        websocket: WebSocket connection
        user_id: Authenticated user ID
    """
    try:
        logger.info(f"WebSocket connection accepted for user {user_id}")
        
        # Connect to realtime manager
        await realtime_manager.connect(websocket, user_id)
        
        # Auto-subscribe user to their personal channel
        await realtime_manager.subscribe(websocket, user_id, f"user:{user_id}")
        
        # Auto-subscribe to user's missions, hubs based on database
        await _auto_subscribe_user_channels(user_id, websocket)
        
        # Message loop
        while True:
            try:
                # Set timeout for receiving messages
                data = await asyncio.wait_for(
                    websocket.receive_json(),
                    timeout=60.0  # 60 second timeout
                )
                
                await realtime_manager.handle_message(websocket, user_id, data)
                
            except asyncio.TimeoutError:
                # Send heartbeat probe
                await websocket.send_json({
                    "type": "ping",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"Error processing message from {user_id}: {e}")
                # Don't close on parse errors, just log and continue
                continue
                
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user {user_id}")
    except ValueError:
        # Token verification failed - already closed
        pass
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
    finally:
        if user_id:
            realtime_manager.disconnect(websocket, user_id)


# ============== WEBSOCKET ENDPOINTS ==============

@router.websocket("/ws/{token}")
async def websocket_endpoint_token(websocket: WebSocket, token: str):
    """
    Main WebSocket endpoint for real-time communication (token in URL)
    
    URL format: /api/ws/{jwt_token}
    
    Features:
    - JWT authentication via URL token
    - Channel subscriptions (user, mission, hub, council, feed)
    - Heartbeat/ping-pong
    - Rate limiting
    - Message sanitization
    
    Message format:
    {
        "action": "subscribe|unsubscribe|ping|heartbeat|get_channels",
        "channel": "channel_name" (for subscribe/unsubscribe)
    }
    
    Response format:
    {
        "event": "event_name",
        "channel": "channel_name",
        "timestamp": "ISO-8601 timestamp",
        "data": { ... }
    }
    
    Note: This endpoint is maintained for backward compatibility.
    New frontend should use /api/ws (cookie-based auth).
    """
    user = None
    user_id = None
    
    try:
        # Authenticate
        user = await verify_ws_token(token)
        
        if not user:
            await websocket.close(code=4001, reason="Invalid or expired token")
            return
        
        user_id = user["id"]
        
        # Handle connection using shared logic
        await _handle_websocket_connection(websocket, user_id)
        
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user {user_id}")
    except ValueError:
        # Token verification failed - already closed
        pass
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
    finally:
        if user_id:
            realtime_manager.disconnect(websocket, user_id)


@router.websocket("/ws")
async def websocket_endpoint_cookie(websocket: WebSocket):
    """
    WebSocket endpoint using httpOnly cookie authentication (CSRF-compatible)
    
    URL: /api/ws (no token in URL)
    
    Authentication:
        - Reads JWT from 'gcn_token' httpOnly cookie
        - Token must be valid and not expired
    
    This endpoint is used by frontend after CSRF migration.
    Cookie-based auth prevents XSS token theft.
    """
    user = None
    user_id = None
    
    try:
        # Get token from cookie
        token = None
        cookies = websocket.headers.get('cookie', '')
        for cookie in cookies.split(';'):
            cookie = cookie.strip()
            if cookie.startswith('gcn_token='):
                token = cookie.split('=', 1)[1]
                break
        
        if not token:
            await websocket.close(code=4001, reason="No authentication token")
            return
        
        # Authenticate
        user = await verify_ws_token(token)
        
        if not user:
            await websocket.close(code=4001, reason="Invalid or expired token")
            return
        
        user_id = user["id"]
        
        # Handle connection using shared logic
        await _handle_websocket_connection(websocket, user_id)
        
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        if user_id:
            realtime_manager.disconnect(websocket, user_id)


# ============== AUTO-SUBSCRIBE ==============

async def _auto_subscribe_user_channels(user_id: str, websocket: WebSocket):
    """
    Automatically subscribe user to relevant channels based on their memberships
    
    Subscribes to:
    - User's missions
    - User's hubs
    - User's council rooms
    """
    try:
        # Get user's missions
        missions = await db.missions.find(
            {"members": user_id, "status": {"$in": ["active", "in_review"]}}
        ).to_list(length=100)
        
        for mission in missions:
            mission_id = str(mission.get("_id") or mission.get("id"))
            if mission_id:
                await realtime_manager.subscribe(
                    websocket, user_id, f"mission:{mission_id}"
                )
        
        # Get user's hubs
        hubs = await db.hubs.find(
            {"members": user_id, "status": "active"}
        ).to_list(length=50)
        
        for hub in hubs:
            hub_id = str(hub.get("_id") or hub.get("id"))
            if hub_id:
                await realtime_manager.subscribe(
                    websocket, user_id, f"hub:{hub_id}"
                )
        
        # Get user's active council rooms
        council_rooms = await db.council_rooms.find(
            {"participants": user_id, "status": "active"}
        ).to_list(length=50)
        
        for room in council_rooms:
            room_id = str(room.get("_id") or room.get("id"))
            if room_id:
                await realtime_manager.subscribe(
                    websocket, user_id, f"council:{room_id}"
                )
        
        logger.info(f"Auto-subscribed user {user_id} to their channels")
        
    except Exception as e:
        logger.error(f"Error auto-subscribing user {user_id} to channels: {e}")


# ============== ADMIN ENDPOINTS ==============

@router.get("/ws/status")
async def get_websocket_status():
    """
    Admin endpoint for WebSocket server status
    
    Returns:
    - Connection stats
    - Active channels
    - Message throughput
    - Rate limiter status
    """
    stats = realtime_manager.get_stats()
    
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "websocket": stats
    }
