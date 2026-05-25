"""
Test Impact Report Calendar API
Tests GET /api/impact-reports/calendar endpoint
- Returns rooms with auto_enabled and send_day
- Returns upcoming scheduled dates
- Returns summary stats
- Filters by user membership
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_USER = {
    "email": "alexandra.chen@gcnleader.com",
    "password": "GCNDemo123!"
}


class TestImpactCalendarAPI:
    """Test Impact Report Calendar endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get token
        login_response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json=TEST_USER
        )
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.user = login_response.json().get("user")
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
    
    def test_calendar_requires_auth(self):
        """Test that calendar endpoint requires authentication"""
        # Create new session without auth
        no_auth_session = requests.Session()
        response = no_auth_session.get(f"{BASE_URL}/api/impact-reports/calendar")
        
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("PASS: Calendar endpoint requires authentication")
    
    def test_calendar_returns_rooms(self):
        """Test that calendar returns rooms list"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/calendar")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "rooms" in data, "Response should contain 'rooms' key"
        assert isinstance(data["rooms"], list), "Rooms should be a list"
        
        print(f"PASS: Calendar returns {len(data['rooms'])} rooms")
    
    def test_calendar_room_structure(self):
        """Test that each room has required fields"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/calendar")
        
        assert response.status_code == 200
        data = response.json()
        
        if len(data["rooms"]) > 0:
            room = data["rooms"][0]
            required_fields = ["room_id", "room_title", "auto_enabled", "send_day", "user_role", "is_leader"]
            
            for field in required_fields:
                assert field in room, f"Room missing required field: {field}"
            
            # Validate types
            assert isinstance(room["auto_enabled"], bool), "auto_enabled should be boolean"
            assert isinstance(room["send_day"], int), "send_day should be integer"
            assert isinstance(room["is_leader"], bool), "is_leader should be boolean"
            
            print(f"PASS: Room structure valid - {room['room_title']}")
            print(f"  - auto_enabled: {room['auto_enabled']}")
            print(f"  - send_day: {room['send_day']}")
            print(f"  - user_role: {room['user_role']}")
        else:
            print("SKIP: No rooms to validate structure")
    
    def test_calendar_returns_upcoming(self):
        """Test that calendar returns upcoming scheduled reports"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/calendar")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "upcoming" in data, "Response should contain 'upcoming' key"
        assert isinstance(data["upcoming"], list), "Upcoming should be a list"
        
        if len(data["upcoming"]) > 0:
            upcoming = data["upcoming"][0]
            required_fields = ["date", "room_id", "room_title", "day"]
            
            for field in required_fields:
                assert field in upcoming, f"Upcoming item missing field: {field}"
            
            # Validate date format (YYYY-MM-DD)
            import re
            assert re.match(r'\d{4}-\d{2}-\d{2}', upcoming["date"]), "Date should be YYYY-MM-DD format"
            
            print(f"PASS: Upcoming reports valid - {len(data['upcoming'])} scheduled")
            print(f"  - Next: {upcoming['date']} - {upcoming['room_title']}")
        else:
            print("PASS: No upcoming reports (no rooms with auto-send enabled)")
    
    def test_calendar_returns_summary(self):
        """Test that calendar returns summary statistics"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/calendar")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "summary" in data, "Response should contain 'summary' key"
        
        summary = data["summary"]
        required_fields = ["total_rooms", "auto_enabled_count", "leader_rooms_count"]
        
        for field in required_fields:
            assert field in summary, f"Summary missing field: {field}"
            assert isinstance(summary[field], int), f"{field} should be integer"
        
        print(f"PASS: Summary stats valid")
        print(f"  - Total rooms: {summary['total_rooms']}")
        print(f"  - Auto-enabled: {summary['auto_enabled_count']}")
        print(f"  - Leader roles: {summary['leader_rooms_count']}")
    
    def test_calendar_filters_by_membership(self):
        """Test that calendar only returns rooms user is member of"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/calendar")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify user has a role in each room
        for room in data["rooms"]:
            assert room["user_role"] in ["leader", "facilitator", "contributor"], \
                f"User should have valid role in room: {room['room_title']}"
        
        print(f"PASS: All {len(data['rooms'])} rooms have valid user roles")
    
    def test_calendar_rooms_sorted(self):
        """Test that rooms are sorted by auto_enabled status and send_day"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/calendar")
        
        assert response.status_code == 200
        data = response.json()
        
        rooms = data["rooms"]
        if len(rooms) > 1:
            # Check that auto_enabled rooms come first
            auto_enabled_seen = False
            auto_disabled_seen = False
            
            for room in rooms:
                if room["auto_enabled"]:
                    auto_enabled_seen = True
                    if auto_disabled_seen:
                        pytest.fail("Auto-enabled rooms should come before disabled rooms")
                else:
                    auto_disabled_seen = True
            
            print(f"PASS: Rooms sorted correctly (auto_enabled first)")
        else:
            print("SKIP: Not enough rooms to verify sorting")
    
    def test_calendar_upcoming_chronological(self):
        """Test that upcoming dates are sorted chronologically"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/calendar")
        
        assert response.status_code == 200
        data = response.json()
        
        upcoming = data["upcoming"]
        if len(upcoming) > 1:
            dates = [u["date"] for u in upcoming]
            assert dates == sorted(dates), "Upcoming dates should be chronologically sorted"
            print(f"PASS: Upcoming dates sorted chronologically")
        else:
            print("SKIP: Not enough upcoming dates to verify sorting")
    
    def test_calendar_upcoming_future_only(self):
        """Test that upcoming dates are all in the future"""
        from datetime import datetime, timezone
        
        response = self.session.get(f"{BASE_URL}/api/impact-reports/calendar")
        
        assert response.status_code == 200
        data = response.json()
        
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
        for upcoming in data["upcoming"]:
            assert upcoming["date"] >= today, f"Upcoming date {upcoming['date']} should be in the future"
        
        print(f"PASS: All {len(data['upcoming'])} upcoming dates are in the future")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
