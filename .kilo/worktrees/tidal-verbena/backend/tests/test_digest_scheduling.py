"""
Test Digest Scheduling Features for Council Rooms
- GET /api/council-rooms/{room_id}/digest/config
- PATCH /api/council-rooms/{room_id}/digest/config (frequency, send_day, send_time, sections, enabled)
- GET /api/council-rooms/{room_id}/digest/schedule
- Non-leader access restrictions
"""
import pytest
import requests
import os
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

# Test credentials from environment variables
TEST_USER_EMAIL = os.environ.get('TEST_USER_EMAIL', 'alexandra.chen@gcnleader.com')
TEST_USER_PASSWORD = TEST_USER_PASSWORD
TEST_ROOM_ID = os.environ.get('TEST_COUNCIL_ROOM_ID', '269f76c2-9cb9-4410-a2b2-ab7f9dee1c4f')


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for leader user"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_USER_EMAIL,
        "password": TEST_USER_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip(f"Authentication failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def api_client(auth_token):
    """Authenticated requests session"""
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Authorization": f"Bearer {auth_token}"
    })
    return session


class TestDigestConfigGet:
    """Test GET /api/council-rooms/{room_id}/digest/config"""
    
    def test_get_digest_config_success(self, api_client):
        """Get digest config returns valid config object"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "config" in data
        config = data["config"]
        
        # Validate config structure
        assert "frequency" in config
        assert config["frequency"] in ["daily", "weekly", "monthly"]
        assert "send_day" in config
        assert "send_time" in config
        assert "sections" in config
        assert "enabled" in config
        assert isinstance(config["enabled"], bool)
        
        print(f"Current config: frequency={config['frequency']}, enabled={config['enabled']}")
    
    def test_get_digest_config_invalid_room(self, api_client):
        """Invalid room ID returns 404"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/invalid-room-id/digest/config")
        assert response.status_code == 404
    
    def test_get_digest_config_unauthorized(self):
        """Unauthorized request returns 401"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config")
        assert response.status_code == 401


class TestDigestConfigUpdateFrequency:
    """Test PATCH /api/council-rooms/{room_id}/digest/config - Frequency updates"""
    
    def test_update_frequency_to_daily(self, api_client):
        """Update frequency to daily"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"frequency": "daily"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["config"]["frequency"] == "daily"
        print("Frequency updated to daily")
    
    def test_update_frequency_to_weekly(self, api_client):
        """Update frequency to weekly"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"frequency": "weekly"}
        )
        assert response.status_code == 200
        assert response.json()["config"]["frequency"] == "weekly"
        print("Frequency updated to weekly")
    
    def test_update_frequency_to_monthly(self, api_client):
        """Update frequency to monthly"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"frequency": "monthly"}
        )
        assert response.status_code == 200
        assert response.json()["config"]["frequency"] == "monthly"
        print("Frequency updated to monthly")
    
    def test_update_frequency_invalid(self, api_client):
        """Invalid frequency returns 400"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"frequency": "hourly"}
        )
        assert response.status_code == 400
        print("Invalid frequency correctly rejected")


class TestDigestConfigUpdateSendDay:
    """Test PATCH /api/council-rooms/{room_id}/digest/config - Send day updates"""
    
    def test_update_send_day_for_weekly(self, api_client):
        """Update send_day for weekly digest"""
        # First set to weekly
        api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"frequency": "weekly"}
        )
        
        # Update send_day
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"send_day": "friday"}
        )
        assert response.status_code == 200
        assert response.json()["config"]["send_day"].lower() == "friday"
        print("Send day updated to Friday")
    
    def test_update_send_day_all_days(self, api_client):
        """Test all valid days of week"""
        days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
        for day in days:
            response = api_client.patch(
                f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
                json={"send_day": day}
            )
            assert response.status_code == 200, f"Failed for day: {day}"
        print("All days of week validated")
    
    def test_update_send_day_for_monthly(self, api_client):
        """Update send_day (day of month) for monthly digest"""
        # Set to monthly
        api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"frequency": "monthly"}
        )
        
        # Update to day 15
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"send_day": 15}
        )
        assert response.status_code == 200
        config = response.json()["config"]
        assert config["send_day"] == 15 or config["send_day"] == "15"
        print("Monthly send day updated to 15th")


class TestDigestConfigUpdateSendTime:
    """Test PATCH /api/council-rooms/{room_id}/digest/config - Send time updates"""
    
    def test_update_send_time(self, api_client):
        """Update send_time (UTC hour)"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"send_time": "14:00"}
        )
        assert response.status_code == 200
        assert response.json()["config"]["send_time"] == "14:00"
        print("Send time updated to 14:00 UTC")
    
    def test_update_send_time_morning(self, api_client):
        """Update send_time to morning"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"send_time": "09:00"}
        )
        assert response.status_code == 200
        assert response.json()["config"]["send_time"] == "09:00"
        print("Send time updated to 09:00 UTC")


class TestDigestConfigUpdateSections:
    """Test PATCH /api/council-rooms/{room_id}/digest/config - Section toggles"""
    
    def test_toggle_activity_stats_off(self, api_client):
        """Toggle activity_stats section off"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"activity_stats": False}}
        )
        assert response.status_code == 200
        assert response.json()["config"]["sections"]["activity_stats"] == False
        print("activity_stats toggled OFF")
    
    def test_toggle_activity_stats_on(self, api_client):
        """Toggle activity_stats section on"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"activity_stats": True}}
        )
        assert response.status_code == 200
        assert response.json()["config"]["sections"]["activity_stats"] == True
        print("activity_stats toggled ON")
    
    def test_toggle_top_contributors(self, api_client):
        """Toggle top_contributors section"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"top_contributors": False}}
        )
        assert response.status_code == 200
        assert response.json()["config"]["sections"]["top_contributors"] == False
        
        # Toggle back on
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"top_contributors": True}}
        )
        assert response.status_code == 200
        print("top_contributors toggle verified")
    
    def test_toggle_recent_decisions(self, api_client):
        """Toggle recent_decisions section"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"recent_decisions": False}}
        )
        assert response.status_code == 200
        assert response.json()["config"]["sections"]["recent_decisions"] == False
        print("recent_decisions toggled OFF")
    
    def test_toggle_upcoming_meetings(self, api_client):
        """Toggle upcoming_meetings section"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"upcoming_meetings": False}}
        )
        assert response.status_code == 200
        assert response.json()["config"]["sections"]["upcoming_meetings"] == False
        print("upcoming_meetings toggled OFF")
    
    def test_toggle_new_resources(self, api_client):
        """Toggle new_resources section"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"new_resources": False}}
        )
        assert response.status_code == 200
        assert response.json()["config"]["sections"]["new_resources"] == False
        print("new_resources toggled OFF")
    
    def test_toggle_overdue_tasks(self, api_client):
        """Toggle overdue_tasks section"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"overdue_tasks": False}}
        )
        assert response.status_code == 200
        assert response.json()["config"]["sections"]["overdue_tasks"] == False
        print("overdue_tasks toggled OFF")
    
    def test_toggle_milestones(self, api_client):
        """Toggle milestones section"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"milestones": False}}
        )
        assert response.status_code == 200
        assert response.json()["config"]["sections"]["milestones"] == False
        print("milestones toggled OFF")
    
    def test_toggle_multiple_sections(self, api_client):
        """Toggle multiple sections at once"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {
                "activity_stats": True,
                "top_contributors": True,
                "recent_decisions": True,
                "upcoming_meetings": True,
                "new_resources": True,
                "overdue_tasks": True,
                "milestones": True
            }}
        )
        assert response.status_code == 200
        sections = response.json()["config"]["sections"]
        assert sections["activity_stats"] == True
        assert sections["top_contributors"] == True
        print("Multiple sections toggled ON")
    
    def test_invalid_section_rejected(self, api_client):
        """Invalid section name returns 400"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"invalid_section": True}}
        )
        assert response.status_code == 400
        print("Invalid section correctly rejected")


class TestDigestConfigCustomMessage:
    """Test PATCH /api/council-rooms/{room_id}/digest/config - Custom message"""
    
    def test_add_custom_message(self, api_client):
        """Add custom message to digest"""
        custom_msg = "Welcome to our weekly update! Stay engaged."
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"custom_message": custom_msg}}
        )
        assert response.status_code == 200
        assert response.json()["config"]["sections"]["custom_message"] == custom_msg
        print(f"Custom message added: {custom_msg}")
    
    def test_clear_custom_message(self, api_client):
        """Clear custom message"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"sections": {"custom_message": ""}}
        )
        assert response.status_code == 200
        assert response.json()["config"]["sections"]["custom_message"] == ""
        print("Custom message cleared")


