"""
WebSocket connection manager for real-time features
"""
from fastapi import WebSocket
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for real-time features"""
    
    def __init__(self):
        # Map of user_id -> list of active WebSocket connections
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # Map of war_room_id -> set of user_ids subscribed
        self.war_room_subscriptions: Dict[str, set] = {}
        # Map of solution_id -> set of user_ids watching consensus
        self.solution_subscriptions: Dict[str, set] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        logger.info(f"WebSocket connected for user {user_id}")
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        # Clean up subscriptions
        for room_id, users in self.war_room_subscriptions.items():
            users.discard(user_id)
        for sol_id, users in self.solution_subscriptions.items():
            users.discard(user_id)
        logger.info(f"WebSocket disconnected for user {user_id}")
    
    async def send_personal(self, user_id: str, message: dict):
        """Send message to a specific user's all connected devices"""
        if user_id in self.active_connections:
            disconnected = []
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Failed to send to {user_id}: {e}")
                    disconnected.append(connection)
            # Clean up dead connections
            for conn in disconnected:
                self.active_connections[user_id].remove(conn)
    
    async def broadcast_to_war_room(self, war_room_id: str, message: dict, exclude_user: str = None):
        """Broadcast message to all users subscribed to a war room"""
        if war_room_id in self.war_room_subscriptions:
            for user_id in self.war_room_subscriptions[war_room_id]:
                if user_id != exclude_user:
                    await self.send_personal(user_id, message)
    
    async def broadcast_consensus_update(self, solution_id: str, message: dict):
        """Broadcast consensus update to users watching a solution"""
        if solution_id in self.solution_subscriptions:
            for user_id in self.solution_subscriptions[solution_id]:
                await self.send_personal(user_id, message)
    
    def subscribe_war_room(self, user_id: str, war_room_id: str):
        if war_room_id not in self.war_room_subscriptions:
            self.war_room_subscriptions[war_room_id] = set()
        self.war_room_subscriptions[war_room_id].add(user_id)
    
    def subscribe_solution(self, user_id: str, solution_id: str):
        if solution_id not in self.solution_subscriptions:
            self.solution_subscriptions[solution_id] = set()
        self.solution_subscriptions[solution_id].add(user_id)
    
    def unsubscribe_war_room(self, user_id: str, war_room_id: str):
        if war_room_id in self.war_room_subscriptions:
            self.war_room_subscriptions[war_room_id].discard(user_id)
    
    def unsubscribe_solution(self, user_id: str, solution_id: str):
        if solution_id in self.solution_subscriptions:
            self.solution_subscriptions[solution_id].discard(user_id)


# Global connection manager instance
ws_manager = ConnectionManager()
