"""
VR Rooms API Tests for GCN Backend
Tests for VR Consultation Chambers Management

Features tested:
- GET /api/vr-rooms/types - Chamber type configurations
- POST /api/vr-rooms - Create a new VR room
- GET /api/vr-rooms - List active rooms with counts
- GET /api/vr-rooms/{id} - Get specific room details
- POST /api/vr-rooms/{id}/join - Join a room
- POST /api/vr-rooms/{id}/leave - Leave a room
- DELETE /api/vr-rooms/{id} - Close a room (creator only)
- PATCH /api/vr-rooms/{id}/participant - Update participant status
- GET /api/vr-rooms/stats/summary - Get VR stats
"""
import pytest
import requests
import os
import time
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from environment
TEST_EMAIL = os.environ.get('TEST_USER_EMAIL', 'alexandra.chen@gcnleader.com')
TEST_PASSWORD = TEST_USER_PASSWORD


class TestVRRoomsAPI:
    """VR Rooms API endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get auth token
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.user = login_response.json().get("user")
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
        
        yield
        
        # Cleanup: Close any test rooms created
        self._cleanup_test_rooms()
    
    def _cleanup_test_rooms(self):
        """Clean up test rooms after tests"""
        try:
            response = self.session.get(f"{BASE_URL}/api/vr-rooms", params={"status": "active"})
            if response.status_code == 200:
                rooms = response.json().get("rooms", [])
                for room in rooms:
                    if room.get("title", "").startswith("TEST_"):
                        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room['id']}")
        except Exception:
            pass
    
    # ============== GET /api/vr-rooms/types ==============
    
    def test_get_chamber_types_success(self):
        """Test GET /api/vr-rooms/types returns chamber configurations"""
        response = self.session.get(f"{BASE_URL}/api/vr-rooms/types")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "chamber_types" in data, "Response should contain 'chamber_types'"
        
        chamber_types = data["chamber_types"]
        
        # Verify all 3 chamber types exist
        assert "council" in chamber_types, "Should have 'council' chamber type"
        assert "innovation" in chamber_types, "Should have 'innovation' chamber type"
        assert "meditation" in chamber_types, "Should have 'meditation' chamber type"
        
        # Verify council chamber config
        council = chamber_types["council"]
        assert council["name"] == "Council Chamber"
        assert council["max_participants"] == 7
        assert "description" in council
        
        # Verify innovation lab config
        innovation = chamber_types["innovation"]
        assert innovation["name"] == "Innovation Lab"
        assert innovation["max_participants"] == 12
        
        # Verify meditation space config
        meditation = chamber_types["meditation"]
        assert meditation["name"] == "Meditation Space"
        assert meditation["max_participants"] == 5
        
        print("✓ GET /api/vr-rooms/types returns correct chamber configurations")
    
    # ============== POST /api/vr-rooms ==============
    
    def test_create_vr_room_council(self):
        """Test POST /api/vr-rooms creates a council chamber room"""
        response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Council Session",
            "description": "Test council meeting"
        })
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "room" in data, "Response should contain 'room'"
        assert "message" in data, "Response should contain 'message'"
        
        room = data["room"]
        assert room["chamber_type"] == "council"
        assert room["title"] == "TEST_Council Session"
        assert room["status"] == "active"
        assert room["max_participants"] == 7
        assert "id" in room
        assert "created_at" in room
        assert "participants" in room
        assert len(room["participants"]) == 1  # Creator is first participant
        assert room["participants"][0]["is_creator"] == True
        
        # Verify room can be fetched
        get_response = self.session.get(f"{BASE_URL}/api/vr-rooms/{room['id']}")
        assert get_response.status_code == 200
        
        print("✓ POST /api/vr-rooms creates council chamber room correctly")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room['id']}")
    
    def test_create_vr_room_innovation(self):
        """Test POST /api/vr-rooms creates an innovation lab room"""
        response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "innovation",
            "title": "TEST_Innovation Session"
        })
        
        assert response.status_code == 200
        
        room = response.json()["room"]
        assert room["chamber_type"] == "innovation"
        assert room["max_participants"] == 12
        
        print("✓ POST /api/vr-rooms creates innovation lab room correctly")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room['id']}")
    
    def test_create_vr_room_meditation(self):
        """Test POST /api/vr-rooms creates a meditation space room"""
        response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "meditation"
        })
        
        assert response.status_code == 200
        
        room = response.json()["room"]
        assert room["chamber_type"] == "meditation"
        assert room["max_participants"] == 5
        # Default title should be used
        assert "Meditation Space" in room["title"]
        
        print("✓ POST /api/vr-rooms creates meditation space room correctly")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room['id']}")
    
    def test_create_vr_room_invalid_type(self):
        """Test POST /api/vr-rooms rejects invalid chamber type"""
        response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "invalid_type"
        })
        
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        assert "Invalid chamber type" in response.json().get("detail", "")
        
        print("✓ POST /api/vr-rooms rejects invalid chamber type")
    
    def test_create_vr_room_private(self):
        """Test POST /api/vr-rooms creates a private room"""
        response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Private Council",
            "is_private": True
        })
        
        assert response.status_code == 200
        
        room = response.json()["room"]
        assert room["is_private"] == True
        
        print("✓ POST /api/vr-rooms creates private room correctly")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room['id']}")
    
    # ============== GET /api/vr-rooms ==============
    
    def test_list_vr_rooms(self):
        """Test GET /api/vr-rooms lists active rooms with counts"""
        # Create a test room first
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_List Test Room"
        })
        assert create_response.status_code == 200
        room_id = create_response.json()["room"]["id"]
        
        # List rooms
        response = self.session.get(f"{BASE_URL}/api/vr-rooms", params={"status": "active"})
        
        assert response.status_code == 200
        
        data = response.json()
        assert "rooms" in data
        assert "total" in data
        assert "active_counts" in data
        
        # Verify active_counts structure
        active_counts = data["active_counts"]
        assert "council" in active_counts
        assert "innovation" in active_counts
        assert "meditation" in active_counts
        
        # Verify our test room is in the list
        rooms = data["rooms"]
        room_ids = [r["id"] for r in rooms]
        assert room_id in room_ids, "Created room should be in the list"
        
        print("✓ GET /api/vr-rooms lists active rooms with counts correctly")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room_id}")
    
    def test_list_vr_rooms_filter_by_type(self):
        """Test GET /api/vr-rooms filters by chamber type"""
        # Create rooms of different types
        council_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Filter Council"
        })
        innovation_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "innovation",
            "title": "TEST_Filter Innovation"
        })
        
        council_id = council_response.json()["room"]["id"]
        innovation_id = innovation_response.json()["room"]["id"]
        
        # Filter by council type
        response = self.session.get(f"{BASE_URL}/api/vr-rooms", params={
            "chamber_type": "council",
            "status": "active"
        })
        
        assert response.status_code == 200
        
        rooms = response.json()["rooms"]
        for room in rooms:
            assert room["chamber_type"] == "council", "All rooms should be council type"
        
        print("✓ GET /api/vr-rooms filters by chamber type correctly")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{council_id}")
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{innovation_id}")
    
    # ============== GET /api/vr-rooms/{id} ==============
    
    def test_get_vr_room_by_id(self):
        """Test GET /api/vr-rooms/{id} returns room details"""
        # Create a room
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Get By ID Room"
        })
        room_id = create_response.json()["room"]["id"]
        
        # Get room by ID
        response = self.session.get(f"{BASE_URL}/api/vr-rooms/{room_id}")
        
        assert response.status_code == 200
        
        data = response.json()
        assert "room" in data
        
        room = data["room"]
        assert room["id"] == room_id
        assert room["title"] == "TEST_Get By ID Room"
        
        print("✓ GET /api/vr-rooms/{id} returns room details correctly")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room_id}")
    
    def test_get_vr_room_not_found(self):
        """Test GET /api/vr-rooms/{id} returns 404 for non-existent room"""
        response = self.session.get(f"{BASE_URL}/api/vr-rooms/non-existent-room-id")
        
        assert response.status_code == 404
        
        print("✓ GET /api/vr-rooms/{id} returns 404 for non-existent room")
    
    # ============== POST /api/vr-rooms/{id}/join ==============
    
    def test_join_vr_room_already_in_room(self):
        """Test POST /api/vr-rooms/{id}/join returns error if already in room"""
        # Create a room (creator is automatically a participant)
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Join Already In Room"
        })
        room_id = create_response.json()["room"]["id"]
        
        # Try to join the same room
        response = self.session.post(f"{BASE_URL}/api/vr-rooms/{room_id}/join")
        
        assert response.status_code == 400
        assert "already in this room" in response.json().get("detail", "").lower()
        
        print("✓ POST /api/vr-rooms/{id}/join returns error if already in room")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room_id}")
    
    def test_join_vr_room_not_found(self):
        """Test POST /api/vr-rooms/{id}/join returns 404 for non-existent room"""
        response = self.session.post(f"{BASE_URL}/api/vr-rooms/non-existent-room-id/join")
        
        assert response.status_code == 404
        
        print("✓ POST /api/vr-rooms/{id}/join returns 404 for non-existent room")
    
    # ============== POST /api/vr-rooms/{id}/leave ==============
    
    def test_leave_vr_room(self):
        """Test POST /api/vr-rooms/{id}/leave removes participant from room"""
        # Create a room
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Leave Room"
        })
        room_id = create_response.json()["room"]["id"]
        
        # Leave the room
        response = self.session.post(f"{BASE_URL}/api/vr-rooms/{room_id}/leave")
        
        assert response.status_code == 200
        assert "left" in response.json().get("message", "").lower()
        
        # Room should be ended since no participants left
        get_response = self.session.get(f"{BASE_URL}/api/vr-rooms/{room_id}")
        if get_response.status_code == 200:
            room = get_response.json()["room"]
            assert room["status"] == "ended", "Room should be ended when last participant leaves"
        
        print("✓ POST /api/vr-rooms/{id}/leave removes participant correctly")
    
    def test_leave_vr_room_not_in_room(self):
        """Test POST /api/vr-rooms/{id}/leave returns error if not in room"""
        # Create a room and leave it
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Leave Not In Room"
        })
        room_id = create_response.json()["room"]["id"]
        
        # Leave the room first
        self.session.post(f"{BASE_URL}/api/vr-rooms/{room_id}/leave")
        
        # Try to leave again - should fail since room is ended
        response = self.session.post(f"{BASE_URL}/api/vr-rooms/{room_id}/leave")
        
        # Should return 400 (not in room) or 404 (room ended)
        assert response.status_code in [400, 404]
        
        print("✓ POST /api/vr-rooms/{id}/leave returns error if not in room")
    
    # ============== DELETE /api/vr-rooms/{id} ==============
    
    def test_close_vr_room_as_creator(self):
        """Test DELETE /api/vr-rooms/{id} closes room when called by creator"""
        # Create a room
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Close Room"
        })
        room_id = create_response.json()["room"]["id"]
        
        # Close the room
        response = self.session.delete(f"{BASE_URL}/api/vr-rooms/{room_id}")
        
        assert response.status_code == 200
        assert "closed" in response.json().get("message", "").lower()
        
        # Verify room is ended
        get_response = self.session.get(f"{BASE_URL}/api/vr-rooms/{room_id}")
        assert get_response.status_code == 200
        room = get_response.json()["room"]
        assert room["status"] == "ended"
        assert room["ended_at"] is not None
        
        print("✓ DELETE /api/vr-rooms/{id} closes room correctly")
    
    def test_close_vr_room_not_found(self):
        """Test DELETE /api/vr-rooms/{id} returns 404 for non-existent room"""
        response = self.session.delete(f"{BASE_URL}/api/vr-rooms/non-existent-room-id")
        
        assert response.status_code == 404
        
        print("✓ DELETE /api/vr-rooms/{id} returns 404 for non-existent room")
    
    def test_close_vr_room_already_ended(self):
        """Test DELETE /api/vr-rooms/{id} returns error for already ended room"""
        # Create and close a room
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Close Already Ended"
        })
        room_id = create_response.json()["room"]["id"]
        
        # Close the room
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room_id}")
        
        # Try to close again
        response = self.session.delete(f"{BASE_URL}/api/vr-rooms/{room_id}")
        
        assert response.status_code == 400
        assert "already ended" in response.json().get("detail", "").lower()
        
        print("✓ DELETE /api/vr-rooms/{id} returns error for already ended room")
    
    # ============== PATCH /api/vr-rooms/{id}/participant ==============
    
    def test_update_participant_status(self):
        """Test PATCH /api/vr-rooms/{id}/participant updates mic/video status"""
        # Create a room
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Update Status"
        })
        room_id = create_response.json()["room"]["id"]
        
        # Update mic status
        response = self.session.patch(f"{BASE_URL}/api/vr-rooms/{room_id}/participant", json={
            "mic_enabled": False
        })
        
        assert response.status_code == 200
        
        room = response.json()["room"]
        # Find current user's participant entry
        user_participant = None
        for p in room["participants"]:
            if p["user_id"] == self.user["id"]:
                user_participant = p
                break
        
        assert user_participant is not None
        assert user_participant["mic_enabled"] == False
        
        # Update video status
        response = self.session.patch(f"{BASE_URL}/api/vr-rooms/{room_id}/participant", json={
            "video_enabled": False
        })
        
        assert response.status_code == 200
        
        room = response.json()["room"]
        for p in room["participants"]:
            if p["user_id"] == self.user["id"]:
                assert p["video_enabled"] == False
                break
        
        print("✓ PATCH /api/vr-rooms/{id}/participant updates status correctly")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room_id}")
    
    # ============== GET /api/vr-rooms/stats/summary ==============
    
    def test_get_vr_stats(self):
        """Test GET /api/vr-rooms/stats/summary returns statistics"""
        response = self.session.get(f"{BASE_URL}/api/vr-rooms/stats/summary")
        
        assert response.status_code == 200
        
        data = response.json()
        assert "active_rooms" in data
        assert "total_rooms" in data
        assert "total_participants" in data
        assert "rooms_by_type" in data
        assert "user_active_rooms" in data
        
        # Verify rooms_by_type structure
        rooms_by_type = data["rooms_by_type"]
        assert "council" in rooms_by_type
        assert "innovation" in rooms_by_type
        assert "meditation" in rooms_by_type
        
        print("✓ GET /api/vr-rooms/stats/summary returns statistics correctly")


class TestVRRoomsIntegration:
    """Integration tests for VR Rooms workflow"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.user = login_response.json().get("user")
        else:
            pytest.skip("Authentication failed")
        
        yield
    
    def test_full_room_lifecycle(self):
        """Test complete room lifecycle: create -> update status -> leave"""
        # 1. Create room
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "innovation",
            "title": "TEST_Full Lifecycle Room",
            "description": "Testing full room lifecycle"
        })
        
        assert create_response.status_code == 200
        room = create_response.json()["room"]
        room_id = room["id"]
        
        # Verify room is in list
        list_response = self.session.get(f"{BASE_URL}/api/vr-rooms", params={"status": "active"})
        assert list_response.status_code == 200
        room_ids = [r["id"] for r in list_response.json()["rooms"]]
        assert room_id in room_ids
        
        # 2. Update participant status
        update_response = self.session.patch(f"{BASE_URL}/api/vr-rooms/{room_id}/participant", json={
            "mic_enabled": False,
            "video_enabled": False
        })
        assert update_response.status_code == 200
        
        # 3. Leave room (should end it since only participant)
        leave_response = self.session.post(f"{BASE_URL}/api/vr-rooms/{room_id}/leave")
        assert leave_response.status_code == 200
        
        # 4. Verify room is ended
        get_response = self.session.get(f"{BASE_URL}/api/vr-rooms/{room_id}")
        assert get_response.status_code == 200
        assert get_response.json()["room"]["status"] == "ended"
        
        print("✓ Full room lifecycle test passed")
    
    def test_active_counts_update(self):
        """Test that active_counts update correctly when rooms are created/closed"""
        # Get initial counts
        initial_response = self.session.get(f"{BASE_URL}/api/vr-rooms", params={"status": "active"})
        initial_counts = initial_response.json()["active_counts"]
        initial_council = initial_counts.get("council", 0)
        
        # Create a council room
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Count Update Room"
        })
        room_id = create_response.json()["room"]["id"]
        
        # Check counts increased
        after_create_response = self.session.get(f"{BASE_URL}/api/vr-rooms", params={"status": "active"})
        after_create_counts = after_create_response.json()["active_counts"]
        assert after_create_counts["council"] == initial_council + 1
        
        # Close the room
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room_id}")
        
        # Check counts decreased
        after_close_response = self.session.get(f"{BASE_URL}/api/vr-rooms", params={"status": "active"})
        after_close_counts = after_close_response.json()["active_counts"]
        assert after_close_counts["council"] == initial_council
        
        print("✓ Active counts update correctly")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
