"""
GCN Distributed WebSocket Manager
Redis Pub/Sub based WebSocket management for horizontal scaling
"""
import json
import asyncio
import logging
from typing import Dict, Set, Optional, Any
from fastapi import WebSocket
from datetime import datetime, timezone

from core.cache import cache_manager

logger = logging.getLogger(__name__)


class DistributedConnectionManager:
    """
    Distributed WebSocket connection manager using Redis Pub/Sub.
    Enables horizontal scaling across multiple server instances.
    """
    
    # Redis channels for pub/sub
    CHANNEL_BROADCAST = "gcn:ws:broadcast"
    CHANNEL_USER = "gcn:ws:user:{user_id}"
    CHANNEL_ROOM = "gcn:ws:room:{room_id}"
    CHANNEL_VR_ROOM = "gcn:ws:vr:{room_id}"
    
    def __init__(self):
        # Local connections (this instance only)
        self.local_connections: Dict[str, list] = {}  # user_id -> [websockets]
        
        # Subscriptions (this instance)
        self.war_room_subscriptions: Dict[str, Set[str]] = {}  # room_id -> {user_ids}
        self.solution_subscriptions: Dict[str, Set[str]] = {}  # solution_id -> {user_ids}
        self.vr_room_subscriptions: Dict[str, Set[str]] = {}  # vr_room_id -> {user_ids}
        
        # Pub/Sub listener task
        self._listener_task: Optional[asyncio.Task] = None
        self._running = False
    
    async def start(self):
        """Start the distributed connection manager"""
        if self._running:
            return
        
        self._running = True
        
        if cache_manager.is_available:
            # Start listening for distributed messages
            self._listener_task = asyncio.create_task(self._listen_for_messages())
            logger.info("Distributed WebSocket manager started with Redis Pub/Sub")
        else:
            logger.info("Distributed WebSocket manager started in local mode (no Redis)")
    
    async def stop(self):
        """Stop the distributed connection manager"""
        self._running = False
        if self._listener_task:
            self._listener_task.cancel()
            try:
                await self._listener_task
            except asyncio.CancelledError:
                pass
    
    async def _listen_for_messages(self):
        """Listen for messages from other server instances via Redis"""
        try:
            pubsub = await cache_manager.subscribe(self.CHANNEL_BROADCAST)
            if not pubsub:
                return
            
            while self._running:
                try:
                    message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                    if message and message['type'] == 'message':
                        data = json.loads(message['data'])
                        await self._handle_distributed_message(data)
                except asyncio.TimeoutError:
                    continue
                except Exception as e:
                    logger.error(f"Pub/Sub listener error: {e}")
                    await asyncio.sleep(1)
        except Exception as e:
            logger.error(f"Pub/Sub listener fatal error: {e}")
    
    async def _handle_distributed_message(self, data: dict):
        """Handle message received from Redis"""
        msg_type = data.get('type')
        target = data.get('target')
        payload = data.get('payload')
        exclude_user = data.get('exclude_user')
        
        if msg_type == 'user_message':
            user_id = target
            if user_id in self.local_connections:
                await self._send_to_local_user(user_id, payload)
        
        elif msg_type == 'room_broadcast':
            room_id = target
            room_type = data.get('room_type', 'war_room')
            
            if room_type == 'war_room' and room_id in self.war_room_subscriptions:
                for user_id in self.war_room_subscriptions[room_id]:
                    if user_id != exclude_user:
                        await self._send_to_local_user(user_id, payload)
            
            elif room_type == 'vr_room' and room_id in self.vr_room_subscriptions:
                for user_id in self.vr_room_subscriptions[room_id]:
                    if user_id != exclude_user:
                        await self._send_to_local_user(user_id, payload)
    
    async def _send_to_local_user(self, user_id: str, message: dict):
        """Send message to user's local connections"""
        if user_id not in self.local_connections:
            return
        
        disconnected = []
        for websocket in self.local_connections[user_id]:
            try:
                await websocket.send_json(message)
            except Exception:
                disconnected.append(websocket)
        
        for ws in disconnected:
            self.local_connections[user_id].remove(ws)
    
    # ============== CONNECTION MANAGEMENT ==============
    
    async def connect(self, websocket: WebSocket, user_id: str):
        """Register a new WebSocket connection"""
        await websocket.accept()
        
        if user_id not in self.local_connections:
            self.local_connections[user_id] = []
        
        self.local_connections[user_id].append(websocket)
        
        # Track in Redis for distributed awareness
        if cache_manager.is_available:
            key = f"ws_connections:{user_id}"
            await cache_manager.increment(key)
            await cache_manager._client.expire(key, 3600)  # 1 hour expiry
        
        logger.info(f"WebSocket connected for user {user_id}")
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        """Remove a WebSocket connection"""
        if user_id in self.local_connections:
            if websocket in self.local_connections[user_id]:
                self.local_connections[user_id].remove(websocket)
            if not self.local_connections[user_id]:
                del self.local_connections[user_id]
        
        # Remove from all subscriptions
        for room_id, users in list(self.war_room_subscriptions.items()):
            users.discard(user_id)
            if not users:
                del self.war_room_subscriptions[room_id]
        
        for sol_id, users in list(self.solution_subscriptions.items()):
            users.discard(user_id)
            if not users:
                del self.solution_subscriptions[sol_id]
        
        for vr_id, users in list(self.vr_room_subscriptions.items()):
            users.discard(user_id)
            if not users:
                del self.vr_room_subscriptions[vr_id]
        
        logger.info(f"WebSocket disconnected for user {user_id}")
    
    # ============== MESSAGING ==============
    
    async def send_personal(self, user_id: str, message: dict):
        """Send message to a specific user (distributed)"""
        # Send to local connections first
        await self._send_to_local_user(user_id, message)
        
        # Publish to Redis for other instances
        if cache_manager.is_available:
            await cache_manager.publish(self.CHANNEL_BROADCAST, {
                'type': 'user_message',
                'target': user_id,
                'payload': message
            })
    
    async def broadcast_to_war_room(self, war_room_id: str, message: dict, exclude_user: str = None):
        """Broadcast message to war room (distributed)"""
        # Send to local subscribers
        if war_room_id in self.war_room_subscriptions:
            for user_id in self.war_room_subscriptions[war_room_id]:
                if user_id != exclude_user:
                    await self._send_to_local_user(user_id, message)
        
        # Publish to Redis for other instances
        if cache_manager.is_available:
            await cache_manager.publish(self.CHANNEL_BROADCAST, {
                'type': 'room_broadcast',
                'room_type': 'war_room',
                'target': war_room_id,
                'payload': message,
                'exclude_user': exclude_user
            })
    
    async def broadcast_to_vr_room(self, vr_room_id: str, message: dict, exclude_user: str = None):
        """Broadcast message to VR room (distributed)"""
        # Send to local subscribers
        if vr_room_id in self.vr_room_subscriptions:
            for user_id in self.vr_room_subscriptions[vr_room_id]:
                if user_id != exclude_user:
                    await self._send_to_local_user(user_id, message)
        
        # Publish to Redis for other instances
        if cache_manager.is_available:
            await cache_manager.publish(self.CHANNEL_BROADCAST, {
                'type': 'room_broadcast',
                'room_type': 'vr_room',
                'target': vr_room_id,
                'payload': message,
                'exclude_user': exclude_user
            })
    
    async def broadcast_consensus_update(self, solution_id: str, message: dict):
        """Broadcast consensus update (distributed)"""
        if solution_id in self.solution_subscriptions:
            for user_id in self.solution_subscriptions[solution_id]:
                await self._send_to_local_user(user_id, message)
        
        # Publish to Redis
        if cache_manager.is_available:
            await cache_manager.publish(self.CHANNEL_BROADCAST, {
                'type': 'room_broadcast',
                'room_type': 'solution',
                'target': solution_id,
                'payload': message
            })
    
    # ============== SUBSCRIPTIONS ==============
    
    def subscribe_war_room(self, user_id: str, war_room_id: str):
        """Subscribe user to war room updates"""
        if war_room_id not in self.war_room_subscriptions:
            self.war_room_subscriptions[war_room_id] = set()
        self.war_room_subscriptions[war_room_id].add(user_id)
    
    def unsubscribe_war_room(self, user_id: str, war_room_id: str):
        """Unsubscribe user from war room"""
        if war_room_id in self.war_room_subscriptions:
            self.war_room_subscriptions[war_room_id].discard(user_id)
    
    def subscribe_solution(self, user_id: str, solution_id: str):
        """Subscribe user to solution updates"""
        if solution_id not in self.solution_subscriptions:
            self.solution_subscriptions[solution_id] = set()
        self.solution_subscriptions[solution_id].add(user_id)
    
    def unsubscribe_solution(self, user_id: str, solution_id: str):
        """Unsubscribe user from solution"""
        if solution_id in self.solution_subscriptions:
            self.solution_subscriptions[solution_id].discard(user_id)
    
    def subscribe_vr_room(self, user_id: str, vr_room_id: str):
        """Subscribe user to VR room updates"""
        if vr_room_id not in self.vr_room_subscriptions:
            self.vr_room_subscriptions[vr_room_id] = set()
        self.vr_room_subscriptions[vr_room_id].add(user_id)
    
    def unsubscribe_vr_room(self, user_id: str, vr_room_id: str):
        """Unsubscribe user from VR room"""
        if vr_room_id in self.vr_room_subscriptions:
            self.vr_room_subscriptions[vr_room_id].discard(user_id)
    
    # ============== STATS ==============
    
    def get_stats(self) -> dict:
        """Get connection statistics"""
        total_connections = sum(len(conns) for conns in self.local_connections.values())
        return {
            "total_users": len(self.local_connections),
            "total_connections": total_connections,
            "war_room_subscriptions": len(self.war_room_subscriptions),
            "solution_subscriptions": len(self.solution_subscriptions),
            "vr_room_subscriptions": len(self.vr_room_subscriptions),
            "distributed_mode": cache_manager.is_available
        }


# Global distributed connection manager
distributed_ws_manager = DistributedConnectionManager()
