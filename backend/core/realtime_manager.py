"""
GCN Real-Time WebSocket Manager
Comprehensive real-time communication system with Socket.IO support
For Global Council Network platform

Features:
- Live Feed Updates
- Notification Bell
- Mission Updates
- Event & Meeting Reminders
- Council Room Live Presence
- Connection & Skill-Match Suggestions
- Trust Score & Points

Author: GCN Development Team
"""

import asyncio
import json
import logging
import re
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set

from fastapi import WebSocket
import jwt

logger = logging.getLogger(__name__)


class EventType(str, Enum):
    """Event types for real-time updates"""
    # Feed Events
    FEED_NEW_POST = "feed:new_post"
    FEED_POST_LIKED = "feed:post_liked"
    FEED_POST_COMMENTED = "feed:post_commented"
    FEED_POST_COMMENT_UPDATED = "feed:post_comment_updated"
    FEED_POST_COMMENT_DELETED = "feed:post_comment_deleted"
    
    # Solution Events
    SOLUTION_VOTE_RECEIVED = "solution:vote_received"
    
    # Notification Events
    NOTIFICATION_NEW = "notification:new"
    NOTIFICATION_READ = "notification:read"
    
    # Mission Events
    MISSION_PROGRESS_UPDATED = "mission:progress_updated"
    MISSION_MEMBER_JOINED = "mission:member_joined"
    MISSION_STATUS_CHANGED = "mission:status_changed"
    
    # Reminder Events
    REMINDER_STATUS_CHANGED = "reminder:status_changed"
    REMINDER_EVENT_STARTING = "reminder:event_starting"
    
    # Council Room Events
    COUNCIL_USER_JOINED = "council:user_joined"
    COUNCIL_USER_LEFT = "council:user_left"
    COUNCIL_SPEAKING = "council:speaking"
    
    # Peer Match Events
    PEERS_NEW_MATCH = "peers:new_match"
    
    # Profile Events
    PROFILE_POINTS_UPDATED = "profile:points_updated"
    PROFILE_BADGE_UPGRADED = "profile:badge_upgraded"
    
    # Hub Events
    HUB_NEW_MEMBER = "hub:new_member"
    HUB_POST_CREATED = "hub:post_created"
    
    # Connection Events
    CONNECTION_REQUEST_RECEIVED = "connection:request_received"
    CONNECTION_ACCEPTED = "connection:accepted"
    
    # Message Events
    MESSAGE_RECEIVED = "message:received"
    
    # Event-specific Events (for event registration, updates, live features)
    EVENT_REGISTRATION_OPEN = "event:registration_open"
    EVENT_ATTENDEE_JOINED = "event:attendee_joined"
    EVENT_ATTENDEE_LEFT = "event:attendee_left"
    EVENT_LIVE_STARTING = "event:live_starting"
    EVENT_CHECK_IN = "event:check_in"
    EVENT_UPDATE = "event:update"
    EVENT_RSVP_CONFIRMED = "event:rsvp_confirmed"
    EVENT_SCHEDULE_UPDATED = "event:schedule_updated"
    EVENT_SESSION_ADDED = "event:session_added"
    EVENT_SESSION_UPDATED = "event:session_updated"
    EVENT_SESSION_DELETED = "event:session_deleted"
    EVENT_ACTIVITY_ADDED = "event:activity_added"
    EVENT_ACTIVITY_UPDATED = "event:activity_updated"
    EVENT_ACTIVITY_DELETED = "event:activity_deleted"
    EVENT_TIMING_ADDED = "event:timing_added"
    EVENT_TIMING_UPDATED = "event:timing_updated"
    EVENT_TIMING_DELETED = "event:timing_deleted"
    EVENT_SCHEDULE_PUBLISHED = "event:schedule_published"
    
    # Council Room Events (extended)
    COUNCIL_MENTION = "council:mention"
    COUNCIL_NEW_MESSAGE = "council:new_message"
    
    # System Events
    HEARTBEAT = "system:heartbeat"
    CONNECTION_STATUS = "system:connection_status"


