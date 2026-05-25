"""
Test Council Rooms Meeting Scheduler Feature
- Timezone-aware scheduling
- Meeting platforms (Zoom, Google Meet, Teams, etc.)
- RSVP management
- Email reminders via Resend
- Meeting CRUD operations
"""
import pytest
import requests
import os
from datetime import datetime, timedelta
import uuid
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = os.environ.get("TEST_USER_EMAIL", "alexandra.chen@gcnleader.com")
TEST_PASSWORD = TEST_USER_PASSWORD
TEST_ROOM_ID = "269f76c2-9cb9-4410-a2b2-ab7f9dee1c4f"


class TestMeetingSchedulerPublicEndpoints:
    """Test public endpoints that don't require authentication"""
    
    def test_get_timezones(self):
        """GET /api/timezones - Returns common timezones list"""
        response = requests.get(f"{BASE_URL}/api/timezones")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "timezones" in data, "Response should contain 'timezones' key"
        assert len(data["timezones"]) > 0, "Should have at least one timezone"
        
        # Verify timezone structure
        tz = data["timezones"][0]
        assert "value" in tz, "Timezone should have 'value'"
        assert "label" in tz, "Timezone should have 'label'"
        assert "offset" in tz, "Timezone should have 'offset'"
        
        # Check for common timezones
        tz_values = [t["value"] for t in data["timezones"]]
        assert "UTC" in tz_values, "Should include UTC"
        assert "America/New_York" in tz_values, "Should include New York"
        print(f"PASS: GET /api/timezones - {len(data['timezones'])} timezones returned")
    
    def test_get_meeting_platforms(self):
        """GET /api/meeting-platforms - Returns supported platforms"""
        response = requests.get(f"{BASE_URL}/api/meeting-platforms")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "platforms" in data, "Response should contain 'platforms' key"
        assert len(data["platforms"]) > 0, "Should have at least one platform"
        
        # Verify platform structure
        platform = data["platforms"][0]
        assert "value" in platform, "Platform should have 'value'"
        assert "label" in platform, "Platform should have 'label'"
        assert "icon" in platform, "Platform should have 'icon'"
        
        # Check for expected platforms
        platform_values = [p["value"] for p in data["platforms"]]
        assert "zoom" in platform_values, "Should include Zoom"
        assert "google_meet" in platform_values, "Should include Google Meet"
        assert "microsoft_teams" in platform_values, "Should include Microsoft Teams"
        print(f"PASS: GET /api/meeting-platforms - {len(data['platforms'])} platforms returned")


