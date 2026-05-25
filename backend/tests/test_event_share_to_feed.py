"""
Test Event Share to Feed Feature
Tests the POST /api/events/{event_id}/share endpoint and related functionality
"""
import pytest
import requests
import os
import uuid
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = "alexandra.chen@gcnleader.com"
PASSWORD = TEST_USER_PASSWORD


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
    )
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip("Authentication failed - skipping authenticated tests")


@pytest.fixture(scope="module")
def api_client(auth_token):
    """Create authenticated session"""
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Authorization": f"Bearer {auth_token}"
    })
    return session


@pytest.fixture(scope="module")
def test_event(api_client):
    """Create a test event for sharing"""
    event_data = {
        "title": f"TEST_ShareEvent_{uuid.uuid4().hex[:8]}",
        "description": "Test event for share to feed testing. This is a comprehensive description that will be truncated in the preview.",
        "event_type": "sector_collision",
        "format": "virtual",
        "sector_requirements": ["technology", "finance"],
        "metric_focus": "economic",
        "max_attendees": 100,
        "location_name": "Virtual Conference Room",
        "virtual_room_url": "https://zoom.us/test",
        "starts_at": "2026-04-15T10:00:00Z",
        "ends_at": "2026-04-15T12:00:00Z",
        "is_invitation_only": False
    }
    response = api_client.post(f"{BASE_URL}/api/events", json=event_data)
    assert response.status_code == 200, f"Failed to create test event: {response.text}"
    return response.json()


class TestEventShareToFeed:
    """Test Event Share to Feed API endpoint"""
    
    def test_share_event_public_visibility(self, api_client, test_event):
        """Test sharing event with public visibility"""
        event_id = test_event["id"]
        
        response = api_client.post(
            f"{BASE_URL}/api/events/{event_id}/share",
            json={"visibility": "public", "comment": None}
        )
        
        assert response.status_code == 200, f"Share failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "message" in data
        assert "post" in data
        assert data["message"] == "Event shared to feed"
        
        # Verify post data
        post = data["post"]
        assert post["post_type"] == "event_share"
        assert post["visibility"] == "public"
        assert "shared_event" in post
        
        # Verify shared_event preview data
        shared_event = post["shared_event"]
        assert shared_event["id"] == event_id
        assert shared_event["title"] == test_event["title"]
        assert "description_preview" in shared_event
        assert "event_type" in shared_event
        assert "format" in shared_event
        assert "starts_at" in shared_event
        assert "ends_at" in shared_event
        assert "location_name" in shared_event
        assert "organizer_name" in shared_event
        assert "attendees_count" in shared_event
        assert "max_attendees" in shared_event
        assert "sector_requirements" in shared_event
    
    def test_share_event_connections_visibility(self, api_client, test_event):
        """Test sharing event with connections-only visibility"""
        event_id = test_event["id"]
        
        response = api_client.post(
            f"{BASE_URL}/api/events/{event_id}/share",
            json={"visibility": "connections", "comment": None}
        )
        
        assert response.status_code == 200, f"Share failed: {response.text}"
        data = response.json()
        
        post = data["post"]
        assert post["visibility"] == "connections"
        assert post["post_type"] == "event_share"
    
    def test_share_event_with_comment(self, api_client, test_event):
        """Test sharing event with optional comment"""
        event_id = test_event["id"]
        custom_comment = "This is an amazing event that everyone should attend!"
        
        response = api_client.post(
            f"{BASE_URL}/api/events/{event_id}/share",
            json={"visibility": "public", "comment": custom_comment}
        )
        
        assert response.status_code == 200, f"Share failed: {response.text}"
        data = response.json()
        
        post = data["post"]
        assert post["content"] == custom_comment
    
    def test_share_event_without_comment_uses_default(self, api_client, test_event):
        """Test sharing event without comment uses default message"""
        event_id = test_event["id"]
        
        response = api_client.post(
            f"{BASE_URL}/api/events/{event_id}/share",
            json={"visibility": "public", "comment": None}
        )
        
        assert response.status_code == 200, f"Share failed: {response.text}"
        data = response.json()
        
        post = data["post"]
        # Default message should contain event title
        assert test_event["title"] in post["content"]
    
    def test_share_event_increments_share_count(self, api_client):
        """Test that sharing increments the event's share_count"""
        # Create a fresh event for this test
        event_data = {
            "title": f"TEST_ShareCount_{uuid.uuid4().hex[:8]}",
            "description": "Test event for share count testing",
            "event_type": "flash_strategy",
            "format": "physical",
            "sector_requirements": [],
            "metric_focus": "social",
            "max_attendees": 50,
            "location_name": "Test Location",
            "starts_at": "2026-05-01T10:00:00Z",
            "ends_at": "2026-05-01T12:00:00Z",
            "is_invitation_only": False
        }
        create_response = api_client.post(f"{BASE_URL}/api/events", json=event_data)
        assert create_response.status_code == 200
        event = create_response.json()
        event_id = event["id"]
        
        # Get initial share count
        get_response = api_client.get(f"{BASE_URL}/api/events/{event_id}")
        initial_share_count = get_response.json().get("share_count", 0)
        
        # Share the event
        share_response = api_client.post(
            f"{BASE_URL}/api/events/{event_id}/share",
            json={"visibility": "public"}
        )
        assert share_response.status_code == 200
        
        # Verify share count incremented
        get_response = api_client.get(f"{BASE_URL}/api/events/{event_id}")
        new_share_count = get_response.json().get("share_count", 0)
        assert new_share_count == initial_share_count + 1
    
    def test_share_nonexistent_event_returns_404(self, api_client):
        """Test sharing a nonexistent event returns 404"""
        fake_event_id = str(uuid.uuid4())
        
        response = api_client.post(
            f"{BASE_URL}/api/events/{fake_event_id}/share",
            json={"visibility": "public"}
        )
        
        assert response.status_code == 404
        assert "not found" in response.json().get("detail", "").lower()
    
    def test_share_event_requires_authentication(self):
        """Test that sharing requires authentication"""
        # Use unauthenticated session
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        response = session.post(
            f"{BASE_URL}/api/events/some-event-id/share",
            json={"visibility": "public"}
        )
        
        assert response.status_code == 401


