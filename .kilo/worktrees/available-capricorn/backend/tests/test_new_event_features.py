"""
Tests for new event system features
Tests for: recurring sessions, templates, PDF export, advanced filtering,
bulk actions, capacity management, and analytics
"""
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from core.database import db
import json

pytestmark = pytest.mark.asyncio


class TestRecurringSessionExpansion:
    """Tests for recurring session expansion logic"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "recurring_test@example.com",
            "password": "testpass123",
            "full_name": "Recurring Test",
            "sector": "A"
        }
    
    @pytest.fixture
    def test_event_data(self):
        now = datetime.now(timezone.utc)
        return {
            "title": "Test Event with Recurring Sessions",
            "description": "Testing recurring session expansion",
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
    
    async def test_create_recurring_session_daily(self, client, test_user, test_event_data):
        """Test creating a daily recurring session"""
        # Register and login user
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        resp = client.post("/events", json=test_event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Create recurring session (daily for 3 days)
        now = datetime.now(timezone.utc)
        session_data = {
            "id": "recurring-session-001",
            "title": "Daily Standup",
            "description": "Daily team standup meeting",
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=1)).isoformat(),
            "session_type": "presentation",
            "is_recurring": True,
            "recurrence_type": "daily",
            "recurrence_count": 3,
            "max_attendees": 20
        }
        
        resp = client.post(
            f"/events/{event_id}/schedule/sessions",
            json=session_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        # Should have created 3 instances (original + 2 more)
        assert data["status"] == "success"
        assert len(data["sessions"]) == 3
        
        # Verify instances have correct dates
        sessions = data["sessions"]
        for i in range(1, len(sessions)):
            prev_start = datetime.fromisoformat(sessions[i-1]["starts_at"])
            curr_start = datetime.fromisoformat(sessions[i]["starts_at"])
            # Should be 1 day apart
            assert (curr_start - prev_start).days == 1
    
    async def test_create_recurring_session_weekly(self, client, test_user, test_event_data):
        """Test creating a weekly recurring session"""
        # Register and login user
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        resp = client.post("/events", json=test_event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Create weekly recurring session (4 weeks)
        now = datetime.now(timezone.utc)
        session_data = {
            "id": "weekly-session-001",
            "title": "Weekly Team Meeting",
            "description": "Weekly team sync",
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
            "session_type": "presentation",
            "is_recurring": True,
            "recurrence_type": "weekly",
            "recurrence_count": 4
        }
        
        resp = client.post(
            f"/events/{event_id}/schedule/sessions",
            json=session_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        # Should have created 4 instances
        assert len(data["sessions"]) == 4
        
        # Verify instances are 1 week apart
        sessions = data["sessions"]
        for i in range(1, len(sessions)):
            prev_start = datetime.fromisoformat(sessions[i-1]["starts_at"])
            curr_start = datetime.fromisoformat(sessions[i]["starts_at"])
            # Should be 7 days apart
            assert (curr_start - prev_start).days == 7
    
    async def test_expand_recurring_sessions_endpoint(self, client, test_user, test_event_data):
        """Test the expand recurring sessions endpoint"""
        # Register and login user
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        resp = client.post("/events", json=test_event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Create recurring session
        now = datetime.now(timezone.utc)
        session_data = {
            "id": "expand-test-session",
            "title": "Expandable Session",
            "description": "Session to be expanded",
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=1)).isoformat(),
            "session_type": "workshop",
            "is_recurring": True,
            "recurrence_type": "daily",
            "recurrence_count": 5
        }
        
        resp = client.post(
            f"/events/{event_id}/schedule/sessions",
            json=session_data,
            headers=headers
        )
        assert resp.status_code == 200
        
        # Now expand it using the endpoint
        resp = client.post(
            f"/events/{event_id}/schedule/sessions/expand-recurring",
            json={"session_id": "expand-test-session"},
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["status"] == "success"
        assert data["instances_created"] == 4  # 5 total - 1 original


class TestSessionTemplates:
    """Tests for session template CRUD operations"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "template_test@example.com",
            "password": "testpass123",
            "full_name": "Template Test",
            "sector": "B"
        }
    
    async def test_create_session_template(self, client, test_user):
        """Test creating a session template"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create template
        template_data = {
            "name": "Keynote Template",
            "description": "Template for keynote presentations",
            "title": "Keynote Address",
            "starts_at": datetime.now(timezone.utc).isoformat(),
            "ends_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "location": "Main Hall",
            "session_type": "presentation",
            "max_attendees": 100,
            "color_code": "#FF5733"
        }
        
        resp = client.post(
            "/events/templates",
            json=template_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert "id" in data
        assert data["name"] == "Keynote Template"
        assert data["title"] == "Keynote Address"
        assert data["session_type"] == "presentation"
        assert data["max_attendees"] == 100
    
    async def test_list_session_templates(self, client, test_user):
        """Test listing session templates"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create a template
        template_data = {
            "name": "Workshop Template",
            "title": "Interactive Workshop",
            "starts_at": datetime.now(timezone.utc).isoformat(),
            "ends_at": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
            "session_type": "workshop"
        }
        
        client.post("/events/templates", json=template_data, headers=headers)
        
        # List templates
        resp = client.get("/events/templates", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        
        assert "templates" in data
        assert len(data["templates"]) >= 1
    
    async def test_get_session_template(self, client, test_user):
        """Test getting a specific template"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create template
        template_data = {
            "name": "Panel Template",
            "title": "Expert Panel",
            "starts_at": datetime.now(timezone.utc).isoformat(),
            "ends_at": (datetime.now(timezone.utc) + timedelta(hours=1.5)).isoformat(),
            "session_type": "panel"
        }
        
        create_resp = client.post(
            "/events/templates",
            json=template_data,
            headers=headers
        )
        template_id = create_resp.json()["id"]
        
        # Get template
        resp = client.get(
            f"/events/templates/{template_id}",
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["id"] == template_id
        assert data["name"] == "Panel Template"
    
    async def test_apply_template_to_event(self, client, test_user):
        """Test applying a template to create a session"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "Test Event",
            "description": "Test event for template",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["A", "B"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Create template
        template_data = {
            "name": "Breakout Template",
            "title": "Breakout Session",
            "description": "Interactive breakout session",
            "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
            "session_type": "breakout",
            "max_attendees": 25
        }
        
        create_resp = client.post(
            "/events/templates",
            json=template_data,
            headers=headers
        )
        template_id = create_resp.json()["id"]
        
        # Apply template to event
        resp = client.post(
            f"/events/{event_id}/schedule/apply-template",
            json={
                "template_id": template_id,
                "overrides": {
                    "starts_at": (now + timedelta(days=1, hours=2)).isoformat()
                }
            },
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["status"] == "success"
        assert data["template_id"] == template_id
        assert "session" in data
        assert data["session"]["title"] == "Breakout Session"


class TestAdvancedFiltering:
    """Tests for advanced attendee filtering"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "filter_test@example.com",
            "password": "testpass123",
            "full_name": "Filter Test",
            "sector": "C"
        }
    
    async def test_advanced_attendee_search(self, client, test_user):
        """Test advanced attendee search with filters"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "Filter Test Event",
            "description": "Testing advanced filters",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["A", "B", "C"],
            "metric_focus": "economic",
            "max_attendees": 100,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Test advanced search
        resp = client.get(
            f"/events/{event_id}/attendees/advanced-search",
            params={
                "status": "valid",
                "sort_by": "registration_date",
                "sort_order": "desc"
            },
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert "attendees" in data
        assert "total" in data
        assert "filters" in data


class TestBulkActions:
    """Tests for bulk attendee actions"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "bulk_test@example.com",
            "password": "testpass123",
            "full_name": "Bulk Test",
            "sector": "D"
        }
    
    async def test_bulk_check_in(self, client, test_user):
        """Test bulk check-in action"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "Bulk Action Event",
            "description": "Testing bulk actions",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["D"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Note: Bulk actions require existing attendees
        # This test verifies the endpoint exists and responds correctly
        resp = client.post(
            f"/events/{event_id}/attendees/bulk-action",
            json={
                "action": "check_in",
                "attendee_ids": []
            },
            headers=headers
        )
        # Should succeed even with empty list
        assert resp.status_code == 200
        data = resp.json()
        
        assert "success" in data
        assert "failed" in data


class TestCapacityManagement:
    """Tests for capacity checking and reservations"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "capacity_test@example.com",
            "password": "testpass123",
            "full_name": "Capacity Test",
            "sector": "E"
        }
    
    async def test_check_capacity(self, client, test_user):
        """Test capacity checking endpoint"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "Capacity Test Event",
            "description": "Testing capacity management",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["E"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Check capacity
        resp = client.post(
            f"/events/{event_id}/capacity/check",
            json={"attendees_count": 10},
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert "has_capacity" in data
        assert "available_spots" in data
        assert data["has_capacity"] is True
        assert data["available_spots"] == 50  # No attendees yet
    
    async def test_reserve_capacity(self, client, test_user):
        """Test capacity reservation"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "Reservation Test Event",
            "description": "Testing capacity reservations",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["E"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Reserve capacity
        resp = client.post(
            f"/events/{event_id}/capacity/reserve",
            json={"count": 5},
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert "id" in data
        assert data["count"] == 5
        assert data["status"] == "reserved"


class TestAnalytics:
    """Tests for analytics endpoints"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "analytics_test@example.com",
            "password": "testpass123",
            "full_name": "Analytics Test",
            "sector": "F"
        }
    
    async def test_comprehensive_analytics(self, client, test_user):
        """Test comprehensive analytics endpoint"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "Analytics Test Event",
            "description": "Testing analytics",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["F"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Get comprehensive analytics
        resp = client.get(
            f"/events/{event_id}/analytics/comprehensive",
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert "event_id" in data
        assert "summary" in data
        assert "tier_breakdown" in data
        assert "sector_breakdown" in data
        assert "registration_timeline" in data
        assert "session_popularity" in data
        
        # Check summary fields
        summary = data["summary"]
        assert "total_tickets" in summary
        assert "engagement_score" in summary
        assert "capacity_filled" in summary
    
    async def test_realtime_analytics(self, client, test_user):
        """Test real-time analytics endpoint"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "Realtime Analytics Test",
            "description": "Testing real-time analytics",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["F"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Get real-time analytics
        resp = client.get(
            f"/events/{event_id}/analytics/realtime",
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert "event_id" in data
        assert "timestamp" in data
        assert "current_attendees" in data
        assert "recent_registrations" in data
        assert "waitlist_size" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])