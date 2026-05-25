"""
Feed Social Features API Tests
Tests for: reactions, comments, bookmarks, reports/hide, polls, share, personalized feed
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://gcn-leaders-1.preview.emergentagent.com')

class TestFeedSocialFeatures:
    """Test suite for Feed page social features"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures - login and get token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "leader1@gcn-council.org",
            "password": "GCNDemo123!"
        })
        assert login_response.status_code == 200, f"Login failed: {login_response.text}"
        
        self.token = login_response.json().get("access_token")
        self.user = login_response.json().get("user")
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        
        # Get existing posts for testing
        feed_response = self.session.get(f"{BASE_URL}/api/feed?skip=0&limit=20")
        assert feed_response.status_code == 200
        self.posts = feed_response.json().get("posts", [])
        
        # Find poll post
        self.poll_post = next((p for p in self.posts if p.get("post_type") == "poll" and p.get("poll_options")), None)
        # Find regular post
        self.regular_post = next((p for p in self.posts if p.get("post_type") != "poll"), None)
    
    # ============== FEED ENDPOINT TESTS ==============
    
    def test_feed_loads_with_posts(self):
        """Test that feed loads with posts displayed"""
        response = self.session.get(f"{BASE_URL}/api/feed?skip=0&limit=20")
        assert response.status_code == 200
        data = response.json()
        assert "posts" in data
        assert len(data["posts"]) > 0, "Feed should have posts"
        print(f"✓ Feed loaded with {len(data['posts'])} posts")
    
    def test_personalized_feed_returns_relevance_score(self):
        """Test GET /api/feed?personalized=true returns relevance_score and has_more"""
        response = self.session.get(f"{BASE_URL}/api/feed?personalized=true&skip=0&limit=20")
        assert response.status_code == 200
        data = response.json()
        
        assert "posts" in data
        assert "has_more" in data, "Response should include has_more field"
        assert "personalized" in data, "Response should include personalized field"
        
        # Check first post has relevance_score
        if data["posts"]:
            first_post = data["posts"][0]
            assert "relevance_score" in first_post, "Posts should have relevance_score when personalized=true"
            assert isinstance(first_post["relevance_score"], (int, float))
        
        print(f"✓ Personalized feed works: has_more={data['has_more']}, posts have relevance_score")
    
    # ============== LIKE TESTS ==============
    
    def test_like_toggle(self):
        """Test POST /api/feed/posts/{id}/like toggles correctly"""
        if not self.regular_post:
            pytest.skip("No regular post available for testing")
        
        post_id = self.regular_post["id"]
        
        # First like
        response = self.session.post(f"{BASE_URL}/api/feed/posts/{post_id}/like")
        assert response.status_code == 200
        data = response.json()
        first_state = data.get("liked")
        print(f"First toggle: liked={first_state}")
        
        # Toggle again
        response = self.session.post(f"{BASE_URL}/api/feed/posts/{post_id}/like")
        assert response.status_code == 200
        data = response.json()
        second_state = data.get("liked")
        
        # States should be opposite
        assert first_state != second_state, "Like should toggle"
        print(f"✓ Like toggle works: {first_state} -> {second_state}")
    
    # ============== REACTION TESTS ==============
    
    def test_reaction_system(self):
        """Test POST /api/feed/posts/{id}/react with different reaction types"""
        if not self.regular_post:
            pytest.skip("No regular post available for testing")
        
        post_id = self.regular_post["id"]
        
        # Test adding a reaction
        response = self.session.post(f"{BASE_URL}/api/feed/posts/{post_id}/react", json={
            "reaction_type": "love"
        })
        assert response.status_code == 200
        data = response.json()
        assert "action" in data
        assert "reaction_type" in data
        assert data["reaction_type"] == "love"
        print(f"✓ Reaction added: action={data['action']}, type={data['reaction_type']}")
        
        # Test removing the same reaction (toggle)
        response = self.session.post(f"{BASE_URL}/api/feed/posts/{post_id}/react", json={
            "reaction_type": "love"
        })
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Reaction toggled: action={data['action']}")
    
    def test_get_reactions(self):
        """Test GET /api/feed/posts/{id}/reactions"""
        if not self.regular_post:
            pytest.skip("No regular post available for testing")
        
        post_id = self.regular_post["id"]
        
        response = self.session.get(f"{BASE_URL}/api/feed/posts/{post_id}/reactions")
        assert response.status_code == 200
        data = response.json()
        assert "user_reactions" in data
        assert "reaction_counts" in data
        print(f"✓ Get reactions works: counts={data['reaction_counts']}")
    
    # ============== COMMENT TESTS ==============
    
    def test_add_comment(self):
        """Test POST /api/feed/posts/{id}/comment"""
        if not self.regular_post:
            pytest.skip("No regular post available for testing")
        
        post_id = self.regular_post["id"]
        test_content = f"Test comment {uuid.uuid4().hex[:8]}"
        
        response = self.session.post(f"{BASE_URL}/api/feed/posts/{post_id}/comment", json={
            "content": test_content
        })
        assert response.status_code == 200
        data = response.json()
        assert "comment" in data
        assert data["comment"]["content"] == test_content
        assert data["comment"]["author_id"] == self.user["id"]
        print(f"✓ Comment added: {data['comment']['id']}")
        
        # Store for cleanup
        self.test_comment_id = data["comment"]["id"]
    
    # ============== BOOKMARK TESTS ==============
    
    def test_bookmark_toggle(self):
        """Test POST /api/feed/bookmarks/{id} toggles correctly"""
        if not self.regular_post:
            pytest.skip("No regular post available for testing")
        
        post_id = self.regular_post["id"]
        
        # First bookmark
        response = self.session.post(f"{BASE_URL}/api/feed/bookmarks/{post_id}")
        assert response.status_code == 200
        data = response.json()
        first_state = data.get("bookmarked")
        print(f"First toggle: bookmarked={first_state}")
        
        # Toggle again
        response = self.session.post(f"{BASE_URL}/api/feed/bookmarks/{post_id}")
        assert response.status_code == 200
        data = response.json()
        second_state = data.get("bookmarked")
        
        # States should be opposite
        assert first_state != second_state, "Bookmark should toggle"
        print(f"✓ Bookmark toggle works: {first_state} -> {second_state}")
    
    def test_get_bookmarks(self):
        """Test GET /api/feed/bookmarks"""
        response = self.session.get(f"{BASE_URL}/api/feed/bookmarks")
        assert response.status_code == 200
        data = response.json()
        assert "posts" in data
        assert "total" in data
        print(f"✓ Get bookmarks works: total={data['total']}")
    
    # ============== SHARE TESTS ==============
    
    def test_share_data(self):
        """Test GET /api/feed/posts/{id}/share returns share options"""
        if not self.regular_post:
            pytest.skip("No regular post available for testing")
        
        post_id = self.regular_post["id"]
        
        response = self.session.get(f"{BASE_URL}/api/feed/posts/{post_id}/share")
        assert response.status_code == 200
        data = response.json()
        
        assert "share_url" in data, "Should have share_url"
        assert "embed_code" in data, "Should have embed_code"
        assert "post_id" in data
        assert data["post_id"] == post_id
        print(f"✓ Share data works: share_url={data['share_url'][:50]}...")
    
    # ============== POLL TESTS ==============
    
    def test_poll_vote(self):
        """Test POST /api/feed/posts/{id}/vote on poll"""
        if not self.poll_post:
            pytest.skip("No poll post available for testing")
        
        post_id = self.poll_post["id"]
        
        # Try to vote
        response = self.session.post(f"{BASE_URL}/api/feed/posts/{post_id}/vote", json={
            "option_index": 0
        })
        
        # Either 200 (voted) or 400 (already voted)
        if response.status_code == 200:
            data = response.json()
            assert "voted" in data
            assert "vote_counts" in data
            assert "percentages" in data
            assert "total_votes" in data
            print(f"✓ Poll vote works: total_votes={data['total_votes']}, percentages={data['percentages']}")
        elif response.status_code == 400:
            # Already voted - this is expected
            print(f"✓ Poll vote correctly rejected (already voted)")
        else:
            pytest.fail(f"Unexpected status code: {response.status_code}")
    
    def test_poll_results(self):
        """Test GET /api/feed/posts/{id}/poll returns results with percentages"""
        if not self.poll_post:
            pytest.skip("No poll post available for testing")
        
        post_id = self.poll_post["id"]
        
        response = self.session.get(f"{BASE_URL}/api/feed/posts/{post_id}/poll")
        assert response.status_code == 200
        data = response.json()
        
        assert "options" in data
        assert "vote_counts" in data
        assert "percentages" in data
        assert "total_votes" in data
        
        # Verify percentages are numbers
        for pct in data["percentages"]:
            assert isinstance(pct, (int, float))
        
        print(f"✓ Poll results work: options={data['options']}, percentages={data['percentages']}")
    
    # ============== REPORT TESTS ==============
    
    def test_report_post(self):
        """Test POST /api/feed/posts/{id}/report with spam/harassment/misinformation"""
        if not self.regular_post:
            pytest.skip("No regular post available for testing")
        
        post_id = self.regular_post["id"]
        
        # Test report with spam reason
        response = self.session.post(f"{BASE_URL}/api/feed/posts/{post_id}/report", json={
            "reason": "spam",
            "description": "Test report - please ignore"
        })
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ Report post works: {data['message']}")
    
    # ============== HIDE TESTS ==============
    
    def test_hide_post(self):
        """Test POST /api/feed/posts/{id}/hide"""
        if not self.regular_post:
            pytest.skip("No regular post available for testing")
        
        post_id = self.regular_post["id"]
        
        response = self.session.post(f"{BASE_URL}/api/feed/posts/{post_id}/hide")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ Hide post works: {data['message']}")
    
    # ============== POST CREATION TESTS ==============
    
    def test_create_text_post(self):
        """Test creating a new text post via POST /api/feed/posts"""
        test_content = f"Test post from automated testing {uuid.uuid4().hex[:8]}"
        
        response = self.session.post(f"{BASE_URL}/api/feed/posts", json={
            "content": test_content,
            "post_type": "update",
            "visibility": "public"
        })
        assert response.status_code == 200
        data = response.json()
        
        assert "id" in data
        assert data["content"] == test_content
        assert data["author_id"] == self.user["id"]
        assert data["post_type"] == "update"
        
        print(f"✓ Create post works: id={data['id']}")
        
        # Store for deletion test
        self.created_post_id = data["id"]
    
    def test_delete_own_post(self):
        """Test DELETE /api/feed/posts/{id} for own post"""
        # First create a post to delete
        test_content = f"Post to delete {uuid.uuid4().hex[:8]}"
        create_response = self.session.post(f"{BASE_URL}/api/feed/posts", json={
            "content": test_content,
            "post_type": "update"
        })
        assert create_response.status_code == 200
        post_id = create_response.json()["id"]
        
        # Now delete it
        response = self.session.delete(f"{BASE_URL}/api/feed/posts/{post_id}")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ Delete post works: {data['message']}")
        
        # Verify it's deleted - use the correct endpoint
        get_response = self.session.get(f"{BASE_URL}/api/posts/{post_id}")
        assert get_response.status_code == 404, f"Post should be deleted, got {get_response.status_code}"
        print(f"✓ Post confirmed deleted")


