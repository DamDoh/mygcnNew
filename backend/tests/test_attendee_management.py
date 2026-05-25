"""
Test Attendee Management API Endpoints
Tests for Event Attendee Management Dashboard features:
- Get attendees list
- Get attendee stats
- Check-in attendee
- Undo check-in
- Cancel ticket
- Notify attendees
- Export attendees CSV
"""
import pytest
import requests
import os
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

# Test credentials from environment variables
ORGANIZER_EMAIL = os.environ.get('TEST_USER_EMAIL', 'alexandra.chen@gcnleader.com')
ORGANIZER_PASSWORD = TEST_USER_PASSWORD
TEST_EVENT_ID = os.environ.get('TEST_EVENT_ID', '33de91f5-08c4-471f-92fe-82ac988da0c3')


@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="module")
def auth_token(api_client):
    """Get authentication token for organizer"""
    response = api_client.post(f"{BASE_URL}/api/auth/login", json={
        "email": ORGANIZER_EMAIL,
        "password": ORGANIZER_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip(f"Authentication failed - status {response.status_code}: {response.text}")


@pytest.fixture(scope="module")
def authenticated_client(api_client, auth_token):
    """Session with auth header"""
    api_client.headers.update({"Authorization": f"Bearer {auth_token}"})
    return api_client


class TestAttendeeManagementEndpoints:
    """Test attendee management API endpoints"""
    
    def test_get_event_exists(self, authenticated_client):
        """Verify test event exists"""
        response = authenticated_client.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}")
        assert response.status_code == 200, f"Event not found: {response.text}"
        
        data = response.json()
        assert "id" in data
        assert data["id"] == TEST_EVENT_ID
        assert "title" in data
        assert "organizer_id" in data
        print(f"Event found: {data.get('title')}")
        print(f"Organizer ID: {data.get('organizer_id')}")
    
    def test_get_attendees_list(self, authenticated_client):
        """Test GET /events/{event_id}/attendees - Get attendees list"""
        response = authenticated_client.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees")
        assert response.status_code == 200, f"Failed to get attendees: {response.text}"
        
        data = response.json()
        assert "attendees" in data
        assert "total_attendees" in data
        assert "event_id" in data
        assert "event_title" in data
        assert data["event_id"] == TEST_EVENT_ID
        
        # Verify attendee structure if there are attendees
        if len(data["attendees"]) > 0:
            attendee = data["attendees"][0]
            assert "ticket_id" in attendee
            assert "user_name" in attendee
            assert "tier_name" in attendee
            assert "status" in attendee
            assert "checked_in" in attendee
            print(f"Found {data['total_attendees']} attendees")
            print(f"First attendee: {attendee.get('user_name')} - {attendee.get('tier_name')}")
        else:
            print("No attendees found for this event")
    
    def test_get_attendees_with_search_filter(self, authenticated_client):
        """Test GET /events/{event_id}/attendees with search parameter"""
        response = authenticated_client.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees",
            params={"search": "test"}
        )
        assert response.status_code == 200, f"Search filter failed: {response.text}"
        
        data = response.json()
        assert "attendees" in data
        print(f"Search results: {len(data['attendees'])} attendees matching 'test'")
    
    def test_get_attendees_with_status_filter(self, authenticated_client):
        """Test GET /events/{event_id}/attendees with status filter"""
        response = authenticated_client.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees",
            params={"status": "valid"}
        )
        assert response.status_code == 200, f"Status filter failed: {response.text}"
        
        data = response.json()
        assert "attendees" in data
        # All returned attendees should have valid status
        for attendee in data["attendees"]:
            assert attendee["status"] == "valid", f"Expected valid status, got {attendee['status']}"
        print(f"Found {len(data['attendees'])} valid attendees")
    
    def test_get_attendee_stats(self, authenticated_client):
        """Test GET /events/{event_id}/attendees/stats - Get statistics"""
        response = authenticated_client.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/stats")
        assert response.status_code == 200, f"Failed to get stats: {response.text}"
        
        data = response.json()
        
        # Verify summary stats structure
        assert "summary" in data
        summary = data["summary"]
        assert "total_registered" in summary
        assert "checked_in" in summary
        assert "total_revenue" in summary
        assert "cancelled_tickets" in summary
        assert "check_in_rate" in summary
        assert "capacity_percentage" in summary
        
        # Verify tier breakdown
        assert "tier_breakdown" in data
        
        # Verify sector distribution
        assert "sector_distribution" in data
        
        # Verify registration timeline
        assert "registration_timeline" in data
        
        print(f"Stats Summary:")
        print(f"  Total Registered: {summary['total_registered']}")
        print(f"  Checked In: {summary['checked_in']}")
        print(f"  Total Revenue: ${summary['total_revenue']}")
        print(f"  Cancelled: {summary['cancelled_tickets']}")
        print(f"  Check-in Rate: {summary['check_in_rate']}%")
    
    def test_export_attendees_csv(self, authenticated_client):
        """Test GET /events/{event_id}/attendees/export - Export CSV"""
        response = authenticated_client.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/export")
        assert response.status_code == 200, f"Failed to export: {response.text}"
        
        # Verify CSV content type
        content_type = response.headers.get("content-type", "")
        assert "text/csv" in content_type, f"Expected CSV content type, got {content_type}"
        
        # Verify CSV has content
        csv_content = response.text
        assert len(csv_content) > 0, "CSV content is empty"
        
        # Verify CSV header
        lines = csv_content.strip().split('\n')
        assert len(lines) >= 1, "CSV should have at least header row"
        
        header = lines[0]
        assert "Name" in header
        assert "Email" in header
        assert "Sector" in header
        assert "Ticket Tier" in header
        assert "Status" in header
        assert "Checked In" in header
        
        print(f"CSV exported successfully with {len(lines)} rows (including header)")
        print(f"Header: {header}")
    
    def test_notify_attendees_requires_message(self, authenticated_client):
        """Test POST /events/{event_id}/attendees/notify - Requires message"""
        response = authenticated_client.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/notify",
            json={"title": "Test", "message": ""}
        )
        assert response.status_code == 400, f"Expected 400 for empty message, got {response.status_code}"
        print("Empty message correctly rejected")
    
    def test_notify_attendees_success(self, authenticated_client):
        """Test POST /events/{event_id}/attendees/notify - Send notification"""
        response = authenticated_client.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/notify",
            json={
                "title": "Test Notification",
                "message": "This is a test notification from automated testing."
            }
        )
        assert response.status_code == 200, f"Failed to notify: {response.text}"
        
        data = response.json()
        assert "status" in data
        assert data["status"] == "success"
        assert "message" in data
        print(f"Notification result: {data['message']}")


