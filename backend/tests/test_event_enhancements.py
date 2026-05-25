"""
Tests for event system enhancements
Tests for: conflict detection, template validation, enhanced PDF, preview, schedule validation
"""
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
import json

pytestmark = pytest.mark.asyncio


class TestConflictDetection:
    """Tests for session conflict detection"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "conflict_test@example.com",
            "password": "testpass123",
            "full_name": "Conflict Test",
            "sector": "A"
        }
    
    async def test_detect_speaker_conflict(self, client, test_user):
        """Test detection of speaker double-booking conflicts"""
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
            "title": "Conflict Test Event",
            "description": "Testing conflict detection",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["A", "B"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"],
            "sessions": [
                {
                    "id": "session-1",
                    "title": "Morning Keynote",
                    "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "session_type": "presentation",
                    "speakers": ["user-123"],
                    "location": "Main Hall"
                },
                {
                    "id": "session-2",
                    "title": "Workshop",
                    "starts_at": (now + timedelta(days=1, hours=1, minutes=30)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2, minutes=30)).isoformat(),
                    "session_type": "workshop",
                    "speakers": ["user-123"],
                    "location": "Room A"
                }
            ]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Detect conflicts
        resp = client.get(
            f"/events/{event_id}/schedule/conflicts",
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["total_sessions"] == 2
        assert data["total_conflicts"] > 0
        
        # Should detect speaker double-booking
        speaker_conflicts = [c for c in data["conflicts"] if c["type"] == "speaker_double_booking"]
        assert len(speaker_conflicts) > 0
    
    async def test_detect_location_conflict(self, client, test_user):
        """Test detection of location conflicts"""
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
            "title": "Location Conflict Test",
            "description": "Testing location conflict detection",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["A"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"],
            "sessions": [
                {
                    "id": "session-1",
                    "title": "Session A",
                    "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "session_type": "presentation",
                    "location": "Room 101"
                },
                {
                    "id": "session-2",
                    "title": "Session B",
                    "starts_at": (now + timedelta(days=1, hours=1, minutes=30)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2, minutes=30)).isoformat(),
                    "session_type": "workshop",
                    "location": "Room 101"
                }
            ]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Detect conflicts
        resp = client.get(
            f"/events/{event_id}/schedule/conflicts",
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        # Should detect location conflict
        location_conflicts = [c for c in data["conflicts"] if c["type"] == "location_conflict"]
        assert len(location_conflicts) > 0
    
    async def test_no_conflicts(self, client, test_user):
        """Test that properly scheduled sessions have no conflicts"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event with no conflicts
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "No Conflict Test",
            "description": "Testing no conflicts",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["A"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"],
            "sessions": [
                {
                    "id": "session-1",
                    "title": "Session A",
                    "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "session_type": "presentation",
                    "location": "Room 101"
                },
                {
                    "id": "session-2",
                    "title": "Session B",
                    "starts_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=3)).isoformat(),
                    "session_type": "workshop",
                    "location": "Room 101"
                }
            ]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Detect conflicts
        resp = client.get(
            f"/events/{event_id}/schedule/conflicts",
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["total_conflicts"] == 0


class TestTemplateValidation:
    """Tests for template validation"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "validate_test@example.com",
            "password": "testpass123",
            "full_name": "Validate Test",
            "sector": "B"
        }
    
    async def test_valid_template(self, client, test_user):
        """Test validation of a valid template"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Validate template
        template_data = {
            "name": "Valid Template",
            "title": "Valid Session",
            "starts_at": datetime.now(timezone.utc).isoformat(),
            "ends_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "location": "Room 101",
            "session_type": "presentation",
            "max_attendees": 50
        }
        
        resp = client.post(
            "/events/templates/validate",
            json=template_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["is_valid"] is True
        assert len(data["errors"]) == 0
    
    async def test_invalid_template_missing_title(self, client, test_user):
        """Test validation catches missing title"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Validate template without title
        template_data = {
            "starts_at": datetime.now(timezone.utc).isoformat(),
            "ends_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        }
        
        resp = client.post(
            "/events/templates/validate",
            json=template_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["is_valid"] is False
        assert any(e["field"] == "title" for e in data["errors"])
    
    async def test_invalid_template_bad_dates(self, client, test_user):
        """Test validation catches invalid dates"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Validate template with end before start
        now = datetime.now(timezone.utc)
        template_data = {
            "title": "Test",
            "starts_at": now.isoformat(),
            "ends_at": (now - timedelta(hours=1)).isoformat()
        }
        
        resp = client.post(
            "/events/templates/validate",
            json=template_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["is_valid"] is False
        assert any("ends_at" in e.get("field", "") for e in data["errors"])
    
    async def test_template_suggestions(self, client, test_user):
        """Test that validation provides helpful suggestions"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Validate minimal template
        template_data = {
            "title": "Test Session",
            "starts_at": datetime.now(timezone.utc).isoformat(),
            "ends_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "session_type": "presentation"
        }
        
        resp = client.post(
            "/events/templates/validate",
            json=template_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert len(data["suggestions"]) > 0


class TestTemplatePreview:
    """Tests for template preview"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "preview_test@example.com",
            "password": "testpass123",
            "full_name": "Preview Test",
            "sector": "C"
        }
    
    async def test_preview_template(self, client, test_user):
        """Test template preview"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Preview template
        template_data = {
            "name": "Preview Template",
            "title": "Preview Session",
            "starts_at": datetime.now(timezone.utc).isoformat(),
            "ends_at": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
            "location": "Room 101",
            "session_type": "workshop",
            "max_attendees": 30
        }
        
        resp = client.post(
            "/events/templates/preview",
            json=template_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["status"] == "success"
        assert "preview" in data
        assert data["preview"]["title"] == "Preview Session"
        assert data["preview"]["duration_minutes"] == 120
    
    async def test_preview_recurring_template(self, client, test_user):
        """Test preview of recurring template"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Preview recurring template
        template_data = {
            "name": "Recurring Template",
            "title": "Weekly Meeting",
            "starts_at": datetime.now(timezone.utc).isoformat(),
            "ends_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "session_type": "presentation",
            "is_recurring": True,
            "recurrence_type": "weekly",
            "recurrence_count": 4
        }
        
        resp = client.post(
            "/events/templates/preview",
            json=template_data,
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["status"] == "success"
        assert data["preview"]["is_recurring"] is True
        assert "recurrence_preview" in data["preview"]


class TestScheduleValidation:
    """Tests for schedule validation"""
    
    @pytest.fixture
    def test_user(self):
        return {
            "email": "schedule_valid_test@example.com",
            "password": "testpass123",
            "full_name": "Schedule Valid Test",
            "sector": "D"
        }
    
    async def test_validate_schedule_with_issues(self, client, test_user):
        """Test schedule validation detects issues"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create event with issues
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "Schedule Validation Test",
            "description": "Testing schedule validation",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["D"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"],
            "sessions": [
                {
                    "id": "session-1",
                    # Missing title - should trigger issue
                    "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "session_type": "presentation"
                    # Missing location - should trigger warning
                }
            ]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Validate schedule
        resp = client.post(
            f"/events/{event_id}/schedule/validate",
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["total_sessions"] == 1
        assert data["validation_summary"]["issues_count"] > 0
        assert data["validation_summary"]["warnings_count"] > 0
        assert data["is_valid"] is False
    
    async def test_validate_clean_schedule(self, client, test_user):
        """Test validation of clean schedule"""
        # Register and login
        client.post("/auth/register", json=test_user)
        login_resp = client.post("/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create clean event
        now = datetime.now(timezone.utc)
        event_data = {
            "title": "Clean Schedule Test",
            "description": "Testing clean schedule",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["D"],
            "metric_focus": "economic",
            "max_attendees": 50,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=4)).isoformat(),
            "co_hosts": [],
            "agenda": ["Welcome"],
            "sessions": [
                {
                    "id": "session-1",
                    "title": "Clean Session",
                    "starts_at": (now + timedelta(days=1, hours=1)).isoformat(),
                    "ends_at": (now + timedelta(days=1, hours=2)).isoformat(),
                    "session_type": "presentation",
                    "location": "Room 101",
                    "speakers": ["user-456"]
                }
            ]
        }
        
        resp = client.post("/events", json=event_data, headers=headers)
        assert resp.status_code == 200
        event = resp.json()
        event_id = event["id"]
        
        # Validate schedule
        resp = client.post(
            f"/events/{event_id}/schedule/validate",
            headers=headers
        )
        assert resp.status_code == 200
        data = resp.json()
        
        assert data["is_valid"] is True
        assert data["validation_summary"]["high_severity"] == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])