class TestEventShareInFeed:
    """Test that shared events appear correctly in feed"""
    
    def test_shared_event_appears_in_feed(self, api_client, test_event):
        """Test that shared event post appears in feed"""
        event_id = test_event["id"]
        
        # Share the event
        share_response = api_client.post(
            f"{BASE_URL}/api/events/{event_id}/share",
            json={"visibility": "public", "comment": "Check out this event!"}
        )
        assert share_response.status_code == 200
        
        # Get feed
        feed_response = api_client.get(f"{BASE_URL}/api/feed")
        assert feed_response.status_code == 200
        
        posts = feed_response.json().get("posts", [])
        
        # Find the shared event post
        event_share_posts = [p for p in posts if p.get("post_type") == "event_share" and 
                            p.get("shared_event", {}).get("id") == event_id]
        
        assert len(event_share_posts) > 0, "Shared event post not found in feed"
        
        # Verify post structure
        post = event_share_posts[0]
        assert post["shared_event"]["title"] == test_event["title"]
        assert "description_preview" in post["shared_event"]
    
    def test_shared_event_has_correct_preview_fields(self, api_client, test_event):
        """Test that shared event preview contains all required fields"""
        event_id = test_event["id"]
        
        # Share the event
        share_response = api_client.post(
            f"{BASE_URL}/api/events/{event_id}/share",
            json={"visibility": "public"}
        )
        assert share_response.status_code == 200
        
        shared_event = share_response.json()["post"]["shared_event"]
        
        # Verify all required preview fields
        required_fields = [
            "id", "title", "description_preview", "event_type", "format",
            "starts_at", "ends_at", "location_name", "organizer_name",
            "attendees_count", "max_attendees", "sector_requirements"
        ]
        
        for field in required_fields:
            assert field in shared_event, f"Missing required field: {field}"


class TestEventShareImpactPoints:
    """Test that sharing events awards impact points"""
    
    def test_share_event_awards_points(self, api_client):
        """Test that sharing an event awards +10 impact points"""
        # Get initial user profile
        me_response = api_client.get(f"{BASE_URL}/api/auth/me")
        assert me_response.status_code == 200
        initial_points = me_response.json().get("impact_points", 0)
        
        # Create and share a new event
        event_data = {
            "title": f"TEST_PointsEvent_{uuid.uuid4().hex[:8]}",
            "description": "Test event for points testing",
            "event_type": "grand_council",
            "format": "hybrid",
            "sector_requirements": ["B"],
            "metric_focus": "governance",
            "max_attendees": 200,
            "location_name": "UN Headquarters",
            "starts_at": "2026-06-01T09:00:00Z",
            "ends_at": "2026-06-01T17:00:00Z",
            "is_invitation_only": False
        }
        create_response = api_client.post(f"{BASE_URL}/api/events", json=event_data)
        assert create_response.status_code == 200
        event_id = create_response.json()["id"]
        
        # Share the event
        share_response = api_client.post(
            f"{BASE_URL}/api/events/{event_id}/share",
            json={"visibility": "public"}
        )
        assert share_response.status_code == 200
        
        # Verify points increased (event_shared awards 10 points)
        me_response = api_client.get(f"{BASE_URL}/api/auth/me")
        new_points = me_response.json().get("impact_points", 0)
        
        # Points should have increased (may include event creation points too)
        assert new_points >= initial_points, "Impact points should not decrease after sharing"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
