"""
Test Email Preview Endpoint for Council Room Digests
Tests GET /api/council-rooms/{room_id}/digest/email-preview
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
    pytest.skip(f"Authentication failed: {response.status_code} - {response.text}")


@pytest.fixture
def auth_headers(auth_token):
    """Headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}


class TestEmailPreviewEndpoint:
    """Tests for GET /api/council-rooms/{room_id}/digest/email-preview"""
    
    def test_email_preview_returns_html_and_preview_data(self, auth_headers):
        """Email preview endpoint returns HTML content and preview_data"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/email-preview",
            headers=auth_headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify HTML content is present
        assert "html" in data, "Response should contain 'html' field"
        assert isinstance(data["html"], str), "HTML should be a string"
        assert len(data["html"]) > 0, "HTML should not be empty"
        assert "<!DOCTYPE html>" in data["html"], "HTML should be valid HTML document"
        
        # Verify preview_data is present
        assert "preview_data" in data, "Response should contain 'preview_data' field"
        preview_data = data["preview_data"]
        
        # Verify preview_data structure
        assert "room_title" in preview_data, "preview_data should contain room_title"
        assert "period" in preview_data, "preview_data should contain period"
        assert "stats" in preview_data, "preview_data should contain stats"
        assert "highlights_count" in preview_data, "preview_data should contain highlights_count"
        assert "meetings_count" in preview_data, "preview_data should contain meetings_count"
        
        print(f"✓ Email preview returned HTML ({len(data['html'])} chars) and preview_data")
    
    def test_email_preview_contains_gcn_header(self, auth_headers):
        """Email preview HTML contains GCN header"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/email-preview",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        html = response.json()["html"]
        
        # Check for GCN branding
        assert "GCN" in html, "HTML should contain GCN branding"
        assert "Global Council of Nations" in html, "HTML should contain full GCN name"
        
        print("✓ Email preview contains GCN header")
    
    def test_email_preview_contains_stats_grid(self, auth_headers):
        """Email preview HTML contains stats grid (messages, tasks, decisions, resources)"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/email-preview",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        html = response.json()["html"]
        
        # Check for stats labels
        assert "Messages" in html, "HTML should contain Messages stat"
        assert "Tasks Done" in html, "HTML should contain Tasks Done stat"
        assert "Decisions" in html, "HTML should contain Decisions stat"
        assert "Resources" in html, "HTML should contain Resources stat"
        
        print("✓ Email preview contains stats grid")
    
    def test_email_preview_stats_structure(self, auth_headers):
        """Email preview stats contain expected fields"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/email-preview",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        stats = response.json()["preview_data"]["stats"]
        
        # Verify stats structure
        assert "messages" in stats, "stats should contain messages"
        assert "tasks_completed" in stats, "stats should contain tasks_completed"
        assert "decisions" in stats, "stats should contain decisions"
        assert "resources" in stats, "stats should contain resources"
        
        # Verify stats are integers
        assert isinstance(stats["messages"], int), "messages should be int"
        assert isinstance(stats["tasks_completed"], int), "tasks_completed should be int"
        assert isinstance(stats["decisions"], int), "decisions should be int"
        assert isinstance(stats["resources"], int), "resources should be int"
        
        print(f"✓ Stats structure valid: {stats}")
    
    def test_email_preview_period_format(self, auth_headers):
        """Email preview period is in expected format"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/email-preview",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        period = response.json()["preview_data"]["period"]
        
        # Period should be in format "Mon DD - Mon DD, YYYY"
        assert " - " in period, "Period should contain date range separator"
        assert len(period) > 10, "Period should be a reasonable length"
        
        print(f"✓ Period format valid: {period}")
    
    def test_email_preview_highlights_and_meetings_counts(self, auth_headers):
        """Email preview contains highlights_count and meetings_count"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/email-preview",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        preview_data = response.json()["preview_data"]
        
        # Verify counts are integers
        assert isinstance(preview_data["highlights_count"], int), "highlights_count should be int"
        assert isinstance(preview_data["meetings_count"], int), "meetings_count should be int"
        assert preview_data["highlights_count"] >= 0, "highlights_count should be non-negative"
        assert preview_data["meetings_count"] >= 0, "meetings_count should be non-negative"
        
        print(f"✓ Highlights: {preview_data['highlights_count']}, Meetings: {preview_data['meetings_count']}")
    
    def test_email_preview_contains_cta_button(self, auth_headers):
        """Email preview HTML contains CTA button to open council room"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/email-preview",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        html = response.json()["html"]
        
        # Check for CTA button
        assert "Open Council Room" in html, "HTML should contain CTA button text"
        assert TEST_ROOM_ID in html, "HTML should contain room ID in URL"
        
        print("✓ Email preview contains CTA button")
    
    def test_email_preview_unauthorized_without_token(self):
        """Email preview returns 401 without auth token"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/email-preview"
        )
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✓ Unauthorized request returns 401")
    
    def test_email_preview_invalid_room_returns_404(self, auth_headers):
        """Email preview returns 404 for non-existent room"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/invalid-room-id-12345/digest/email-preview",
            headers=auth_headers
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Invalid room returns 404")


class TestEmailPreviewAccessControl:
    """Tests for email preview access control (leaders/facilitators only)"""
    
    def test_leader_can_access_email_preview(self, auth_headers):
        """Leader can access email preview"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/email-preview",
            headers=auth_headers
        )
        
        assert response.status_code == 200, f"Leader should have access, got {response.status_code}"
        print("✓ Leader can access email preview")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
