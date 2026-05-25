"""
GCN Pre-Deployment Comprehensive API Tests
Tests all critical endpoints before production deployment
"""
import pytest
import requests
import os
import json
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = os.environ.get("TEST_USER_EMAIL", "alexandra.chen@gcnleader.com")
TEST_PASSWORD = TEST_USER_PASSWORD
COUNCIL_ROOM_ID = "269f76c2-9cb9-4410-a2b2-ab7f9dee1c4f"


class TestHealthAndAuth:
    """Health check and authentication tests"""
    
    def test_health_endpoint(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        print(f"✓ Health check passed - Version: {data['version']}")
    
    def test_login_success(self):
        """Test successful login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == TEST_EMAIL
        print(f"✓ Login successful for {TEST_EMAIL}")
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "invalid@test.com",
            "password": "wrongpassword"
        })
        assert response.status_code in [401, 404]
        print("✓ Invalid login correctly rejected")


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for tests"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    if response.status_code == 200:
        return response.json()["token"]
    pytest.skip("Authentication failed")


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Get headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}


class TestFeedEndpoints:
    """Feed CRUD tests"""
    
    def test_get_feed(self, auth_headers):
        """Test getting feed posts"""
        response = requests.get(f"{BASE_URL}/api/feed", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Feed returns {posts: [...]}
        assert "posts" in data
        assert isinstance(data["posts"], list)
        print(f"✓ Feed retrieved - {len(data['posts'])} posts")


class TestCouncilRooms:
    """Council Rooms tests - all 8 tabs"""
    
    def test_get_council_rooms(self, auth_headers):
        """Test getting council rooms list"""
        response = requests.get(f"{BASE_URL}/api/council-rooms", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {council_rooms: [...]}
        assert "council_rooms" in data
        assert isinstance(data["council_rooms"], list)
        print(f"✓ Council rooms retrieved - {len(data['council_rooms'])} rooms")
    
    def test_get_council_room_detail(self, auth_headers):
        """Test getting specific council room"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{COUNCIL_ROOM_ID}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        print(f"✓ Council room detail retrieved - {data.get('name', 'Unknown')}")
    
    # Meetings Tab
    def test_get_meetings(self, auth_headers):
        """Test getting meetings"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{COUNCIL_ROOM_ID}/meetings", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {meetings: [...]}
        assert "meetings" in data
        assert isinstance(data["meetings"], list)
        print(f"✓ Meetings retrieved - {len(data['meetings'])} meetings")
    
    # Resources Tab
    def test_get_resources(self, auth_headers):
        """Test getting resources"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{COUNCIL_ROOM_ID}/resources", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {resources: [...]}
        assert "resources" in data
        assert isinstance(data["resources"], list)
        print(f"✓ Resources retrieved - {len(data['resources'])} resources")
    
    # Commitments Tab
    def test_get_commitments(self, auth_headers):
        """Test getting commitments"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{COUNCIL_ROOM_ID}/commitments", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {commitments: [...]}
        assert "commitments" in data
        assert isinstance(data["commitments"], list)
        print(f"✓ Commitments retrieved - {len(data['commitments'])} commitments")


class TestImpactReportSnooze:
    """Impact Report Snooze functionality tests"""
    
    def test_get_snooze_status(self, auth_headers):
        """Test getting snooze status"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{COUNCIL_ROOM_ID}/impact-report/snooze-status", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "is_snoozed" in data
        print(f"✓ Snooze status retrieved - is_snoozed: {data['is_snoozed']}")
    
    def test_get_auto_config(self, auth_headers):
        """Test getting auto-send config"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{COUNCIL_ROOM_ID}/impact-report/auto-config", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {auto_impact_reports: bool, impact_report_day: int}
        assert "auto_impact_reports" in data
        print(f"✓ Auto-config retrieved - enabled: {data['auto_impact_reports']}")
    
    def test_get_impact_report_preview(self, auth_headers):
        """Test getting impact report preview"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{COUNCIL_ROOM_ID}/impact-report/preview", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Impact report preview retrieved")


class TestDigestAndAnalytics:
    """Digest emails and analytics tests"""
    
    def test_get_digest_preferences(self, auth_headers):
        """Test getting digest preferences"""
        response = requests.get(f"{BASE_URL}/api/users/me/digest-preferences", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Digest preferences retrieved")
    
    def test_get_digest_config(self, auth_headers):
        """Test getting digest config for room"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{COUNCIL_ROOM_ID}/digest/config", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Digest config retrieved")
    
    def test_get_digest_analytics(self, auth_headers):
        """Test getting digest analytics"""
        response = requests.get(f"{BASE_URL}/api/digest/analytics", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Digest analytics retrieved")


class TestConnections:
    """Connections tests"""
    
    def test_get_connections(self, auth_headers):
        """Test getting connections"""
        response = requests.get(f"{BASE_URL}/api/connections", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {connections: [...]}
        assert "connections" in data
        print(f"✓ Connections retrieved - {len(data['connections'])} connections")
    
    def test_get_pending_requests(self, auth_headers):
        """Test getting pending connection requests"""
        response = requests.get(f"{BASE_URL}/api/connections/pending", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {pending: [...]}
        assert "pending" in data
        print(f"✓ Pending requests retrieved - {len(data['pending'])} pending")


class TestEvents:
    """Events tests"""
    
    def test_get_events(self, auth_headers):
        """Test getting events"""
        response = requests.get(f"{BASE_URL}/api/events", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {events: [...], total: int}
        assert "events" in data
        assert isinstance(data["events"], list)
        print(f"✓ Events retrieved - {len(data['events'])} events")


class TestSolutions:
    """Solutions tests"""
    
    def test_get_solutions(self, auth_headers):
        """Test getting solutions"""
        response = requests.get(f"{BASE_URL}/api/solutions", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {solutions: [...], total: int}
        assert "solutions" in data
        assert isinstance(data["solutions"], list)
        print(f"✓ Solutions retrieved - {len(data['solutions'])} solutions")


class TestVRChambers:
    """VR Chambers tests"""
    
    def test_get_vr_rooms(self, auth_headers):
        """Test getting VR rooms"""
        response = requests.get(f"{BASE_URL}/api/vr-rooms", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {rooms: [...], active_counts: {...}, total: int}
        assert "rooms" in data
        assert isinstance(data["rooms"], list)
        print(f"✓ VR rooms retrieved - {len(data['rooms'])} rooms")


class TestBlockchainCertificates:
    """Blockchain certificates tests"""
    
    def test_get_blockchain_receipts(self, auth_headers):
        """Test getting blockchain impact receipts"""
        response = requests.get(f"{BASE_URL}/api/blockchain/receipts", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {receipts: [...], total: int, chain: str}
        assert "receipts" in data
        assert isinstance(data["receipts"], list)
        print(f"✓ Blockchain receipts retrieved - {len(data['receipts'])} receipts")
    
    def test_get_chain_stats(self, auth_headers):
        """Test getting blockchain chain stats"""
        response = requests.get(f"{BASE_URL}/api/blockchain/chain/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "chain" in data
        print(f"✓ Chain stats retrieved - {data['total_receipts']} total receipts")


class TestAdminEndpoints:
    """Admin (God's Eye) tests"""
    
    def test_get_admin_stats(self, auth_headers):
        """Test getting admin dashboard stats"""
        response = requests.get(f"{BASE_URL}/api/admin/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Admin stats retrieved")
    
    def test_get_admin_users(self, auth_headers):
        """Test getting admin users list"""
        response = requests.get(f"{BASE_URL}/api/admin/users", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {users: [...], total: int, page: int, ...}
        assert "users" in data
        print(f"✓ Admin users retrieved - {data['total']} total users")


class TestImpactCalendar:
    """Impact Calendar tests"""
    
    def test_get_calendar_events(self, auth_headers):
        """Test getting calendar events"""
        response = requests.get(f"{BASE_URL}/api/impact-reports/calendar", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Calendar events retrieved")
    
    def test_get_impact_reminders(self, auth_headers):
        """Test getting impact reminders"""
        response = requests.get(f"{BASE_URL}/api/impact-reports/reminders", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Impact reminders retrieved")


class TestNotifications:
    """Notifications tests"""
    
    def test_get_notifications(self, auth_headers):
        """Test getting notifications"""
        response = requests.get(f"{BASE_URL}/api/notifications", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Returns {notifications: [...], unread_count: int}
        assert "notifications" in data
        assert isinstance(data["notifications"], list)
        print(f"✓ Notifications retrieved - {len(data['notifications'])} notifications")


class TestProfile:
    """Profile tests"""
    
    def test_get_my_profile(self, auth_headers):
        """Test getting current user profile"""
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "email" in data
        print(f"✓ Profile retrieved - {data['email']}")


class TestGamification:
    """Gamification tests"""
    
    def test_get_leaderboard(self, auth_headers):
        """Test getting leaderboard"""
        response = requests.get(f"{BASE_URL}/api/gamification/leaderboard", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Leaderboard retrieved")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