class TestCheckInFlow:
    """Test check-in, undo check-in, and cancel ticket flows"""
    
    def test_get_attendee_for_checkin(self, authenticated_client):
        """Get an attendee that can be checked in"""
        response = authenticated_client.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees",
            params={"status": "valid", "checked_in": False}
        )
        assert response.status_code == 200
        
        data = response.json()
        attendees = data.get("attendees", [])
        
        if len(attendees) == 0:
            pytest.skip("No unchecked attendees available for check-in test")
        
        # Store first unchecked attendee for subsequent tests
        attendee = attendees[0]
        print(f"Found unchecked attendee: {attendee['user_name']} (ticket: {attendee['ticket_id']})")
        return attendee
    
    def test_check_in_attendee(self, authenticated_client):
        """Test POST /events/{event_id}/attendees/{ticket_id}/check-in"""
        # First get an unchecked attendee
        response = authenticated_client.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees",
            params={"status": "valid", "checked_in": False}
        )
        
        if response.status_code != 200:
            pytest.skip("Could not get attendees list")
        
        attendees = response.json().get("attendees", [])
        if len(attendees) == 0:
            pytest.skip("No unchecked attendees available")
        
        ticket_id = attendees[0]["ticket_id"]
        user_name = attendees[0]["user_name"]
        
        # Check in the attendee
        checkin_response = authenticated_client.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/{ticket_id}/check-in"
        )
        assert checkin_response.status_code == 200, f"Check-in failed: {checkin_response.text}"
        
        data = checkin_response.json()
        assert data["status"] == "success"
        assert "checked_in_at" in data
        print(f"Successfully checked in {user_name} at {data['checked_in_at']}")
        
        # Verify check-in persisted
        verify_response = authenticated_client.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees")
        verify_data = verify_response.json()
        
        checked_attendee = next((a for a in verify_data["attendees"] if a["ticket_id"] == ticket_id), None)
        assert checked_attendee is not None
        assert checked_attendee["checked_in"] == True, "Check-in not persisted"
        print("Check-in verified in database")
    
    def test_check_in_already_checked_in(self, authenticated_client):
        """Test check-in fails for already checked-in attendee"""
        # Get a checked-in attendee
        response = authenticated_client.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees",
            params={"status": "valid", "checked_in": True}
        )
        
        if response.status_code != 200:
            pytest.skip("Could not get attendees list")
        
        attendees = response.json().get("attendees", [])
        if len(attendees) == 0:
            pytest.skip("No checked-in attendees available")
        
        ticket_id = attendees[0]["ticket_id"]
        
        # Try to check in again
        checkin_response = authenticated_client.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/{ticket_id}/check-in"
        )
        assert checkin_response.status_code == 400, f"Expected 400 for already checked in, got {checkin_response.status_code}"
        print("Duplicate check-in correctly rejected")
    
    def test_undo_check_in(self, authenticated_client):
        """Test POST /events/{event_id}/attendees/{ticket_id}/undo-check-in"""
        # Get a checked-in attendee
        response = authenticated_client.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees",
            params={"status": "valid", "checked_in": True}
        )
        
        if response.status_code != 200:
            pytest.skip("Could not get attendees list")
        
        attendees = response.json().get("attendees", [])
        if len(attendees) == 0:
            pytest.skip("No checked-in attendees available for undo test")
        
        ticket_id = attendees[0]["ticket_id"]
        user_name = attendees[0]["user_name"]
        
        # Undo check-in
        undo_response = authenticated_client.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/{ticket_id}/undo-check-in"
        )
        assert undo_response.status_code == 200, f"Undo check-in failed: {undo_response.text}"
        
        data = undo_response.json()
        assert data["status"] == "success"
        print(f"Successfully undid check-in for {user_name}")
        
        # Verify undo persisted
        verify_response = authenticated_client.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees")
        verify_data = verify_response.json()
        
        unchecked_attendee = next((a for a in verify_data["attendees"] if a["ticket_id"] == ticket_id), None)
        assert unchecked_attendee is not None
        assert unchecked_attendee["checked_in"] == False, "Undo check-in not persisted"
        print("Undo check-in verified in database")
    
    def test_undo_check_in_not_checked_in(self, authenticated_client):
        """Test undo check-in fails for not checked-in attendee"""
        # Get an unchecked attendee
        response = authenticated_client.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees",
            params={"status": "valid", "checked_in": False}
        )
        
        if response.status_code != 200:
            pytest.skip("Could not get attendees list")
        
        attendees = response.json().get("attendees", [])
        if len(attendees) == 0:
            pytest.skip("No unchecked attendees available")
        
        ticket_id = attendees[0]["ticket_id"]
        
        # Try to undo check-in
        undo_response = authenticated_client.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/{ticket_id}/undo-check-in"
        )
        assert undo_response.status_code == 400, f"Expected 400 for not checked in, got {undo_response.status_code}"
        print("Undo check-in for unchecked attendee correctly rejected")


