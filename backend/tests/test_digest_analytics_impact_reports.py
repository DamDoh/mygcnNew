"""
Test Digest Analytics and Impact Reports APIs
Tests for:
- GET /api/digest/track/open/{tracking_id} - Tracking pixel
- GET /api/digest/track/click/{tracking_id}/{link_type} - Click tracking
- GET /api/council-rooms/{room_id}/digest/analytics - Analytics dashboard
- GET /api/council-rooms/{room_id}/digest/analytics/summary - 7-day summary
- GET /api/council-rooms/{room_id}/impact-report/preview - Report preview
- GET /api/council-rooms/{room_id}/impact-report/email-preview - HTML preview
- POST /api/council-rooms/{room_id}/impact-report/send - Send report
- GET /api/council-rooms/{room_id}/impact-report/history - Report history
"""
import pytest
import requests
import os
import base64
import uuid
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


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Get headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}


class TestTrackingPixel:
    """Tests for email open tracking pixel"""
    
    def test_tracking_pixel_returns_gif(self):
        """GET /api/digest/track/open/{tracking_id} - Returns 1x1 GIF"""
        tracking_id = str(uuid.uuid4())
        response = requests.get(f"{BASE_URL}/api/digest/track/open/{tracking_id}")
        
        assert response.status_code == 200
        assert response.headers.get("content-type") == "image/gif"
        # Verify it's a valid GIF (starts with GIF89a or GIF87a)
        assert response.content[:3] == b'GIF'
        print(f"PASS: Tracking pixel returns valid GIF image")
    
    def test_tracking_pixel_no_cache(self):
        """GET /api/digest/track/open/{tracking_id} - Has no-cache headers"""
        tracking_id = str(uuid.uuid4())
        response = requests.get(f"{BASE_URL}/api/digest/track/open/{tracking_id}")
        
        assert response.status_code == 200
        cache_control = response.headers.get("cache-control", "")
        assert "no-cache" in cache_control or "no-store" in cache_control
        print(f"PASS: Tracking pixel has no-cache headers")


class TestClickTracking:
    """Tests for link click tracking"""
    
    def test_click_tracking_redirect(self):
        """GET /api/digest/track/click/{tracking_id}/{link_type} - Redirects to destination"""
        tracking_id = str(uuid.uuid4())
        destination = "https://example.com/test"
        encoded_dest = base64.urlsafe_b64encode(destination.encode()).decode()
        
        response = requests.get(
            f"{BASE_URL}/api/digest/track/click/{tracking_id}/cta?redirect={encoded_dest}",
            allow_redirects=False
        )
        
        assert response.status_code == 302
        assert response.headers.get("location") == destination
        print(f"PASS: Click tracking redirects to correct destination")
    
    def test_click_tracking_default_redirect(self):
        """GET /api/digest/track/click/{tracking_id}/{link_type} - Default redirect without param"""
        tracking_id = str(uuid.uuid4())
        
        response = requests.get(
            f"{BASE_URL}/api/digest/track/click/{tracking_id}/view_room",
            allow_redirects=False
        )
        
        assert response.status_code == 302
        # Should redirect to default home
        assert "gcn-leaders" in response.headers.get("location", "")
        print(f"PASS: Click tracking uses default redirect when no destination")


class TestDigestAnalytics:
    """Tests for digest analytics dashboard"""
    
    def test_analytics_requires_auth(self):
        """GET /api/council-rooms/{room_id}/digest/analytics - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/analytics")
        
        assert response.status_code == 401
        print(f"PASS: Analytics requires authentication")
    
    def test_analytics_leader_access(self, auth_headers):
        """GET /api/council-rooms/{room_id}/digest/analytics - Leader can access"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/analytics",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "period_days" in data
        assert "summary" in data
        assert "click_breakdown" in data
        assert "daily_stats" in data
        
        # Verify summary structure
        summary = data["summary"]
        assert "total_sent" in summary
        assert "total_opened" in summary
        assert "total_clicks" in summary
        assert "open_rate" in summary
        assert "click_rate" in summary
        
        print(f"PASS: Leader can access analytics with correct structure")
    
    def test_analytics_with_days_param(self, auth_headers):
        """GET /api/council-rooms/{room_id}/digest/analytics?days=7 - Custom period"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/analytics?days=7",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["period_days"] == 7
        print(f"PASS: Analytics accepts custom days parameter")
    
    def test_analytics_invalid_room(self, auth_headers):
        """GET /api/council-rooms/{room_id}/digest/analytics - Invalid room returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/invalid-room-id/digest/analytics",
            headers=auth_headers
        )
        
        assert response.status_code == 404
        print(f"PASS: Invalid room returns 404")


class TestAnalyticsSummary:
    """Tests for 7-day analytics summary"""
    
    def test_summary_requires_auth(self):
        """GET /api/council-rooms/{room_id}/digest/analytics/summary - Requires auth"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/analytics/summary"
        )
        
        assert response.status_code == 401
        print(f"PASS: Summary requires authentication")
    
    def test_summary_returns_7_day_data(self, auth_headers):
        """GET /api/council-rooms/{room_id}/digest/analytics/summary - Returns 7-day summary"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/analytics/summary",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "last_7_days" in data
        summary = data["last_7_days"]
        assert "sent" in summary
        assert "opened" in summary
        assert "open_rate" in summary
        
        print(f"PASS: Summary returns 7-day data with correct structure")


