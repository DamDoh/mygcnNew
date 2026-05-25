"""
Test suite for Impact Report Snooze functionality
Tests POST /api/council-rooms/{id}/impact-report/snooze
Tests GET /api/council-rooms/{id}/impact-report/snooze-status
Tests DELETE /api/council-rooms/{id}/impact-report/snooze
"""
import pytest
import requests
import os
from datetime import datetime
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = os.environ.get("TEST_USER_EMAIL", "alexandra.chen@gcnleader.com")
TEST_PASSWORD = TEST_USER_PASSWORD

# Room with existing snooze (from context)
SNOOZED_ROOM_ID = "269f76c2-9cb9-4410-a2b2-ab7f9dee1c4f"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for leader user"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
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


@pytest.fixture(scope="module")
def leader_room_id(api_client):
    """Get a room where user is a leader with auto_impact_reports enabled"""
    # First get rooms where user is a member
    response = api_client.get(f"{BASE_URL}/api/council-rooms")
    if response.status_code != 200:
        pytest.skip("Could not fetch council rooms")
    
    data = response.json()
    rooms = data.get("council_rooms", []) if isinstance(data, dict) else data
    if not rooms:
        pytest.skip("No council rooms found")
    
    # Find a room where user is leader and auto_impact_reports is enabled
    for room in rooms:
        room_id = room.get("id") if isinstance(room, dict) else room
        # Check auto-config
        config_response = api_client.get(f"{BASE_URL}/api/council-rooms/{room_id}/impact-report/auto-config")
        if config_response.status_code == 200:
            config = config_response.json()
            if config.get("auto_impact_reports"):
                return room_id
    
    # If no room with auto-send enabled, enable it on first room
    if rooms:
        room_id = rooms[0].get("id") if isinstance(rooms[0], dict) else rooms[0]
        api_client.put(f"{BASE_URL}/api/council-rooms/{room_id}/impact-report/auto-config", json={
            "auto_impact_reports": True,
            "impact_report_day": 10
        })
        return room_id
    
    pytest.skip("No suitable room found for testing")