class ChannelType(str, Enum):
    """Channel types for real-time communication"""
    USER = "user"
    MISSION = "mission"
    HUB = "hub"
    COUNCIL = "council"
    FEED = "feed"
    EVENT = "event"


@dataclass
class EventPayload:
    """Standard event payload structure"""
    event: str
    channel: str
    timestamp: str
    data: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "event": self.event,
            "channel": self.channel,
            "timestamp": self.timestamp,
            "data": self.data
        }


@dataclass
class UserSession:
    """User WebSocket session data"""
    user_id: str
    websocket: WebSocket
    subscribed_channels: Set[str] = field(default_factory=set)
    last_heartbeat: float = field(default_factory=time.time)
    messages_count: int = 0
    connected_at: float = field(default_factory=time.time)


class RateLimiter:
    """Rate limiter for WebSocket messages"""
    
    def __init__(self, max_messages: int = 10, window_seconds: float = 1.0):
        self.max_messages = max_messages
        self.window_seconds = window_seconds
        self.user_messages: Dict[str, List[float]] = defaultdict(list)
    
    def is_allowed(self, user_id: str) -> bool:
        """Check if user is within rate limit"""
        now = time.time()
        # Remove old messages outside the window
        self.user_messages[user_id] = [
            t for t in self.user_messages[user_id]
            if now - t < self.window_seconds
        ]
        
        if len(self.user_messages[user_id]) >= self.max_messages:
            return False
        
        self.user_messages[user_id].append(now)
        return True
    
    def get_remaining(self, user_id: str) -> int:
        """Get remaining message quota for user"""
        now = time.time()
        self.user_messages[user_id] = [
            t for t in self.user_messages[user_id]
            if now - t < self.window_seconds
        ]
        return max(0, self.max_messages - len(self.user_messages[user_id]))