class TestMeetingSchedulerAuthenticated:
    """Test authenticated meeting scheduler endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get auth token"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        
        if login_response.status_code != 200:
            pytest.skip(f"Login failed: {login_response.status_code} - {login_response.text}")
        
        self.token = login_response.json().get("token")
        self.user = login_response.json().get("user")
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        
        # Get a council room the user is a member of
        rooms_response = requests.get(f"{BASE_URL}/api/council-rooms", headers=self.headers)
        if rooms_response.status_code == 200:
            rooms = rooms_response.json().get("rooms", [])
            if rooms:
                self.room_id = rooms[0]["id"]
            else:
                self.room_id = TEST_ROOM_ID
        else:
            self.room_id = TEST_ROOM_ID
        
        self.created_meeting_ids = []
        yield
        
        # Cleanup: Delete test meetings
        for meeting_id in self.created_meeting_ids:
            try:
                requests.delete(
                    f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/{meeting_id}",
                    headers=self.headers
                )
            except:
                pass
    
    def test_schedule_meeting_basic(self):
        """POST /api/council-rooms/{room_id}/meetings/schedule - Create meeting"""
        # Schedule a meeting for tomorrow
        meeting_time = (datetime.utcnow() + timedelta(days=1)).isoformat() + "Z"
        
        meeting_data = {
            "title": f"TEST_Meeting_{uuid.uuid4().hex[:8]}",
            "description": "Test meeting for automated testing",
            "platform": "zoom",
            "meeting_link": "https://zoom.us/j/123456789",
            "scheduled_time": meeting_time,
            "duration_minutes": 60,
            "timezone": "America/New_York",
            "agenda": ["Review progress", "Discuss next steps"],
            "reminders_enabled": True,
            "send_email_invites": False  # Don't send real emails during test
        }
        
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
            json=meeting_data,
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "id" in data, "Response should contain meeting 'id'"
        assert data["title"] == meeting_data["title"], "Title should match"
        assert data["platform"] == "zoom", "Platform should be zoom"
        assert data["duration_minutes"] == 60, "Duration should be 60"
        assert "attendees" in data, "Should have attendees list"
        assert len(data["attendees"]) > 0, "Should have at least one attendee"
        
        self.created_meeting_ids.append(data["id"])
        print(f"PASS: POST /api/council-rooms/{self.room_id}/meetings/schedule - Meeting created: {data['id']}")
        return data["id"]
    
    def test_schedule_meeting_with_google_meet(self):
        """POST /api/council-rooms/{room_id}/meetings/schedule - Google Meet platform"""
        meeting_time = (datetime.utcnow() + timedelta(days=2)).isoformat() + "Z"
        
        meeting_data = {
            "title": f"TEST_GoogleMeet_{uuid.uuid4().hex[:8]}",
            "platform": "google_meet",
            "meeting_link": "https://meet.google.com/abc-defg-hij",
            "scheduled_time": meeting_time,
            "duration_minutes": 30,
            "timezone": "Europe/London",
            "send_email_invites": False
        }
        
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
            json=meeting_data,
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert data["platform"] == "google_meet"
        
        self.created_meeting_ids.append(data["id"])
        print(f"PASS: Schedule meeting with Google Meet platform")
    
    def test_schedule_meeting_in_person(self):
        """POST /api/council-rooms/{room_id}/meetings/schedule - In-person meeting"""
        meeting_time = (datetime.utcnow() + timedelta(days=3)).isoformat() + "Z"
        
        meeting_data = {
            "title": f"TEST_InPerson_{uuid.uuid4().hex[:8]}",
            "platform": "in_person",
            "location": "Conference Room A, UN Building",
            "scheduled_time": meeting_time,
            "duration_minutes": 90,
            "timezone": "America/New_York",
            "send_email_invites": False
        }
        
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
            json=meeting_data,
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert data["platform"] == "in_person"
        assert data["location"] == "Conference Room A, UN Building"
        
        self.created_meeting_ids.append(data["id"])
        print(f"PASS: Schedule in-person meeting")
    
    def test_get_upcoming_meetings(self):
        """GET /api/council-rooms/{room_id}/meetings/upcoming - List upcoming meetings"""
        # First create a meeting
        meeting_time = (datetime.utcnow() + timedelta(days=1)).isoformat() + "Z"
        meeting_data = {
            "title": f"TEST_Upcoming_{uuid.uuid4().hex[:8]}",
            "platform": "zoom",
            "scheduled_time": meeting_time,
            "duration_minutes": 60,
            "timezone": "UTC",
            "send_email_invites": False
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
            json=meeting_data,
            headers=self.headers
        )
        
        if create_response.status_code == 200:
            self.created_meeting_ids.append(create_response.json()["id"])
        
        # Get upcoming meetings
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/upcoming",
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "meetings" in data, "Response should contain 'meetings'"
        assert "user_timezone" in data, "Response should contain 'user_timezone'"
        
        # Check meeting structure if there are meetings
        if len(data["meetings"]) > 0:
            meeting = data["meetings"][0]
            assert "id" in meeting, "Meeting should have 'id'"
            assert "title" in meeting, "Meeting should have 'title'"
            assert "local_time" in meeting, "Meeting should have 'local_time' conversion"
            assert "attendees_with_times" in meeting, "Meeting should have 'attendees_with_times'"
            
            # Check local_time structure
            local_time = meeting["local_time"]
            assert "formatted" in local_time, "local_time should have 'formatted'"
            assert "timezone" in local_time, "local_time should have 'timezone'"
        
        print(f"PASS: GET /api/council-rooms/{self.room_id}/meetings/upcoming - {len(data['meetings'])} meetings")
    
    def test_rsvp_accept(self):
        """PATCH /api/council-rooms/{room_id}/meetings/{meeting_id}/rsvp - Accept meeting"""
        # Create a meeting first
        meeting_time = (datetime.utcnow() + timedelta(days=1)).isoformat() + "Z"
        meeting_data = {
            "title": f"TEST_RSVP_{uuid.uuid4().hex[:8]}",
            "platform": "zoom",
            "scheduled_time": meeting_time,
            "duration_minutes": 60,
            "timezone": "UTC",
            "send_email_invites": False
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
            json=meeting_data,
            headers=self.headers
        )
        
        assert create_response.status_code == 200, f"Failed to create meeting: {create_response.text}"
        meeting_id = create_response.json()["id"]
        self.created_meeting_ids.append(meeting_id)
        
        # RSVP Accept
        response = requests.patch(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/{meeting_id}/rsvp",
            json={"status": "accepted"},
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        assert "accepted" in data["message"].lower(), "Message should confirm acceptance"
        
        print(f"PASS: RSVP Accept - {data['message']}")
    
    def test_rsvp_decline(self):
        """PATCH /api/council-rooms/{room_id}/meetings/{meeting_id}/rsvp - Decline meeting"""
        # Create a meeting first
        meeting_time = (datetime.utcnow() + timedelta(days=1)).isoformat() + "Z"
        meeting_data = {
            "title": f"TEST_RSVPDecline_{uuid.uuid4().hex[:8]}",
            "platform": "zoom",
            "scheduled_time": meeting_time,
            "duration_minutes": 60,
            "timezone": "UTC",
            "send_email_invites": False
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
            json=meeting_data,
            headers=self.headers
        )
        
        assert create_response.status_code == 200
        meeting_id = create_response.json()["id"]
        self.created_meeting_ids.append(meeting_id)
        
        # RSVP Decline
        response = requests.patch(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/{meeting_id}/rsvp",
            json={"status": "declined"},
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "declined" in data["message"].lower()
        
        print(f"PASS: RSVP Decline - {data['message']}")
    
    def test_rsvp_tentative(self):
        """PATCH /api/council-rooms/{room_id}/meetings/{meeting_id}/rsvp - Tentative RSVP"""
        # Create a meeting first
        meeting_time = (datetime.utcnow() + timedelta(days=1)).isoformat() + "Z"
        meeting_data = {
            "title": f"TEST_RSVPTentative_{uuid.uuid4().hex[:8]}",
            "platform": "zoom",
            "scheduled_time": meeting_time,
            "duration_minutes": 60,
            "timezone": "UTC",
            "send_email_invites": False
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
            json=meeting_data,
            headers=self.headers
        )
        
        assert create_response.status_code == 200
        meeting_id = create_response.json()["id"]
        self.created_meeting_ids.append(meeting_id)
        
        # RSVP Tentative
        response = requests.patch(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/{meeting_id}/rsvp",
            json={"status": "tentative"},
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "tentative" in data["message"].lower()
        
        print(f"PASS: RSVP Tentative - {data['message']}")
    
    def test_send_manual_reminder(self):
        """POST /api/council-rooms/{room_id}/meetings/{meeting_id}/send-reminder - Send reminder"""
        # Create a meeting first
        meeting_time = (datetime.utcnow() + timedelta(days=1)).isoformat() + "Z"
        meeting_data = {
            "title": f"TEST_Reminder_{uuid.uuid4().hex[:8]}",
            "platform": "zoom",
            "scheduled_time": meeting_time,
            "duration_minutes": 60,
            "timezone": "UTC",
            "send_email_invites": False
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
            json=meeting_data,
            headers=self.headers
        )
        
        assert create_response.status_code == 200
        meeting_id = create_response.json()["id"]
        self.created_meeting_ids.append(meeting_id)
        
        # Send reminder
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/{meeting_id}/send-reminder",
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        assert "reminder" in data["message"].lower() or "sent" in data["message"].lower()
        
        print(f"PASS: Send manual reminder - {data['message']}")
    
    def test_update_meeting(self):
        """PATCH /api/council-rooms/{room_id}/meetings/{meeting_id} - Update meeting"""
        # Create a meeting first
        meeting_time = (datetime.utcnow() + timedelta(days=1)).isoformat() + "Z"
        meeting_data = {
            "title": f"TEST_Update_{uuid.uuid4().hex[:8]}",
            "platform": "zoom",
            "scheduled_time": meeting_time,
            "duration_minutes": 60,
            "timezone": "UTC",
            "send_email_invites": False
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
            json=meeting_data,
            headers=self.headers
        )
        
        assert create_response.status_code == 200
        meeting_id = create_response.json()["id"]
        self.created_meeting_ids.append(meeting_id)
        
        # Update meeting
        update_data = {
            "title": "Updated Meeting Title",
            "duration_minutes": 90,
            "platform": "google_meet",
            "meeting_link": "https://meet.google.com/updated-link"
        }
        
        response = requests.patch(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/{meeting_id}",
            json=update_data,
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        
        print(f"PASS: Update meeting - {data['message']}")
    
    def test_cancel_meeting(self):
        """DELETE /api/council-rooms/{room_id}/meetings/{meeting_id} - Cancel meeting"""
        # Create a meeting first
        meeting_time = (datetime.utcnow() + timedelta(days=1)).isoformat() + "Z"
        meeting_data = {
            "title": f"TEST_Cancel_{uuid.uuid4().hex[:8]}",
            "platform": "zoom",
            "scheduled_time": meeting_time,
            "duration_minutes": 60,
            "timezone": "UTC",
            "send_email_invites": False
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
            json=meeting_data,
            headers=self.headers
        )
        
        assert create_response.status_code == 200
        meeting_id = create_response.json()["id"]
        # Don't add to cleanup list since we're deleting it
        
        # Cancel meeting
        response = requests.delete(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/{meeting_id}",
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        assert "cancelled" in data["message"].lower()
        
        print(f"PASS: Cancel meeting - {data['message']}")
    
    def test_meeting_not_found(self):
        """Test 404 for non-existent meeting"""
        fake_meeting_id = str(uuid.uuid4())
        
        response = requests.patch(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/{fake_meeting_id}/rsvp",
            json={"status": "accepted"},
            headers=self.headers
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print(f"PASS: Meeting not found returns 404")
    
    def test_unauthorized_access(self):
        """Test 401 for unauthenticated requests"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/upcoming"
        )
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print(f"PASS: Unauthorized access returns 401")