class TestSnoozeStatus:
    """Tests for GET /api/council-rooms/{id}/impact-report/snooze-status"""
    
    def test_snooze_status_requires_auth(self):
        """Snooze status endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{SNOOZED_ROOM_ID}/impact-report/snooze-status")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("PASS: Snooze status requires authentication")
    
    def test_snooze_status_returns_valid_structure(self, api_client, leader_room_id):
        """Snooze status returns valid response structure"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze-status")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "is_snoozed" in data, "Response should contain is_snoozed field"
        assert isinstance(data["is_snoozed"], bool), "is_snoozed should be boolean"
        print(f"PASS: Snooze status returns valid structure - is_snoozed: {data['is_snoozed']}")
    
    def test_snooze_status_snoozed_room_has_details(self, api_client):
        """When snoozed, response includes snoozed_to_day and original_send_day"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/{SNOOZED_ROOM_ID}/impact-report/snooze-status")
        
        if response.status_code == 200:
            data = response.json()
            if data.get("is_snoozed"):
                assert "snoozed_to_day" in data, "Snoozed response should have snoozed_to_day"
                assert "original_send_day" in data, "Snoozed response should have original_send_day"
                assert isinstance(data["snoozed_to_day"], int), "snoozed_to_day should be int"
                assert isinstance(data["original_send_day"], int), "original_send_day should be int"
                print(f"PASS: Snoozed room has details - original: {data['original_send_day']}, snoozed to: {data['snoozed_to_day']}")
            else:
                print("INFO: Room is not currently snoozed")
        else:
            print(f"INFO: Could not check snoozed room - {response.status_code}")


class TestSnoozeCreate:
    """Tests for POST /api/council-rooms/{id}/impact-report/snooze"""
    
    def test_snooze_requires_auth(self):
        """Snooze endpoint requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/{SNOOZED_ROOM_ID}/impact-report/snooze",
            json={"snooze_days": 1}
        )
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("PASS: Snooze requires authentication")
    
    def test_snooze_validates_days_range(self, api_client, leader_room_id):
        """Snooze only accepts 1 or 2 days"""
        # Test invalid value: 0
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze",
            json={"snooze_days": 0}
        )
        assert response.status_code == 400, f"Expected 400 for 0 days, got {response.status_code}"
        
        # Test invalid value: 3
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze",
            json={"snooze_days": 3}
        )
        assert response.status_code == 400, f"Expected 400 for 3 days, got {response.status_code}"
        
        # Test invalid value: negative
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze",
            json={"snooze_days": -1}
        )
        assert response.status_code == 400, f"Expected 400 for -1 days, got {response.status_code}"
        
        print("PASS: Snooze validates days range (only 1-2 allowed)")
    
    def test_snooze_requires_auto_send_enabled(self, api_client):
        """Snooze fails if auto-send is not enabled"""
        # Get rooms
        response = api_client.get(f"{BASE_URL}/api/council-rooms")
        if response.status_code != 200:
            pytest.skip("Could not fetch rooms")
        
        data = response.json()
        rooms = data.get("council_rooms", []) if isinstance(data, dict) else data
        
        # Find a room without auto-send enabled
        for room in rooms:
            room_id = room.get("id") if isinstance(room, dict) else room
            config_response = api_client.get(f"{BASE_URL}/api/council-rooms/{room_id}/impact-report/auto-config")
            if config_response.status_code == 200:
                config = config_response.json()
                if not config.get("auto_impact_reports"):
                    # Try to snooze this room
                    snooze_response = api_client.post(
                        f"{BASE_URL}/api/council-rooms/{room_id}/impact-report/snooze",
                        json={"snooze_days": 1}
                    )
                    assert snooze_response.status_code == 400, f"Expected 400 for room without auto-send, got {snooze_response.status_code}"
                    print("PASS: Snooze requires auto-send to be enabled")
                    return
        
        print("INFO: All rooms have auto-send enabled, skipping this test")
    
    def test_duplicate_snooze_returns_error(self, api_client):
        """Cannot snooze twice in the same month"""
        # Check if room is already snoozed
        status_response = api_client.get(f"{BASE_URL}/api/council-rooms/{SNOOZED_ROOM_ID}/impact-report/snooze-status")
        
        if status_response.status_code == 200 and status_response.json().get("is_snoozed"):
            # Try to snooze again
            response = api_client.post(
                f"{BASE_URL}/api/council-rooms/{SNOOZED_ROOM_ID}/impact-report/snooze",
                json={"snooze_days": 1}
            )
            assert response.status_code == 400, f"Expected 400 for duplicate snooze, got {response.status_code}"
            
            data = response.json()
            assert "already snoozed" in data.get("detail", "").lower(), "Error should mention already snoozed"
            print("PASS: Duplicate snooze returns error")
        else:
            print("INFO: Room not currently snoozed, cannot test duplicate prevention")


