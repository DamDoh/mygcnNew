"""
Test Impact Report Reminders API
Tests the GET /api/impact-reports/reminders endpoint for email notification reminders
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestImpactReminders:
    """Tests for GET /api/impact-reports/reminders endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get token
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "alexandra.chen@gcnleader.com",
            "password": "GCNDemo123!"
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        else:
            pytest.skip("Authentication failed - skipping tests")
    
    def test_reminders_requires_auth(self):
        """Test that reminders endpoint requires authentication"""
        # Create new session without auth
        no_auth_session = requests.Session()
        response = no_auth_session.get(f"{BASE_URL}/api/impact-reports/reminders")
        
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("PASS: Reminders endpoint requires authentication")
    
    def test_reminders_returns_valid_structure(self):
        """Test that reminders endpoint returns correct data structure"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/reminders")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        
        # Check top-level structure
        assert "reminders" in data, "Response should have 'reminders' field"
        assert "total_upcoming" in data, "Response should have 'total_upcoming' field"
        assert isinstance(data["reminders"], list), "'reminders' should be a list"
        assert isinstance(data["total_upcoming"], int), "'total_upcoming' should be an integer"
        
        print(f"PASS: Reminders endpoint returns valid structure with {len(data['reminders'])} reminders")
    
    def test_reminder_item_structure(self):
        """Test that each reminder item has required fields"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/reminders")
        
        assert response.status_code == 200
        data = response.json()
        
        if len(data["reminders"]) > 0:
            reminder = data["reminders"][0]
            
            # Check required fields
            required_fields = [
                "room_id",
                "room_title", 
                "reminder_date",
                "send_date",
                "days_until_reminder",
                "days_until_send"
            ]
            
            for field in required_fields:
                assert field in reminder, f"Reminder should have '{field}' field"
            
            # Validate data types
            assert isinstance(reminder["room_id"], str), "room_id should be string"
            assert isinstance(reminder["room_title"], str), "room_title should be string"
            assert isinstance(reminder["reminder_date"], str), "reminder_date should be string"
            assert isinstance(reminder["send_date"], str), "send_date should be string"
            assert isinstance(reminder["days_until_reminder"], int), "days_until_reminder should be int"
            assert isinstance(reminder["days_until_send"], int), "days_until_send should be int"
            
            print(f"PASS: Reminder item has all required fields: {reminder['room_title']}")
        else:
            print("PASS: No reminders returned (user may not be leader of any auto-enabled rooms)")
    
    def test_reminder_date_is_3_days_before_send(self):
        """Test that reminder_date is 3 days before send_date"""
        from datetime import datetime
        
        response = self.session.get(f"{BASE_URL}/api/impact-reports/reminders")
        
        assert response.status_code == 200
        data = response.json()
        
        if len(data["reminders"]) > 0:
            reminder = data["reminders"][0]
            
            reminder_date = datetime.strptime(reminder["reminder_date"], "%Y-%m-%d")
            send_date = datetime.strptime(reminder["send_date"], "%Y-%m-%d")
            
            days_diff = (send_date - reminder_date).days
            assert days_diff == 3, f"Expected 3 days between reminder and send, got {days_diff}"
            
            print(f"PASS: Reminder date ({reminder['reminder_date']}) is 3 days before send date ({reminder['send_date']})")
        else:
            print("PASS: No reminders to validate (user may not be leader of any auto-enabled rooms)")
    
    def test_reminders_only_for_leader_rooms(self):
        """Test that reminders only show for rooms where user is leader/facilitator"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/reminders")
        
        assert response.status_code == 200
        data = response.json()
        
        # Get calendar data to compare
        calendar_response = self.session.get(f"{BASE_URL}/api/impact-reports/calendar")
        calendar_data = calendar_response.json()
        
        # Get leader rooms with auto_enabled
        leader_auto_rooms = [
            r for r in calendar_data.get("rooms", [])
            if r.get("is_leader") and r.get("auto_enabled")
        ]
        
        # All reminders should be for leader rooms
        reminder_room_ids = [r["room_id"] for r in data["reminders"]]
        leader_room_ids = [r["room_id"] for r in leader_auto_rooms]
        
        for room_id in reminder_room_ids:
            assert room_id in leader_room_ids, f"Reminder room {room_id} should be a leader room"
        
        print(f"PASS: All {len(data['reminders'])} reminders are for leader rooms")
    
    def test_reminders_sorted_by_date(self):
        """Test that reminders are sorted by reminder_date"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/reminders")
        
        assert response.status_code == 200
        data = response.json()
        
        if len(data["reminders"]) > 1:
            dates = [r["reminder_date"] for r in data["reminders"]]
            assert dates == sorted(dates), "Reminders should be sorted by date"
            print(f"PASS: {len(dates)} reminders are sorted chronologically")
        else:
            print("PASS: Single or no reminders - sorting not applicable")
    
    def test_days_until_values_are_positive(self):
        """Test that days_until values are positive (future dates)"""
        response = self.session.get(f"{BASE_URL}/api/impact-reports/reminders")
        
        assert response.status_code == 200
        data = response.json()
        
        for reminder in data["reminders"]:
            assert reminder["days_until_reminder"] >= 0, "days_until_reminder should be >= 0"
            assert reminder["days_until_send"] >= 0, "days_until_send should be >= 0"
            assert reminder["days_until_send"] > reminder["days_until_reminder"], \
                "days_until_send should be greater than days_until_reminder"
        
        print(f"PASS: All {len(data['reminders'])} reminders have valid days_until values")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
