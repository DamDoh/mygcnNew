"""
GCN Real-Time WebSocket Tests
Unit tests for event emission and reception

Author: GCN Development Team
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone


# ============== TEST REALTIME MANAGER ==============

class TestRealtimeManager:
    """Tests for RealtimeManager"""
    
    @pytest.fixture
    def manager(self):
        """Create a RealtimeManager instance"""
        from core.realtime_manager import RealtimeManager
        return RealtimeManager()
    
    @pytest.mark.asyncio
    async def test_manager_init(self, manager):
        """Test manager initialization"""
        assert manager is not None
        assert manager._running is False
    
    @pytest.mark.asyncio
    async def test_manager_start_stop(self, manager):
        """Test manager start and stop"""
        await manager.start()
        assert manager._running is True
        
        await manager.stop()
        assert manager._running is False
    
    @pytest.mark.asyncio
    async def test_validate_channel_name(self, manager):
        """Test channel name validation"""
        # Valid channels
        assert manager._validate_channel_name("user:123") is True
        assert manager._validate_channel_name("mission:abc123") is True
        assert manager._validate_channel_name("hub:xyz") is True
        assert manager._validate_channel_name("council:room1") is True
        assert manager._validate_channel_name("feed:global") is True
        
        # Invalid channels
        assert manager._validate_channel_name("invalid") is False
        assert manager._validate_channel_name("user:") is False
    
    def test_rate_limiter(self, manager):
        """Test rate limiting"""
        # First 10 messages should be allowed
        for i in range(10):
            assert manager.rate_limiter.is_allowed("user1") is True
        
        # 11th message should be denied
        assert manager.rate_limiter.is_allowed("user1") is False
    
    def test_sanitization(self, manager):
        """Test message sanitization"""
        # Sanitize action
        assert manager._sanitize_action("subscribe") == "subscribe"
        assert manager._sanitize_action("subscribe_") == "subscribe_"
        assert manager._sanitize_action("subscribe123") == "subscribe123"
        
        # Sanitize channel
        assert manager._sanitize_channel("user:123") == "user:123"
        assert manager._sanitize_channel("user:abc-123") == "user:abc-123"
        assert manager._sanitize_channel("user:test") == "user:test"


# ============== TEST EVENT HANDLERS ==============

class TestEventHandlers:
    """Tests for event handlers"""
    
    @pytest.mark.asyncio
    @patch('core.realtime_events.realtime_manager')
    async def test_new_feed_post(self, mock_manager):
        """Test new feed post event"""
        from core.realtime_events import handle_new_feed_post
        
        post_data = {
            "post_id": "post_123",
            "author": {"id": "user_1", "name": "Test User"},
            "content_preview": "Test content",
            "media_urls": [],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await handle_new_feed_post(post_data)
        
        # Verify broadcast was called
        mock_manager.broadcast_to_feed.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('core.realtime_events.realtime_manager')
    async def test_new_notification(self, mock_manager):
        """Test new notification event"""
        from core.realtime_events import handle_new_notification
        
        await handle_new_notification(
            user_id="user_123",
            notification_type="connection_request",
            title="New Connection",
            message="User wants to connect",
            link="/connections"
        )
        
        # Verify send_to_user was called
        mock_manager.send_to_user.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('core.realtime_events.realtime_manager')
    async def test_mission_progress(self, mock_manager):
        """Test mission progress event"""
        from core.realtime_events import handle_mission_progress_updated
        
        await handle_mission_progress_updated(
            mission_id="mission_123",
            progress_percent=50,
            updated_by="user_1",
            updated_by_name="Test User"
        )
        
        # Verify broadcast to mission channel
        mock_manager.broadcast_to_mission.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('core.realtime_events.realtime_manager')
    async def test_council_user_joined(self, mock_manager):
        """Test council user joined event"""
        from core.realtime_events import handle_council_user_joined
        
        await handle_council_user_joined(
            room_id="room_123",
            user_id="user_1",
            user_name="Test User",
            avatar_initials="TU"
        )
        
        # Verify broadcast to council room
        mock_manager.broadcast_to_council.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('core.realtime_events.realtime_manager')
    async def test_profile_points(self, mock_manager):
        """Test profile points update event"""
        from core.realtime_events import handle_profile_points_updated
        
        await handle_profile_points_updated(
            user_id="user_123",
            points_earned=10,
            total_points=100,
            reason="Endorsement received"
        )
        
        # Verify send_to_user was called
        mock_manager.send_to_user.assert_called_once()


# ============== TEST RATE LIMITER ==============

class TestRateLimiter:
    """Tests for RateLimiter"""
    
    def test_rate_limiter_allows_within_limit(self):
        """Test rate limiter allows messages within limit"""
        from core.realtime_manager import RateLimiter
        
        limiter = RateLimiter(max_messages=5, window_seconds=1.0)
        
        # Should allow 5 messages
        for _ in range(5):
            assert limiter.is_allowed("user1") is True
    
    def test_rate_limiter_blocks_over_limit(self):
        """Test rate limiter blocks messages over limit"""
        from core.realtime_manager import RateLimiter
        
        limiter = RateLimiter(max_messages=5, window_seconds=1.0)
        
        # Fill up the quota
        for _ in range(5):
            limiter.is_allowed("user1")
        
        # Next message should be blocked
        assert limiter.is_allowed("user1") is False
    
    def test_rate_limiter_different_users(self):
        """Test rate limiter allows different users independently"""
        from core.realtime_manager import RateLimiter
        
        limiter = RateLimiter(max_messages=5, window_seconds=1.0)
        
        # User 1 fills quota
        for _ in range(5):
            limiter.is_allowed("user1")
        
        # User 2 should still be allowed
        assert limiter.is_allowed("user2") is True
    
    def test_rate_limiter_get_remaining(self):
        """Test getting remaining quota"""
        from core.realtime_manager import RateLimiter
        
        limiter = RateLimiter(max_messages=5, window_seconds=1.0)
        
        # Initially, 5 remaining
        assert limiter.get_remaining("user1") == 5
        
        # After 2 messages, 3 remaining
        limiter.is_allowed("user1")
        limiter.is_allowed("user1")
        assert limiter.get_remaining("user1") == 3


# ============== TEST EVENT FORMAT ==============

class TestEventFormat:
    """Tests for event payload format"""
    
    def test_event_payload_format(self):
        """Test event payload follows required format"""
        from core.realtime_manager import EventPayload
        
        payload = EventPayload(
            event="feed:new_post",
            channel="feed:global",
            timestamp="2025-04-07T14:32:00Z",
            data={
                "post_id": "post_123",
                "author": {"id": "user_1"}
            }
        )
        
        result = payload.to_dict()
        
        # Verify required fields
        assert "event" in result
        assert "channel" in result
        assert "timestamp" in result
        assert "data" in result
        assert result["event"] == "feed:new_post"
        assert result["channel"] == "feed:global"


# ============== TEST STATISTICS ==============

class TestStatistics:
    """Tests for WebSocket statistics"""
    
    def test_get_stats(self):
        """Test get_stats returns correct format"""
        from core.realtime_manager import RealtimeManager
        
        manager = RealtimeManager()
        stats = manager.get_stats()
        
        # Verify required fields
        assert "status" in stats
        assert "connections" in stats
        assert "channels" in stats
        assert "messages" in stats
        
        # Verify connection stats
        assert "total_connections" in stats["connections"]
        assert "unique_users" in stats["connections"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])