class TestMeetingSchedulerEdgeCases:
    """Test edge cases and validation"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login and get auth token"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        
        if login_response.status_code != 200:
            pytest.skip(f"Login failed: {login_response.status_code}")
        
        self.token = login_response.json().get("token")
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        
        # Get a council room
        rooms_response = requests.get(f"{BASE_URL}/api/council-rooms", headers=self.headers)
        if rooms_response.status_code == 200:
            rooms = rooms_response.json().get("rooms", [])
            if rooms:
                self.room_id = rooms[0]["id"]
            else:
                self.room_id = TEST_ROOM_ID
        else:
            self.room_id = TEST_ROOM_ID
        
        self.created_meeting_ids = []
        yield
        
        # Cleanup
        for meeting_id in self.created_meeting_ids:
            try:
                requests.delete(
                    f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/{meeting_id}",
                    headers=self.headers
                )
            except:
                pass
    
    def test_schedule_meeting_with_all_platforms(self):
        """Test scheduling meetings with all supported platforms"""
        platforms = ["zoom", "google_meet", "microsoft_teams", "webex", "other", "in_person"]
        
        for platform in platforms:
            meeting_time = (datetime.utcnow() + timedelta(days=1, hours=platforms.index(platform))).isoformat() + "Z"
            meeting_data = {
                "title": f"TEST_Platform_{platform}_{uuid.uuid4().hex[:6]}",
                "platform": platform,
                "scheduled_time": meeting_time,
                "duration_minutes": 30,
                "timezone": "UTC",
                "send_email_invites": False
            }
            
            response = requests.post(
                f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
                json=meeting_data,
                headers=self.headers
            )
            
            assert response.status_code == 200, f"Failed for platform {platform}: {response.text}"
            self.created_meeting_ids.append(response.json()["id"])
        
        print(f"PASS: All {len(platforms)} platforms work correctly")
    
    def test_schedule_meeting_with_all_timezones(self):
        """Test scheduling with different timezones"""
        timezones = ["UTC", "America/New_York", "Europe/London", "Asia/Tokyo", "Australia/Sydney"]
        
        for tz in timezones:
            meeting_time = (datetime.utcnow() + timedelta(days=2, hours=timezones.index(tz))).isoformat() + "Z"
            meeting_data = {
                "title": f"TEST_TZ_{tz.replace('/', '_')}_{uuid.uuid4().hex[:6]}",
                "platform": "zoom",
                "scheduled_time": meeting_time,
                "duration_minutes": 30,
                "timezone": tz,
                "send_email_invites": False
            }
            
            response = requests.post(
                f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
                json=meeting_data,
                headers=self.headers
            )
            
            assert response.status_code == 200, f"Failed for timezone {tz}: {response.text}"
            self.created_meeting_ids.append(response.json()["id"])
        
        print(f"PASS: All {len(timezones)} timezones work correctly")
    
    def test_meeting_with_agenda_items(self):
        """Test meeting with multiple agenda items"""
        meeting_time = (datetime.utcnow() + timedelta(days=1)).isoformat() + "Z"
        meeting_data = {
            "title": f"TEST_Agenda_{uuid.uuid4().hex[:8]}",
            "platform": "zoom",
            "scheduled_time": meeting_time,
            "duration_minutes": 60,
            "timezone": "UTC",
            "agenda": [
                "Welcome and introductions",
                "Review of previous action items",
                "Main discussion topic",
                "Q&A session",
                "Next steps and closing"
            ],
            "send_email_invites": False
        }
        
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/{self.room_id}/meetings/schedule",
            json=meeting_data,
            headers=self.headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert len(data["agenda"]) == 5, "Should have 5 agenda items"
        
        self.created_meeting_ids.append(data["id"])
        print(f"PASS: Meeting with 5 agenda items created")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