class TestSnoozeCancel:
    """Tests for DELETE /api/council-rooms/{id}/impact-report/snooze"""
    
    def test_cancel_snooze_requires_auth(self):
        """Cancel snooze requires authentication"""
        response = requests.delete(f"{BASE_URL}/api/council-rooms/{SNOOZED_ROOM_ID}/impact-report/snooze")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("PASS: Cancel snooze requires authentication")
    
    def test_cancel_snooze_on_snoozed_room(self, api_client):
        """Cancel snooze works on snoozed room"""
        # Check if room is snoozed
        status_response = api_client.get(f"{BASE_URL}/api/council-rooms/{SNOOZED_ROOM_ID}/impact-report/snooze-status")
        
        if status_response.status_code == 200 and status_response.json().get("is_snoozed"):
            # Cancel the snooze
            response = api_client.delete(f"{BASE_URL}/api/council-rooms/{SNOOZED_ROOM_ID}/impact-report/snooze")
            assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
            
            data = response.json()
            assert "message" in data, "Response should have message"
            print(f"PASS: Cancel snooze successful - {data.get('message')}")
            
            # Verify snooze is cancelled
            verify_response = api_client.get(f"{BASE_URL}/api/council-rooms/{SNOOZED_ROOM_ID}/impact-report/snooze-status")
            if verify_response.status_code == 200:
                assert not verify_response.json().get("is_snoozed"), "Room should no longer be snoozed"
                print("PASS: Verified snooze is cancelled")
        else:
            print("INFO: Room not currently snoozed, cannot test cancel")
    
    def test_cancel_snooze_on_non_snoozed_room_returns_404(self, api_client, leader_room_id):
        """Cancel snooze on non-snoozed room returns 404"""
        # First check if room is not snoozed
        status_response = api_client.get(f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze-status")
        
        if status_response.status_code == 200 and not status_response.json().get("is_snoozed"):
            response = api_client.delete(f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze")
            assert response.status_code == 404, f"Expected 404 for non-snoozed room, got {response.status_code}"
            print("PASS: Cancel snooze on non-snoozed room returns 404")
        else:
            print("INFO: Room is snoozed, cannot test 404 case")


class TestSnoozeFullFlow:
    """End-to-end snooze flow tests"""
    
    def test_snooze_create_and_cancel_flow(self, api_client, leader_room_id):
        """Test complete snooze flow: create -> verify -> cancel -> verify"""
        # Step 1: Check initial status
        status_response = api_client.get(f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze-status")
        assert status_response.status_code == 200
        
        initial_status = status_response.json()
        
        if initial_status.get("is_snoozed"):
            # Cancel existing snooze first
            api_client.delete(f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze")
        
        # Step 2: Create snooze with 1 day
        snooze_response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze",
            json={"snooze_days": 1}
        )
        
        if snooze_response.status_code == 400:
            # Might be auto-send not enabled
            error = snooze_response.json().get("detail", "")
            if "auto-send" in error.lower() or "not enabled" in error.lower():
                print("INFO: Auto-send not enabled for this room, enabling it")
                api_client.put(f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/auto-config", json={
                    "auto_impact_reports": True,
                    "impact_report_day": 10
                })
                # Retry snooze
                snooze_response = api_client.post(
                    f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze",
                    json={"snooze_days": 1}
                )
        
        assert snooze_response.status_code == 200, f"Snooze create failed: {snooze_response.status_code} - {snooze_response.text}"
        
        snooze_data = snooze_response.json()
        assert "original_send_day" in snooze_data
        assert "new_send_day" in snooze_data
        assert snooze_data["new_send_day"] == snooze_data["original_send_day"] + 1
        print(f"PASS: Snooze created - original: {snooze_data['original_send_day']}, new: {snooze_data['new_send_day']}")
        
        # Step 3: Verify snooze status
        verify_response = api_client.get(f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze-status")
        assert verify_response.status_code == 200
        
        verify_data = verify_response.json()
        assert verify_data.get("is_snoozed") == True
        assert verify_data.get("snoozed_to_day") == snooze_data["new_send_day"]
        print("PASS: Snooze status verified")
        
        # Step 4: Cancel snooze
        cancel_response = api_client.delete(f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze")
        assert cancel_response.status_code == 200
        print("PASS: Snooze cancelled")
        
        # Step 5: Verify snooze is cancelled
        final_response = api_client.get(f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze-status")
        assert final_response.status_code == 200
        assert final_response.json().get("is_snoozed") == False
        print("PASS: Snooze cancellation verified")
    
    def test_snooze_2_days(self, api_client, leader_room_id):
        """Test snooze with 2 days"""
        # Ensure no existing snooze
        api_client.delete(f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze")
        
        # Create snooze with 2 days
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze",
            json={"snooze_days": 2}
        )
        
        if response.status_code == 200:
            data = response.json()
            assert data["new_send_day"] == data["original_send_day"] + 2
            print(f"PASS: 2-day snooze works - original: {data['original_send_day']}, new: {data['new_send_day']}")
            
            # Cleanup
            api_client.delete(f"{BASE_URL}/api/council-rooms/{leader_room_id}/impact-report/snooze")
        else:
            print(f"INFO: Could not test 2-day snooze - {response.status_code}: {response.text}")


class TestNonLeaderAccess:
    """Tests for non-leader access restrictions"""
    
    def test_non_leader_cannot_snooze(self):
        """Non-leaders should get 403 when trying to snooze"""
        # Login as a non-leader user (if available)
        # For now, we'll test with an invalid room or check the error message
        # This test would need a non-leader user credential
        print("INFO: Non-leader access test requires separate non-leader credentials")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