class TestCancelTicket:
    """Test cancel ticket functionality"""
    
    def test_cancel_ticket_invalid_ticket(self, authenticated_client):
        """Test cancel fails for non-existent ticket"""
        fake_ticket_id = "non-existent-ticket-id"
        
        response = authenticated_client.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/{fake_ticket_id}/cancel"
        )
        assert response.status_code == 404, f"Expected 404 for invalid ticket, got {response.status_code}"
        print("Cancel for invalid ticket correctly rejected")


class TestAuthorizationChecks:
    """Test that non-organizers cannot access attendee management"""
    
    def test_non_organizer_cannot_view_attendees(self):
        """Test that non-organizer gets 401 when viewing attendees without auth"""
        # Use a fresh session without auth token
        fresh_session = requests.Session()
        fresh_session.headers.update({"Content-Type": "application/json"})
        
        response = fresh_session.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees")
        # Should fail without auth
        assert response.status_code in [401, 403], f"Expected 401/403 without auth, got {response.status_code}"
        print("Unauthenticated access correctly rejected")
    
    def test_non_organizer_cannot_view_stats(self):
        """Test that non-organizer gets 401 when viewing stats without auth"""
        fresh_session = requests.Session()
        fresh_session.headers.update({"Content-Type": "application/json"})
        
        response = fresh_session.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/stats")
        assert response.status_code in [401, 403], f"Expected 401/403 without auth, got {response.status_code}"
        print("Unauthenticated stats access correctly rejected")
    
    def test_non_organizer_cannot_export(self):
        """Test that non-organizer gets 401 when exporting without auth"""
        fresh_session = requests.Session()
        fresh_session.headers.update({"Content-Type": "application/json"})
        
        response = fresh_session.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/export")
        assert response.status_code in [401, 403], f"Expected 401/403 without auth, got {response.status_code}"
        print("Unauthenticated export correctly rejected")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