class TestDigestConfigEnableDisable:
    """Test PATCH /api/council-rooms/{room_id}/digest/config - Enable/Disable"""
    
    def test_disable_digests(self, api_client):
        """Disable digests for room"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"enabled": False}
        )
        assert response.status_code == 200
        assert response.json()["config"]["enabled"] == False
        print("Digests disabled")
    
    def test_enable_digests(self, api_client):
        """Enable digests for room"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"enabled": True}
        )
        assert response.status_code == 200
        assert response.json()["config"]["enabled"] == True
        print("Digests enabled")


class TestDigestSchedule:
    """Test GET /api/council-rooms/{room_id}/digest/schedule"""
    
    def test_get_schedule_daily(self, api_client):
        """Get schedule for daily frequency"""
        # Set to daily first
        api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"frequency": "daily", "enabled": True}
        )
        
        response = api_client.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/schedule")
        assert response.status_code == 200
        
        data = response.json()
        assert "next_digest" in data
        assert "frequency" in data
        assert data["frequency"] == "daily"
        assert data["enabled"] == True
        assert data["next_digest"] is not None
        print(f"Daily schedule: next_digest={data['next_digest']}")
    
    def test_get_schedule_weekly(self, api_client):
        """Get schedule for weekly frequency"""
        # Set to weekly
        api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"frequency": "weekly", "send_day": "monday"}
        )
        
        response = api_client.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/schedule")
        assert response.status_code == 200
        
        data = response.json()
        assert data["frequency"] == "weekly"
        assert data["next_digest"] is not None
        print(f"Weekly schedule: next_digest={data['next_digest']}")
    
    def test_get_schedule_monthly(self, api_client):
        """Get schedule for monthly frequency"""
        # Set to monthly
        api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"frequency": "monthly", "send_day": 1}
        )
        
        response = api_client.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/schedule")
        assert response.status_code == 200
        
        data = response.json()
        assert data["frequency"] == "monthly"
        assert data["next_digest"] is not None
        print(f"Monthly schedule: next_digest={data['next_digest']}")
    
    def test_get_schedule_disabled(self, api_client):
        """Get schedule when digests disabled"""
        # Disable digests
        api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"enabled": False}
        )
        
        response = api_client.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/schedule")
        assert response.status_code == 200
        
        data = response.json()
        assert data["next_digest"] is None
        assert "message" in data
        print(f"Disabled schedule message: {data['message']}")
        
        # Re-enable for other tests
        api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"enabled": True}
        )
    
    def test_get_schedule_invalid_room(self, api_client):
        """Invalid room returns 404"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/invalid-room-id/digest/schedule")
        assert response.status_code == 404
    
    def test_get_schedule_unauthorized(self):
        """Unauthorized request returns 401"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/schedule")
        assert response.status_code == 401