class TestFeedSidebarWidgets:
    """Test sidebar widget endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "leader1@gcn-council.org",
            "password": "GCNDemo123!"
        })
        assert login_response.status_code == 200
        self.token = login_response.json().get("token")
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
    
    def test_sidebar_skills(self):
        """Test GET /api/feed/sidebar/skills"""
        response = self.session.get(f"{BASE_URL}/api/feed/sidebar/skills")
        assert response.status_code == 200
        data = response.json()
        assert "skills" in data
        print(f"✓ Sidebar skills works: {len(data['skills'])} skills")
    
    def test_sidebar_missions(self):
        """Test GET /api/feed/sidebar/missions"""
        response = self.session.get(f"{BASE_URL}/api/feed/sidebar/missions")
        assert response.status_code == 200
        data = response.json()
        assert "missions" in data
        print(f"✓ Sidebar missions works: {len(data['missions'])} missions")
    
    def test_sidebar_activity(self):
        """Test GET /api/feed/sidebar/activity"""
        response = self.session.get(f"{BASE_URL}/api/feed/sidebar/activity")
        assert response.status_code == 200
        data = response.json()
        assert "activities" in data
        print(f"✓ Sidebar activity works: {len(data['activities'])} activities")
    
    def test_sidebar_matched_peers(self):
        """Test GET /api/feed/sidebar/matched-peers"""
        response = self.session.get(f"{BASE_URL}/api/feed/sidebar/matched-peers")
        assert response.status_code == 200
        data = response.json()
        assert "peers" in data
        print(f"✓ Sidebar matched peers works: {len(data['peers'])} peers")
    
    def test_sidebar_discussions(self):
        """Test GET /api/feed/sidebar/discussions"""
        response = self.session.get(f"{BASE_URL}/api/feed/sidebar/discussions")
        assert response.status_code == 200
        data = response.json()
        assert "discussions" in data
        print(f"✓ Sidebar discussions works: {len(data['discussions'])} discussions")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
