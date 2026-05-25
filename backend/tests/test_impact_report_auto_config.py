"""
Test Impact Report Auto-Config API Endpoints
Tests the new auto-send configuration for monthly impact reports
"""
import pytest
import requests
import os
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = os.environ.get("TEST_USER_EMAIL", "alexandra.chen@gcnleader.com")
TEST_PASSWORD = TEST_USER_PASSWORD
TEST_ROOM_ID = "269f76c2-9cb9-4410-a2b2-ab7f9dee1c4f"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for leader user"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip(f"Authentication failed: {response.status_code}")


@pytest.fixture
def auth_headers(auth_token):
    """Headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}


class TestImpactReportAutoConfig:
    """Tests for GET/PUT /api/council-rooms/{room_id}/impact-report/auto-config"""
    
    def test_get_auto_config_requires_auth(self):
        """GET auto-config requires authentication"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/auto-config")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✓ GET auto-config requires auth - PASS")
    
    def test_get_auto_config_returns_settings(self, auth_headers):
        """GET auto-config returns auto-send settings"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/auto-config",
            headers=auth_headers
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        # Verify response structure
        assert "auto_impact_reports" in data, "Missing auto_impact_reports field"
        assert "impact_report_day" in data, "Missing impact_report_day field"
        assert "impact_report_note" in data, "Missing impact_report_note field"
        
        # Verify types
        assert isinstance(data["auto_impact_reports"], bool), "auto_impact_reports should be boolean"
        assert isinstance(data["impact_report_day"], int), "impact_report_day should be integer"
        assert isinstance(data["impact_report_note"], str), "impact_report_note should be string"
        
        print(f"✓ GET auto-config returns settings: auto={data['auto_impact_reports']}, day={data['impact_report_day']} - PASS")
    
    def test_get_auto_config_invalid_room(self, auth_headers):
        """GET auto-config returns 404 for invalid room"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/invalid-room-id/impact-report/auto-config",
            headers=auth_headers
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ GET auto-config invalid room returns 404 - PASS")
    
    def test_put_auto_config_requires_auth(self):
        """PUT auto-config requires authentication"""
        response = requests.put(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/auto-config",
            json={"auto_impact_reports": True, "impact_report_day": 15}
        )
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✓ PUT auto-config requires auth - PASS")
    
    def test_put_auto_config_enable_auto_send(self, auth_headers):
        """PUT auto-config enables auto-send with day selection"""
        response = requests.put(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/auto-config",
            headers=auth_headers,
            json={
                "auto_impact_reports": True,
                "impact_report_day": 15,
                "impact_report_note": "Test auto-send note"
            }
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "message" in data, "Missing message field"
        assert data.get("auto_impact_reports") == True, "auto_impact_reports should be True"
        assert data.get("impact_report_day") == 15, "impact_report_day should be 15"
        
        print("✓ PUT auto-config enable auto-send - PASS")
    
    def test_put_auto_config_verify_persistence(self, auth_headers):
        """Verify auto-config changes persist via GET"""
        # First update
        requests.put(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/auto-config",
            headers=auth_headers,
            json={
                "auto_impact_reports": True,
                "impact_report_day": 20,
                "impact_report_note": "Persistence test note"
            }
        )
        
        # Then verify via GET
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/auto-config",
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["auto_impact_reports"] == True, "auto_impact_reports should persist as True"
        assert data["impact_report_day"] == 20, "impact_report_day should persist as 20"
        assert data["impact_report_note"] == "Persistence test note", "impact_report_note should persist"
        
        print("✓ PUT auto-config changes persist - PASS")
    
    def test_put_auto_config_disable_auto_send(self, auth_headers):
        """PUT auto-config disables auto-send"""
        response = requests.put(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/auto-config",
            headers=auth_headers,
            json={
                "auto_impact_reports": False,
                "impact_report_day": 1
            }
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("auto_impact_reports") == False, "auto_impact_reports should be False"
        
        print("✓ PUT auto-config disable auto-send - PASS")
    
    def test_put_auto_config_invalid_day_too_low(self, auth_headers):
        """PUT auto-config rejects day < 1"""
        response = requests.put(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/auto-config",
            headers=auth_headers,
            json={
                "auto_impact_reports": True,
                "impact_report_day": 0
            }
        )
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print("✓ PUT auto-config rejects day < 1 - PASS")
    
    def test_put_auto_config_invalid_day_too_high(self, auth_headers):
        """PUT auto-config rejects day > 28"""
        response = requests.put(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/auto-config",
            headers=auth_headers,
            json={
                "auto_impact_reports": True,
                "impact_report_day": 31
            }
        )
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print("✓ PUT auto-config rejects day > 28 - PASS")
    
    def test_put_auto_config_invalid_room(self, auth_headers):
        """PUT auto-config returns 404 for invalid room"""
        response = requests.put(
            f"{BASE_URL}/api/council-rooms/invalid-room-id/impact-report/auto-config",
            headers=auth_headers,
            json={"auto_impact_reports": True, "impact_report_day": 1}
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ PUT auto-config invalid room returns 404 - PASS")


class TestImpactReportSchedulerIntegration:
    """Tests to verify scheduler is properly configured"""
    
    def test_scheduler_config_stored_in_room(self, auth_headers):
        """Verify scheduler config is stored in room's digest_config"""
        # Enable auto-send
        requests.put(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/auto-config",
            headers=auth_headers,
            json={
                "auto_impact_reports": True,
                "impact_report_day": 5,
                "impact_report_note": "Scheduler test"
            }
        )
        
        # Get room details to verify config is stored
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}",
            headers=auth_headers
        )
        assert response.status_code == 200
        
        room = response.json()
        digest_config = room.get("digest_config", {})
        
        # Verify auto-config fields are in digest_config
        assert digest_config.get("auto_impact_reports") == True, "auto_impact_reports should be in digest_config"
        assert digest_config.get("impact_report_day") == 5, "impact_report_day should be in digest_config"
        
        print("✓ Scheduler config stored in room's digest_config - PASS")


class TestTranslationKeys:
    """Tests to verify pt.json has all required keys"""
    
    def test_pt_json_has_impact_report_keys(self):
        """Verify pt.json has impactReport section with all keys"""
        import json
        
        with open('/app/frontend/src/locales/pt.json', 'r') as f:
            pt = json.load(f)
        
        with open('/app/frontend/src/locales/en.json', 'r') as f:
            en = json.load(f)
        
        # Check impactReport section exists
        assert "impactReport" in pt, "pt.json missing impactReport section"
        
        # Check all impactReport keys match
        en_keys = set(en["impactReport"].keys())
        pt_keys = set(pt["impactReport"].keys())
        
        missing = en_keys - pt_keys
        assert not missing, f"pt.json impactReport missing keys: {missing}"
        
        print(f"✓ pt.json has all impactReport keys ({len(pt_keys)} keys) - PASS")
    
    def test_pt_json_has_council_rooms_keys(self):
        """Verify pt.json has councilRooms section with all keys"""
        import json
        
        with open('/app/frontend/src/locales/pt.json', 'r') as f:
            pt = json.load(f)
        
        with open('/app/frontend/src/locales/en.json', 'r') as f:
            en = json.load(f)
        
        assert "councilRooms" in pt, "pt.json missing councilRooms section"
        
        # Deep compare councilRooms
        def get_all_keys(obj, prefix=""):
            keys = set()
            for k, v in obj.items():
                full_key = f"{prefix}.{k}" if prefix else k
                keys.add(full_key)
                if isinstance(v, dict):
                    keys.update(get_all_keys(v, full_key))
            return keys
        
        en_keys = get_all_keys(en["councilRooms"])
        pt_keys = get_all_keys(pt["councilRooms"])
        
        missing = en_keys - pt_keys
        assert not missing, f"pt.json councilRooms missing keys: {missing}"
        
        print(f"✓ pt.json has all councilRooms keys ({len(pt_keys)} keys) - PASS")
    
    def test_pt_json_has_digest_keys(self):
        """Verify pt.json has digest section with all keys"""
        import json
        
        with open('/app/frontend/src/locales/pt.json', 'r') as f:
            pt = json.load(f)
        
        with open('/app/frontend/src/locales/en.json', 'r') as f:
            en = json.load(f)
        
        assert "digest" in pt, "pt.json missing digest section"
        
        def get_all_keys(obj, prefix=""):
            keys = set()
            for k, v in obj.items():
                full_key = f"{prefix}.{k}" if prefix else k
                keys.add(full_key)
                if isinstance(v, dict):
                    keys.update(get_all_keys(v, full_key))
            return keys
        
        en_keys = get_all_keys(en["digest"])
        pt_keys = get_all_keys(pt["digest"])
        
        missing = en_keys - pt_keys
        assert not missing, f"pt.json digest missing keys: {missing}"
        
        print(f"✓ pt.json has all digest keys ({len(pt_keys)} keys) - PASS")
    
    def test_pt_json_has_analytics_keys(self):
        """Verify pt.json has analytics section with all keys"""
        import json
        
        with open('/app/frontend/src/locales/pt.json', 'r') as f:
            pt = json.load(f)
        
        with open('/app/frontend/src/locales/en.json', 'r') as f:
            en = json.load(f)
        
        assert "analytics" in pt, "pt.json missing analytics section"
        
        en_keys = set(en["analytics"].keys())
        pt_keys = set(pt["analytics"].keys())
        
        missing = en_keys - pt_keys
        assert not missing, f"pt.json analytics missing keys: {missing}"
        
        print(f"✓ pt.json has all analytics keys ({len(pt_keys)} keys) - PASS")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
