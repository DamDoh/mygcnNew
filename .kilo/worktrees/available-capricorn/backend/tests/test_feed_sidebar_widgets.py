"""
Test Feed Sidebar Widget API Endpoints
Tests the 6 new sidebar widget endpoints for FeedPage:
- /api/feed/sidebar/skills
- /api/feed/sidebar/missions
- /api/feed/sidebar/activity
- /api/feed/sidebar/matched-peers
- /api/feed/sidebar/recommended-missions
- /api/feed/sidebar/discussions
"""
import pytest
import requests
import os
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
EMAIL = TEST_USER_EMAIL
PASSWORD = TEST_USER_PASSWORD


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for test user"""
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


class TestHealthCheck:
    """Basic health check"""
    
    def test_api_accessible(self):
        """Verify API is accessible"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200


class TestUserSkillsWidget:
    """Tests for /api/feed/sidebar/skills endpoint"""
    
    def test_get_user_skills_success(self, auth_headers):
        """Test fetching user skills returns valid response"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/skills", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "skills" in data
        assert isinstance(data["skills"], list)
        
        # Should return up to 4 skills
        assert len(data["skills"]) <= 4
        
        # Each skill should have required fields
        for skill in data["skills"]:
            assert "name" in skill
            assert "percentage" in skill
            assert isinstance(skill["percentage"], (int, float))
            assert 0 <= skill["percentage"] <= 100
    
    def test_get_user_skills_requires_auth(self):
        """Test that skills endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/skills")
        assert response.status_code == 401


class TestUserMissionsWidget:
    """Tests for /api/feed/sidebar/missions endpoint"""
    
    def test_get_user_missions_success(self, auth_headers):
        """Test fetching user missions returns valid response"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/missions", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "missions" in data
        assert isinstance(data["missions"], list)
        
        # Each mission should have required fields
        for mission in data["missions"]:
            assert "id" in mission
            assert "title" in mission
            assert "status" in mission
            assert mission["status"] in ["active", "review"]
            assert "members" in mission
    
    def test_get_user_missions_requires_auth(self):
        """Test that missions endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/missions")
        assert response.status_code == 401


class TestRecentActivityWidget:
    """Tests for /api/feed/sidebar/activity endpoint"""
    
    def test_get_recent_activity_success(self, auth_headers):
        """Test fetching recent activity returns valid response"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/activity", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "activities" in data
        assert isinstance(data["activities"], list)
        
        # Should return up to 5 activities
        assert len(data["activities"]) <= 5
        
        # Each activity should have required fields
        for activity in data["activities"]:
            assert "id" in activity
            assert "text" in activity
            assert "time" in activity
            assert "color" in activity
            assert activity["color"] in ["green", "blue", "amber", "purple"]
    
    def test_get_recent_activity_requires_auth(self):
        """Test that activity endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/activity")
        assert response.status_code == 401


class TestSkillMatchedPeersWidget:
    """Tests for /api/feed/sidebar/matched-peers endpoint"""
    
    def test_get_skill_matched_peers_success(self, auth_headers):
        """Test fetching skill-matched peers returns valid response"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/matched-peers", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "peers" in data
        assert isinstance(data["peers"], list)
        
        # Should return up to 4 peers
        assert len(data["peers"]) <= 4
        
        # Each peer should have required fields
        for peer in data["peers"]:
            assert "id" in peer
            assert "name" in peer
            assert "title" in peer
            assert "match" in peer
            assert isinstance(peer["match"], (int, float))
            assert 0 <= peer["match"] <= 100
    
    def test_get_skill_matched_peers_requires_auth(self):
        """Test that matched-peers endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/matched-peers")
        assert response.status_code == 401


class TestRecommendedMissionsWidget:
    """Tests for /api/feed/sidebar/recommended-missions endpoint"""
    
    def test_get_recommended_missions_success(self, auth_headers):
        """Test fetching recommended missions returns valid response"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/recommended-missions", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "missions" in data
        assert isinstance(data["missions"], list)
        
        # Should return up to 3 missions
        assert len(data["missions"]) <= 3
        
        # Each mission should have required fields
        for mission in data["missions"]:
            assert "id" in mission
            assert "title" in mission
            assert "tags" in mission
            assert isinstance(mission["tags"], list)
            assert "status" in mission
            assert mission["status"] in ["new", "active", "urgent"]
    
    def test_get_recommended_missions_requires_auth(self):
        """Test that recommended-missions endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/recommended-missions")
        assert response.status_code == 401


class TestActiveDiscussionsWidget:
    """Tests for /api/feed/sidebar/discussions endpoint"""
    
    def test_get_active_discussions_success(self, auth_headers):
        """Test fetching active discussions returns valid response"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/discussions", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "discussions" in data
        assert isinstance(data["discussions"], list)
        
        # Should return up to 3 discussions
        assert len(data["discussions"]) <= 3
        
        # Each discussion should have required fields
        for discussion in data["discussions"]:
            assert "id" in discussion
            assert "title" in discussion
            assert "tag" in discussion
            assert "replies" in discussion
            assert isinstance(discussion["replies"], int)
    
    def test_get_active_discussions_requires_auth(self):
        """Test that discussions endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/feed/sidebar/discussions")
        assert response.status_code == 401


class TestFeedPageIntegration:
    """Integration tests for feed page with sidebar widgets"""
    
    def test_all_sidebar_endpoints_accessible(self, auth_headers):
        """Test all 6 sidebar endpoints are accessible in one go"""
        endpoints = [
            "/api/feed/sidebar/skills",
            "/api/feed/sidebar/missions",
            "/api/feed/sidebar/activity",
            "/api/feed/sidebar/matched-peers",
            "/api/feed/sidebar/recommended-missions",
            "/api/feed/sidebar/discussions"
        ]
        
        results = {}
        for endpoint in endpoints:
            response = requests.get(f"{BASE_URL}{endpoint}", headers=auth_headers)
            results[endpoint] = response.status_code
        
        # All should return 200
        for endpoint, status in results.items():
            assert status == 200, f"Endpoint {endpoint} returned {status}"
    
    def test_main_feed_endpoint_works(self, auth_headers):
        """Test main feed endpoint still works"""
        response = requests.get(f"{BASE_URL}/api/feed", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "posts" in data
        assert isinstance(data["posts"], list)