class RealtimeManager:
    """
    GCN Real-Time Communication Manager
    
    Manages WebSocket connections, channel subscriptions, and event broadcasting
    for the Global Council Network platform.
    
    Features:
    - Multiple channel types (user, mission, hub, council, feed)
    - Redis Pub/Sub integration for distributed deployment
    - Rate limiting per user
    - Heartbeat/ping-pong for connection health
    - Event sanitization and validation
    """
    
    # Channel name patterns
    CHANNEL_PATTERNS = {
        ChannelType.USER: r"^user:[a-zA-Z0-9_-]+$",
        ChannelType.MISSION: r"^mission:[a-zA-Z0-9_-]+$",
        ChannelType.HUB: r"^hub:[a-zA-Z0-9_-]+$",
        ChannelType.COUNCIL: r"^council:[a-zA-Z0-9_-]+$",
        ChannelType.FEED: r"^feed:global$",
    }
    
    def __init__(self):
        # Active sessions by user_id
        self.sessions: Dict[str, List[UserSession]] = defaultdict(list)
        
        # Channel subscriptions: channel_name -> set of user_ids
        self.channel_subscriptions: Dict[str, Set[str]] = defaultdict(set)
        
        # Redis Pub/Sub channels
        self.redis_channel = "gcn:realtime:broadcast"
        
        # Rate limiter
        self.rate_limiter = RateLimiter(max_messages=10, window_seconds=1.0)
        
        # Event handlers registry
        self.event_handlers: Dict[str, List[Callable]] = defaultdict(list)
        
        # Statistics
        self.stats = {
            "total_connections": 0,
            "total_disconnections": 0,
            "total_messages_sent": 0,
            "messages_by_event": defaultdict(int),
            "channels_active": set()
        }
        
        # Heartbeat configuration
        self.heartbeat_interval = 30  # seconds
        self.heartbeat_task: Optional[asyncio.Task] = None
        
        # Running state
        self._running = False
        
        # Redis connection for pub/sub
        self._redis_client = None
        self._pubsub = None
        
        logger.info("RealtimeManager initialized")
    
    async def start(self):
        """Start the realtime manager"""
        if self._running:
            return
        
        self._running = True
        logger.info("RealtimeManager started")
    
    async def stop(self):
        """Stop the realtime manager"""
        self._running = False
        if self.heartbeat_task:
            self.heartbeat_task.cancel()
            try:
                await self.heartbeat_task
            except asyncio.CancelledError:
                pass
        logger.info("RealtimeManager stopped")
    
    # ============== CONNECTION MANAGEMENT ==============
    
    async def connect(self, websocket: WebSocket, user_id: str) -> bool:
        """
        Accept and register a new WebSocket connection
        
        Args:
            websocket: The WebSocket connection
            user_id: The authenticated user's ID
            
        Returns:
            True if connection successful, False otherwise
        """
        try:
            await websocket.accept()
            
            session = UserSession(user_id=user_id, websocket=websocket)
            self.sessions[user_id].append(session)
            self.stats["total_connections"] += 1
            
            # Auto-subscribe to user channel
            user_channel = f"user:{user_id}"
            self._subscribe_to_channel(user_id, user_channel, websocket)
            
            logger.info(f"WebSocket connected for user {user_id}")
            
            # Send connection confirmation
            await self._send_to_websocket(websocket, EventPayload(
                event=EventType.CONNECTION_STATUS,
                channel=user_channel,
                timestamp=datetime.now(timezone.utc).isoformat(),
                data={"status": "connected", "user_id": user_id}
            ).to_dict())
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect WebSocket for user {user_id}: {e}")
            return False
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        """
        Remove a WebSocket connection and clean up subscriptions
        """
        # Remove session
        if user_id in self.sessions:
            self.sessions[user_id] = [
                s for s in self.sessions[user_id] if s.websocket != websocket
            ]
            if not self.sessions[user_id]:
                del self.sessions[user_id]
        
        # Remove from all channel subscriptions
        for channel, users in list(self.channel_subscriptions.items()):
            if user_id in users:
                users.discard(user_id)
                if not users:
                    del self.channel_subscriptions[channel]
        
        self.stats["total_disconnections"] += 1
        logger.info(f"WebSocket disconnected for user {user_id}")
    
    # ============== CHANNEL MANAGEMENT ==============
    
    def _validate_channel_name(self, channel: str) -> bool:
        """Validate channel name format"""
        for pattern in self.CHANNEL_PATTERNS.values():
            if re.match(pattern, channel):
                return True
        return False
    
    def _subscribe_to_channel(self, user_id: str, channel: str, websocket: WebSocket):
        """Subscribe user to a channel"""
        if not self._validate_channel_name(channel):
            logger.warning(f"Invalid channel name: {channel}")
            return False
        
        self.channel_subscriptions[channel].add(user_id)
        
        # Track in user session
        for session in self.sessions.get(user_id, []):
            if session.websocket == websocket:
                session.subscribed_channels.add(channel)
        
        self.stats["channels_active"].add(channel)
        logger.debug(f"User {user_id} subscribed to {channel}")
        return True
    
    def _unsubscribe_from_channel(self, user_id: str, channel: str):
        """Unsubscribe user from a channel"""
        if channel in self.channel_subscriptions:
            self.channel_subscriptions[channel].discard(user_id)
            if not self.channel_subscriptions[channel]:
                del self.channel_subscriptions[channel]
                self.stats["channels_active"].discard(channel)
        
        # Remove from user session
        for session in self.sessions.get(user_id, []):
            session.subscribed_channels.discard(channel)
        
        logger.debug(f"User {user_id} unsubscribed from {channel}")
    
    async def subscribe(self, websocket: WebSocket, user_id: str, channel: str) -> bool:
        """
        Subscribe user to a channel
        
        Args:
            websocket: The WebSocket connection
            user_id: The user's ID
            channel: The channel to subscribe to
            
        Returns:
            True if subscription successful
        """
        # Authorization check - user can only subscribe to:
        # - their own user channel
        # - channels they have access to (verified separately)
        
        if channel.startswith("user:") and channel != f"user:{user_id}":
            logger.warning(f"User {user_id} attempted unauthorized subscription to {channel}")
            return False
        
        success = self._subscribe_to_channel(user_id, channel, websocket)
        
        if success:
            await self._send_to_websocket(websocket, {
                "type": "subscribed",
                "channel": channel,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        
        return success
    
    async def unsubscribe(self, user_id: str, channel: str):
        """Unsubscribe user from a channel"""
        self._unsubscribe_from_channel(user_id, channel)
    
    # ============== MESSAGE SENDING ==============
    
    async def _send_to_websocket(self, websocket: WebSocket, message: Dict):
        """Send message to a specific WebSocket"""
        try:
            await websocket.send_json(message)
            return True
        except Exception as e:
            logger.error(f"Failed to send to WebSocket: {e}")
            return False
    
    async def _send_to_user(self, user_id: str, message: Dict) -> int:
        """
        Send message to all user's WebSocket connections
        
        Returns:
            Number of connections message was sent to
        """
        sent_count = 0
        sessions = self.sessions.get(user_id, [])
        disconnected = []
        
        for session in sessions:
            if await self._send_to_websocket(session.websocket, message):
                sent_count += 1
            else:
                disconnected.append(session)
        
        # Clean up dead connections
        for session in disconnected:
            self.disconnect(session.websocket, user_id)
        
        return sent_count
    
    async def send_to_user(self, user_id: str, event: str, channel: str, data: Dict):
        """
        Send event to a specific user
        
        Args:
            user_id: Target user's ID
            event: Event type
            channel: Channel name
            data: Event data
        """
        payload = EventPayload(
            event=event,
            channel=channel,
            timestamp=datetime.now(timezone.utc).isoformat(),
            data=data
        ).to_dict()
        
        await self._send_to_user(user_id, payload)
        self.stats["total_messages_sent"] += 1
        self.stats["messages_by_event"][event] += 1
    
    async def broadcast_to_channel(self, channel: str, event: str, data: Dict, exclude_user: str = None):
        """
        Broadcast event to all users subscribed to a channel
        
        Args:
            channel: Channel name
            event: Event type
            data: Event data
            exclude_user: Optional user ID to exclude from broadcast
        """
        if channel not in self.channel_subscriptions:
            return
        
        payload = EventPayload(
            event=event,
            channel=channel,
            timestamp=datetime.now(timezone.utc).isoformat(),
            data=data
        ).to_dict()
        
        user_ids = list(self.channel_subscriptions[channel])
        for user_id in user_ids:
            if user_id != exclude_user:
                await self._send_to_user(user_id, payload)
        
        self.stats["total_messages_sent"] += len(user_ids)
        self.stats["messages_by_event"][event] += len(user_ids)
    
    async def broadcast_to_event(self, event_id: str, event: str, data: Dict, exclude_user: str = None):
        """Broadcast to event-specific channel"""
        channel = f"event:{event_id}"
        await self.broadcast_to_channel(channel, event, data, exclude_user)

    async def broadcast_to_feed(self, event: str, data: Dict):
        """Broadcast to global feed channel"""
        await self.broadcast_to_channel("feed:global", event, data)
    
    async def broadcast_to_mission(self, mission_id: str, event: str, data: Dict, exclude_user: str = None):
        """Broadcast to mission channel"""
        channel = f"mission:{mission_id}"
        await self.broadcast_to_channel(channel, event, data, exclude_user)
    
    async def broadcast_to_hub(self, hub_id: str, event: str, data: Dict, exclude_user: str = None):
        """Broadcast to hub channel"""
        channel = f"hub:{hub_id}"
        await self.broadcast_to_channel(channel, event, data, exclude_user)
    
    async def broadcast_to_council(self, room_id: str, event: str, data: Dict, exclude_user: str = None):
        """Broadcast to council room channel"""
        channel = f"council:{room_id}"
        await self.broadcast_to_channel(channel, event, data, exclude_user)
    
    # ============== MESSAGE HANDLING ==============
    
    async def handle_message(self, websocket: WebSocket, user_id: str, message: Dict):
        """
        Handle incoming WebSocket message
        
        Args:
            websocket: The WebSocket connection
            user_id: The user's ID
            message: The parsed message
        """
        # Rate limiting
        if not self.rate_limiter.is_allowed(user_id):
            await self._send_to_websocket(websocket, {
                "type": "error",
                "message": "Rate limit exceeded",
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            return
        
        # Sanitize message
        action = self._sanitize_action(message.get("action", ""))
        
        if action == "subscribe":
            channel = self._sanitize_channel(message.get("channel", ""))
            if channel:
                await self.subscribe(websocket, user_id, channel)
        
        elif action == "unsubscribe":
            channel = self._sanitize_channel(message.get("channel", ""))
            if channel:
                await self.unsubscribe(user_id, channel)
        
        elif action == "ping":
            await self._send_to_websocket(websocket, {
                "type": "pong",
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            # Update heartbeat
            for session in self.sessions.get(user_id, []):
                if session.websocket == websocket:
                    session.last_heartbeat = time.time()
        
        elif action == "heartbeat":
            for session in self.sessions.get(user_id, []):
                if session.websocket == websocket:
                    session.last_heartbeat = time.time()
            await self._send_to_websocket(websocket, {
                "type": "heartbeat_ack",
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        
        elif action == "get_channels":
            await self._send_to_websocket(websocket, {
                "type": "channels_list",
                "channels": list(self.sessions.get(user_id, [UserSession(user_id="", websocket=websocket())]))[0].subscribed_channels if self.sessions.get(user_id) else [],
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        
        else:
            await self._send_to_websocket(websocket, {
                "type": "error",
                "message": f"Unknown action: {action}",
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
    
    def _sanitize_action(self, action: str) -> str:
        """Sanitize action string"""
        if not isinstance(action, str):
            return ""
        # Only allow alphanumeric and underscores
        return re.sub(r"[^a-zA-Z0-9_]", "", action)[:50]
    
    def _sanitize_channel(self, channel: str) -> str:
        """Sanitize channel name"""
        if not isinstance(channel, str):
            return ""
        # Remove any potentially harmful characters
        sanitized = re.sub(r"[^a-zA-Z0-9_:-]", "", channel)
        if self._validate_channel_name(sanitized):
            return sanitized
        return ""
    
    # ============== STATISTICS ==============
    
    def get_stats(self) -> Dict:
        """Get WebSocket server statistics"""
        total_connections = sum(len(sessions) for sessions in self.sessions.values())
        return {
            "status": "healthy" if self._running else "stopped",
            "connections": {
                "total_connections": total_connections,
                "unique_users": len(self.sessions),
                "total_ever_connected": self.stats["total_connections"],
                "total_ever_disconnected": self.stats["total_disconnections"]
            },
            "channels": {
                "active_channels": len(self.channel_subscriptions),
                "total_subscriptions": sum(len(users) for users in self.channel_subscriptions.values()),
                "channels": {
                    channel: len(users) 
                    for channel, users in self.channel_subscriptions.items()
                }
            },
            "messages": {
                "total_sent": self.stats["total_messages_sent"],
                "by_event": dict(self.stats["messages_by_event"])
            },
            "rate_limiter": {
                "max_per_second": self.rate_limiter.max_messages
            }
        }
    
    # ============== HEALTH CHECK ==============
    
    def get_active_channels(self) -> List[str]:
        """Get list of active channels"""
        return list(self.channel_subscriptions.keys())
    
    def get_user_channels(self, user_id: str) -> List[str]:
        """Get channels a user is subscribed to"""
        if user_id not in self.sessions:
            return []
        sessions = self.sessions[user_id]
        if sessions:
            return list(sessions[0].subscribed_channels)
        return []
    
    def is_user_online(self, user_id: str) -> bool:
        """Check if user has active connections"""
        return user_id in self.sessions and len(self.sessions[user_id]) > 0
    
    def get_online_users_count(self) -> int:
        """Get count of unique online users"""
        return len(self.sessions)


# Global singleton instance
realtime_manager = RealtimeManager()