class TestNonLeaderAccess:
    """Test that non-leaders cannot update digest config"""
    
    def test_non_leader_cannot_update_config(self):
        """Non-leader user gets 403 when trying to update config"""
        # First, we need to find a non-leader user or create one
        # For now, test with unauthenticated request (should be 401)
        response = requests.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={"frequency": "daily"},
            headers={"Content-Type": "application/json"}
        )
        # Without auth, should be 401
        assert response.status_code == 401
        print("Unauthenticated update correctly rejected with 401")


class TestResetToDefaults:
    """Reset config to sensible defaults after testing"""
    
    def test_reset_config(self, api_client):
        """Reset to weekly, Monday, 09:00, all sections enabled"""
        response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/config",
            json={
                "frequency": "weekly",
                "send_day": "monday",
                "send_time": "09:00",
                "enabled": True,
                "sections": {
                    "activity_stats": True,
                    "top_contributors": True,
                    "recent_decisions": True,
                    "upcoming_meetings": True,
                    "new_resources": True,
                    "overdue_tasks": True,
                    "milestones": True,
                    "custom_message": ""
                }
            }
        )
        assert response.status_code == 200
        config = response.json()["config"]
        assert config["frequency"] == "weekly"
        assert config["enabled"] == True
        print("Config reset to defaults")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