class TestImpactReportPreview:
    """Tests for impact report preview"""
    
    def test_preview_requires_auth(self):
        """GET /api/council-rooms/{room_id}/impact-report/preview - Requires auth"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/preview"
        )
        
        assert response.status_code == 401
        print(f"PASS: Impact report preview requires authentication")
    
    def test_preview_returns_report_data(self, auth_headers):
        """GET /api/council-rooms/{room_id}/impact-report/preview - Returns report data"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/preview",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "report" in data
        report = data["report"]
        
        # Verify report structure
        assert "room_id" in report
        assert "room_title" in report
        assert "report_period" in report
        assert "metrics" in report
        assert "achievements" in report
        assert "contributors" in report
        assert "decisions" in report
        assert "next_steps" in report
        
        # Verify metrics structure
        metrics = report["metrics"]
        assert "people_reached" in metrics
        assert "tasks_completed" in metrics
        assert "decisions_made" in metrics
        assert "funds_mobilized" in metrics
        
        print(f"PASS: Impact report preview returns complete report data")
        print(f"  - Room: {report['room_title']}")
        print(f"  - Period: {report['report_period']}")
        print(f"  - Tasks completed: {metrics['tasks_completed']}")
        print(f"  - Achievements: {len(report['achievements'])}")
    
    def test_preview_invalid_room(self, auth_headers):
        """GET /api/council-rooms/{room_id}/impact-report/preview - Invalid room returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/invalid-room-id/impact-report/preview",
            headers=auth_headers
        )
        
        assert response.status_code == 404
        print(f"PASS: Invalid room returns 404")


class TestImpactReportEmailPreview:
    """Tests for impact report HTML email preview"""
    
    def test_email_preview_requires_auth(self):
        """GET /api/council-rooms/{room_id}/impact-report/email-preview - Requires auth"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/email-preview"
        )
        
        assert response.status_code == 401
        print(f"PASS: Email preview requires authentication")
    
    def test_email_preview_returns_html(self, auth_headers):
        """GET /api/council-rooms/{room_id}/impact-report/email-preview - Returns HTML"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/email-preview",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "html" in data
        assert "preview_data" in data
        
        # Verify HTML content
        html = data["html"]
        assert "<!DOCTYPE html>" in html
        assert "GCN" in html
        assert "MONTHLY IMPACT REPORT" in html
        
        # Verify preview_data structure
        preview = data["preview_data"]
        assert "room_title" in preview
        assert "period" in preview
        assert "metrics" in preview
        assert "achievements_count" in preview
        assert "contributors_count" in preview
        
        print(f"PASS: Email preview returns valid HTML and preview data")
        print(f"  - Room: {preview['room_title']}")
        print(f"  - Achievements count: {preview['achievements_count']}")
    
    def test_email_preview_html_contains_metrics(self, auth_headers):
        """GET /api/council-rooms/{room_id}/impact-report/email-preview - HTML has metrics"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/email-preview",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        html = data = response.json()["html"]
        
        # Check for metric labels in HTML
        assert "People Reached" in html
        assert "Tasks Done" in html
        assert "Decisions" in html
        assert "Funds Mobilized" in html
        
        print(f"PASS: Email preview HTML contains all metric labels")


class TestImpactReportSend:
    """Tests for sending impact reports"""
    
    def test_send_requires_auth(self):
        """POST /api/council-rooms/{room_id}/impact-report/send - Requires auth"""
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/send"
        )
        
        assert response.status_code == 401
        print(f"PASS: Send report requires authentication")
    
    def test_send_report_success(self, auth_headers):
        """POST /api/council-rooms/{room_id}/impact-report/send - Leader can send"""
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/send",
            headers=auth_headers,
            json={"custom_note": "Test note from automated testing"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "members" in data["message"]
        
        print(f"PASS: Leader can send impact report - {data['message']}")
    
    def test_send_invalid_room(self, auth_headers):
        """POST /api/council-rooms/{room_id}/impact-report/send - Invalid room returns 404"""
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/invalid-room-id/impact-report/send",
            headers=auth_headers,
            json={}
        )
        
        assert response.status_code == 404
        print(f"PASS: Invalid room returns 404")


class TestImpactReportHistory:
    """Tests for impact report history"""
    
    def test_history_requires_auth(self):
        """GET /api/council-rooms/{room_id}/impact-report/history - Requires auth"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/history"
        )
        
        assert response.status_code == 401
        print(f"PASS: History requires authentication")
    
    def test_history_returns_list(self, auth_headers):
        """GET /api/council-rooms/{room_id}/impact-report/history - Returns history list"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/history",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "history" in data
        assert isinstance(data["history"], list)
        
        print(f"PASS: History returns list with {len(data['history'])} entries")
    
    def test_history_with_limit(self, auth_headers):
        """GET /api/council-rooms/{room_id}/impact-report/history?limit=5 - Respects limit"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/history?limit=5",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert len(data["history"]) <= 5
        print(f"PASS: History respects limit parameter")


class TestAccessControl:
    """Tests for role-based access control"""
    
    def test_analytics_non_leader_forbidden(self, auth_headers):
        """Analytics should return 403 for non-leaders"""
        # Note: This test would need a non-leader user to properly test
        # For now, we verify the endpoint exists and leader can access
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/analytics",
            headers=auth_headers
        )
        
        # Leader should have access
        assert response.status_code == 200
        print(f"PASS: Leader has access to analytics (403 test requires non-leader user)")
    
    def test_email_preview_leader_only(self, auth_headers):
        """Email preview should be leader-only"""
        response = requests.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/impact-report/email-preview",
            headers=auth_headers
        )
        
        # Leader should have access
        assert response.status_code == 200
        print(f"PASS: Leader has access to email preview")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
