"""
Test AI Tag Suggestions and Share to Feed Features
Tests for:
- POST /api/solutions/suggest-tags - AI tag suggestion endpoint
- POST /api/solutions/{id}/share - Share solution to feed with visibility
- Feed visibility filtering (public vs connections)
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


class TestAITagSuggestions:
    """Tests for AI-powered tag suggestion endpoint"""
    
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
        assert login_response.status_code == 200, f"Login failed: {login_response.text}"
        
        token = login_response.json().get("token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        self.user = login_response.json().get("user")
    
    def test_suggest_tags_returns_array(self):
        """POST /api/solutions/suggest-tags returns array of tags"""
        response = self.session.post(f"{BASE_URL}/api/solutions/suggest-tags", json={
            "title": "Climate Change Policy Framework",
            "body": "A comprehensive approach to addressing climate change through cross-sector collaboration between government, business, and community organizations."
        })
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "tags" in data, "Response should contain 'tags' field"
        assert isinstance(data["tags"], list), "Tags should be a list"
        assert len(data["tags"]) > 0, "Should return at least one tag"
        assert len(data["tags"]) <= 5, "Should return at most 5 tags"
        
        # Verify ai_generated field exists
        assert "ai_generated" in data, "Response should contain 'ai_generated' field"
        assert isinstance(data["ai_generated"], bool), "ai_generated should be boolean"
        
        print(f"Tags returned: {data['tags']}, AI generated: {data['ai_generated']}")
    
    def test_suggest_tags_with_minimal_content(self):
        """POST /api/solutions/suggest-tags works with minimal content"""
        response = self.session.post(f"{BASE_URL}/api/solutions/suggest-tags", json={
            "title": "Healthcare Innovation",
            "body": "New approach to healthcare."
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "tags" in data
        assert isinstance(data["tags"], list)
    
    def test_suggest_tags_requires_auth(self):
        """POST /api/solutions/suggest-tags requires authentication"""
        # Create new session without auth
        unauth_session = requests.Session()
        response = unauth_session.post(f"{BASE_URL}/api/solutions/suggest-tags", json={
            "title": "Test",
            "body": "Test body"
        })
        
        assert response.status_code == 401, "Should require authentication"


class TestShareToFeed:
    """Tests for Share Solution to Feed functionality"""
    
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
        assert login_response.status_code == 200, f"Login failed: {login_response.text}"
        
        token = login_response.json().get("token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        self.user = login_response.json().get("user")
    
    def test_share_solution_to_feed_public(self):
        """POST /api/solutions/{id}/share creates public feed post"""
        # First create a solution
        solution_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Share_Solution_{uuid.uuid4().hex[:8]}",
            "body": "This is a test solution for share to feed testing.",
            "sector_tags": ["B"],
            "metric_category": "economic"
        })
        assert solution_response.status_code == 200, f"Failed to create solution: {solution_response.text}"
        solution = solution_response.json()
        solution_id = solution["id"]
        
        # Share to feed with public visibility
        share_response = self.session.post(f"{BASE_URL}/api/solutions/{solution_id}/share", json={
            "visibility": "public",
            "comment": "Check out this amazing solution!"
        })
        
        assert share_response.status_code == 200, f"Share failed: {share_response.text}"
        data = share_response.json()
        
        # Verify response
        assert "message" in data
        assert "post" in data
        
        post = data["post"]
        assert post["post_type"] == "solution_share", "Post type should be solution_share"
        assert post["visibility"] == "public", "Visibility should be public"
        assert "shared_solution" in post, "Should contain shared_solution data"
        assert post["shared_solution"]["id"] == solution_id
        assert post["shared_solution"]["title"] == solution["title"]
        
        print(f"Shared solution to feed: post_id={post['id']}, visibility={post['visibility']}")
    
    def test_share_solution_to_feed_connections_only(self):
        """POST /api/solutions/{id}/share creates connections-only feed post"""
        # Create a solution
        solution_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Connections_Share_{uuid.uuid4().hex[:8]}",
            "body": "This solution is shared only with connections.",
            "sector_tags": ["G"],
            "metric_category": "social"
        })
        assert solution_response.status_code == 200
        solution = solution_response.json()
        solution_id = solution["id"]
        
        # Share with connections visibility
        share_response = self.session.post(f"{BASE_URL}/api/solutions/{solution_id}/share", json={
            "visibility": "connections"
        })
        
        assert share_response.status_code == 200
        data = share_response.json()
        
        post = data["post"]
        assert post["visibility"] == "connections", "Visibility should be connections"
        assert post["post_type"] == "solution_share"
    
    def test_share_solution_increments_share_count(self):
        """Sharing solution increments share_count on solution"""
        # Create solution
        solution_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Share_Count_{uuid.uuid4().hex[:8]}",
            "body": "Testing share count increment.",
            "sector_tags": ["E"],
            "metric_category": "environmental"
        })
        assert solution_response.status_code == 200
        solution = solution_response.json()
        solution_id = solution["id"]
        initial_share_count = solution.get("share_count", 0)
        
        # Share to feed
        share_response = self.session.post(f"{BASE_URL}/api/solutions/{solution_id}/share", json={
            "visibility": "public"
        })
        assert share_response.status_code == 200
        
        # Get solution again to verify share_count
        get_response = self.session.get(f"{BASE_URL}/api/solutions/{solution_id}")
        assert get_response.status_code == 200
        updated_solution = get_response.json()
        
        assert updated_solution.get("share_count", 0) == initial_share_count + 1, \
            f"Share count should increment from {initial_share_count} to {initial_share_count + 1}"
    
    def test_share_nonexistent_solution_returns_404(self):
        """POST /api/solutions/{id}/share returns 404 for nonexistent solution"""
        fake_id = str(uuid.uuid4())
        response = self.session.post(f"{BASE_URL}/api/solutions/{fake_id}/share", json={
            "visibility": "public"
        })
        
        assert response.status_code == 404, "Should return 404 for nonexistent solution"
    
    def test_share_requires_auth(self):
        """POST /api/solutions/{id}/share requires authentication"""
        unauth_session = requests.Session()
        response = unauth_session.post(f"{BASE_URL}/api/solutions/some-id/share", json={
            "visibility": "public"
        })
        
        assert response.status_code == 401, "Should require authentication"


class TestFeedVisibilityFiltering:
    """Tests for feed visibility filtering"""
    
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
        assert login_response.status_code == 200, f"Login failed: {login_response.text}"
        
        token = login_response.json().get("token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        self.user = login_response.json().get("user")
    
    def test_feed_returns_own_posts(self):
        """GET /api/feed returns user's own posts regardless of visibility"""
        # Create a post
        post_response = self.session.post(f"{BASE_URL}/api/feed/posts", json={
            "content": f"TEST_Own_Post_{uuid.uuid4().hex[:8]}",
            "post_type": "update"
        })
        assert post_response.status_code == 200, f"Failed to create post: {post_response.text}"
        created_post = post_response.json()
        
        # Get feed
        feed_response = self.session.get(f"{BASE_URL}/api/feed")
        assert feed_response.status_code == 200
        
        posts = feed_response.json().get("posts", [])
        post_ids = [p["id"] for p in posts]
        
        assert created_post["id"] in post_ids, "User's own post should appear in feed"
    
    def test_feed_returns_solution_share_posts(self):
        """GET /api/feed returns solution_share type posts"""
        # Create and share a solution
        solution_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Feed_Solution_{uuid.uuid4().hex[:8]}",
            "body": "Solution for feed visibility test.",
            "sector_tags": ["B"],
            "metric_category": "economic"
        })
        assert solution_response.status_code == 200
        solution = solution_response.json()
        
        # Share to feed
        share_response = self.session.post(f"{BASE_URL}/api/solutions/{solution['id']}/share", json={
            "visibility": "public",
            "comment": "Testing feed visibility"
        })
        assert share_response.status_code == 200
        shared_post = share_response.json()["post"]
        
        # Get feed
        feed_response = self.session.get(f"{BASE_URL}/api/feed")
        assert feed_response.status_code == 200
        
        posts = feed_response.json().get("posts", [])
        
        # Find the shared solution post
        solution_posts = [p for p in posts if p.get("post_type") == "solution_share"]
        assert len(solution_posts) > 0, "Feed should contain solution_share posts"
        
        # Verify shared_solution data is present
        for post in solution_posts:
            if post["id"] == shared_post["id"]:
                assert "shared_solution" in post, "Solution share post should have shared_solution data"
                assert post["shared_solution"]["id"] == solution["id"]
                break


