"""
Tests for Event Schedule Management endpoints
"""
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from core.database import db

pytestmark = pytest.mark.asyncio


class TestEventScheduleEndpoints:
    """Test suite for event schedule management"""

    @pytest.fixture
    def test_user(self):
        """Create a test user"""
        return {
            "email": "schedule_test@example.com",
            "password": "testpass123",
            "full_name": "Schedule Tester",
            "sector": "A"
        }

    @pytest.fixture
    def test_event_data(self):
        """Create test event data with basic schedule"""
        now = datetime.now(timezone.utc)
        return {
            "title": "Test Event Schedule",
            "description": "Testing schedule management",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["A", "B"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome", "Presentations", "Networking"]
        }

    async def test_create_event_with_schedule(self, client, test_user, test_event_data):
        """Test creating an event with initial schedule"""
        # Register user
        client.post("/auth/register", json=test_user)
        
        # Login
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        resp = client.post("/events", json=test_event_data, headers=headers)
        assert resp.status_code == 200
        test_event = resp.json()
        
        # Verify schedule fields
        assert "agenda" in test_event
        assert isinstance(test_event["agenda"], list)
        assert len(test_event["agenda"]) == 3
        
        # Store event ID for subsequent tests
        return test_event["id"]

    async def test_get_event_schedule(self, client, test_user, test_event_data):
        """Test getting event schedule"""
        # Create event first
        event_id = await self.test_create_event_with_schedule(client, test_user, test_event_data)
        if not event_id:
            pytest.skip("Event creation failed")
        
        # Login
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get schedule
        resp = client.get(f"/events/{event_id}/schedule", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        
        # Verify response structure
        assert "agenda" in data
        assert "sessions" in data
        assert "activities" in data
        assert "timings" in data
        assert "schedule_published" in data
        assert "event_id" in data
        assert data["event_id"] == event_id

    async def test_add_session(self, client, test_user, test_event_data):
        """Test adding a session to schedule"""
        # Create event
        event_id = await self.test_create_event_with_schedule(client, test_user, test_event_data)
        if not event_id:
            pytest.skip("Event creation failed")
        
        # Login
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        session_data = {
            "id": "session-001",
            "title": "Opening Keynote",
            "description": "Welcome and overview",
            "starts_at": (datetime.now(timezone.utc) + timedelta(days=1, hours=1)).isoformat(),
            "ends_at": (datetime.now(timezone.utc) + timedelta(days=1, hours=2)).isoformat(),
            "session_type": "presentation",
            "location": "Main Hall"
        }
        
        resp = client.post(
            f"/events/{event_id}/schedule/sessions",
            json=session_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["session"]["title"] == session_data["title"]

    async def test_add_activity(self, client, test_user, test_event_data):
        """Test adding an activity to schedule"""
        event_id = await self.test_create_event_with_schedule(client, test_user, test_event_data)
        if not event_id:
            pytest.skip("Event creation failed")
        
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        activity_data = {
            "id": "activity-001",
            "title": "Networking Break",
            "description": "Coffee and meet",
            "starts_at": (datetime.now(timezone.utc) + timedelta(days=1, hours=3)).isoformat(),
            "ends_at": (datetime.now(timezone.utc) + timedelta(days=1, hours=3, minutes=30)).isoformat(),
            "activity_type": "networking"
        }
        
        resp = client.post(
            f"/events/{event_id}/schedule/activities",
            json=activity_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["activity"]["title"] == activity_data["title"]

    async def test_add_timing(self, client, test_user, test_event_data):
        """Test adding a timing configuration"""
        event_id = await self.test_create_event_with_schedule(client, test_user, test_event_data)
        if not event_id:
            pytest.skip("Event creation failed")
        
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        timing_data = {
            "id": "timing-001",
            "label": "Morning Session",
            "start_time": "09:00:00",
            "end_time": "12:00:00",
            "duration_minutes": 180,
            "is_recurring": False
        }
        
        resp = client.post(
            f"/events/{event_id}/schedule/timings",
            json=timing_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["timing"]["label"] == timing_data["label"]

    async def test_publish_schedule(self, client, test_user, test_event_data):
        """Test publishing the schedule"""
        event_id = await self.test_create_event_with_schedule(client, test_user, test_event_data)
        if not event_id:
            pytest.skip("Event creation failed")
        
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        resp = client.post(f"/events/{event_id}/schedule/publish", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["schedule_published"] is True

    async def test_reorder_sessions(self, client, test_user, test_event_data):
        """Test reordering sessions"""
        event_id = await self.test_create_event_with_schedule(client, test_user, test_event_data)
        if not event_id:
            pytest.skip("Event creation failed")
        
        # Add two sessions
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        session1 = {"id": "s1", "title": "Session 1", "starts_at": "2025-01-01T10:00:00Z", "ends_at": "2025-01-01T11:00:00Z"}
        session2 = {"id": "s2", "title": "Session 2", "starts_at": "2025-01-01T11:00:00Z", "ends_at": "2025-01-01T12:00:00Z"}
        
        client.post(f"/events/{event_id}/schedule/sessions", json=session1, headers=headers)
        client.post(f"/events/{event_id}/schedule/sessions", json=session2, headers=headers)
        
        # Reorder
        resp = client.post(
            f"/events/{event_id}/schedule/reorder",
            json={"item_type": "sessions", "item_ids": ["s2", "s1"]},
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["new_order"] == ["s2", "s1"]

    async def test_unauthorized_access(self, client, test_user, test_event_data):
        """Test that unauthorized users cannot modify schedule"""
        event_id = await self.test_create_event_with_schedule(client, test_user, test_event_data)
        if not event_id:
            pytest.skip("Event creation failed")
        
        session_data = {
            "id": "session-unauth",
            "title": "Unauthorized Session",
            "starts_at": "2025-01-01T10:00:00Z",
            "ends_at": "2025-01-01T11:00:00Z"
        }
        
        # Try without auth header
        resp = client.post(
            f"/events/{event_id}/schedule/sessions",
            json=session_data
        )
        assert resp.status_code in [401, 403]

    async def test_schedule_validation(self, client, test_user, test_event_data):
        """Test schedule data validation"""
        event_id = await self.test_create_event_with_schedule(client, test_user, test_event_data)
        if not event_id:
            pytest.skip("Event creation failed")
        
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Invalid session (missing required fields)
        invalid_session = {"id": "bad", "title": "Bad Session"}
        resp = client.post(
            f"/events/{event_id}/schedule/sessions",
            json=invalid_session,
            headers=headers
        )
        assert resp.status_code == 400
        assert "missing required field" in resp.json()["detail"].lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