class TestSharedSolutionCardData:
    """Tests for shared solution card data in feed"""
    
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
        assert login_response.status_code == 200
        
        token = login_response.json().get("token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        self.user = login_response.json().get("user")
    
    def test_shared_solution_contains_preview_data(self):
        """Shared solution post contains all necessary preview data"""
        # Create solution with specific data
        solution_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Preview_Data_{uuid.uuid4().hex[:8]}",
            "body": "This is a detailed body text that should be truncated in the preview. " * 10,
            "sector_tags": ["B", "G"],
            "metric_category": "economic",
            "tags": ["policy", "innovation"]
        })
        assert solution_response.status_code == 200
        solution = solution_response.json()
        
        # Share to feed
        share_response = self.session.post(f"{BASE_URL}/api/solutions/{solution['id']}/share", json={
            "visibility": "public"
        })
        assert share_response.status_code == 200
        post = share_response.json()["post"]
        
        shared_solution = post["shared_solution"]
        
        # Verify all required fields
        assert "id" in shared_solution
        assert "title" in shared_solution
        assert "body_preview" in shared_solution
        assert "sector_tags" in shared_solution
        assert "metric_category" in shared_solution
        assert "consensus_score" in shared_solution
        
        # Verify body is truncated
        assert len(shared_solution["body_preview"]) <= 203, "Body preview should be truncated"
        
        print(f"Shared solution preview: {shared_solution}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
