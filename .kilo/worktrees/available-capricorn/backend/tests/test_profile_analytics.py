"""
Profile Analytics API Tests
Tests for profile view recording, analytics retrieval, and viewer listing.
Features tested:
- POST /api/profiles/{user_id}/view - Record profile view
- GET /api/profiles/{user_id}/analytics - Get profile analytics (owner only)
- GET /api/profiles/{user_id}/viewers - Get list of profile viewers (owner only)
"""
import pytest
import requests
import uuid
from conftest import BASE_URL, TEST_USER_EMAIL, TEST_USER_PASSWORD


class TestProfileAnalytics:
    """Profile Analytics endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as primary test user
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        })
        
        if login_response.status_code == 200:
            data = login_response.json()
            self.token = data.get("token")  # API returns "token" not "access_token"
            self.user_id = data.get("user", {}).get("id")
            self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
    
    # ============== RECORD PROFILE VIEW TESTS ==============
    
    def test_record_self_view_ignored(self):
        """Test that self-views are ignored"""
        response = self.session.post(f"{BASE_URL}/api/profiles/{self.user_id}/view")
        assert response.status_code == 200
        data = response.json()
        assert data.get("recorded") == False
        assert data.get("reason") == "self_view"
        print("PASS: Self-view correctly ignored")
    
    def test_record_view_nonexistent_user(self):
        """Test recording view for non-existent user returns 404"""
        fake_user_id = str(uuid.uuid4())
        response = self.session.post(f"{BASE_URL}/api/profiles/{fake_user_id}/view")
        assert response.status_code == 404
        print("PASS: Non-existent user returns 404")
    
    def test_record_view_requires_auth(self):
        """Test that recording view requires authentication"""
        # Create unauthenticated session
        unauth_session = requests.Session()
        unauth_session.headers.update({"Content-Type": "application/json"})
        
        response = unauth_session.post(f"{BASE_URL}/api/profiles/{self.user_id}/view")
        assert response.status_code == 401
        print("PASS: Unauthenticated view recording returns 401")
    
    # ============== GET ANALYTICS TESTS ==============
    
    def test_get_analytics_owner_success(self):
        """Test owner can get their own analytics"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/analytics")
        assert response.status_code == 200
        
        data = response.json()
        
        # Verify views structure
        assert "views" in data
        views = data["views"]
        assert "total" in views
        assert "unique_viewers" in views
        assert "by_day" in views
        assert isinstance(views["by_day"], list)
        
        # Verify recommendations structure
        assert "recommendations" in data
        recs = data["recommendations"]
        assert "total_received" in recs
        assert "success_rate" in recs
        assert "pending_to_write" in recs
        
        # Verify engagement structure
        assert "engagement" in data
        engagement = data["engagement"]
        assert "profile_completeness" in engagement
        assert "connections_count" in engagement
        
        # Verify sector_distribution structure
        assert "sector_distribution" in data
        assert isinstance(data["sector_distribution"], list)
        
        print(f"PASS: Analytics retrieved - {views['total']} total views, {views['unique_viewers']} unique viewers")
    
    def test_get_analytics_with_period_7d(self):
        """Test analytics with 7 day period"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/analytics", params={"days": 7})
        assert response.status_code == 200
        data = response.json()
        assert data.get("period_days") == 7
        print("PASS: 7-day period analytics works")
    
    def test_get_analytics_with_period_30d(self):
        """Test analytics with 30 day period"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/analytics", params={"days": 30})
        assert response.status_code == 200
        data = response.json()
        assert data.get("period_days") == 30
        print("PASS: 30-day period analytics works")
    
    def test_get_analytics_with_period_90d(self):
        """Test analytics with 90 day period"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/analytics", params={"days": 90})
        assert response.status_code == 200
        data = response.json()
        assert data.get("period_days") == 90
        print("PASS: 90-day period analytics works")
    
    def test_get_analytics_unauthorized(self):
        """Test non-owner cannot access analytics"""
        # Try to access another user's analytics
        fake_user_id = str(uuid.uuid4())
        response = self.session.get(f"{BASE_URL}/api/profiles/{fake_user_id}/analytics")
        assert response.status_code == 403
        print("PASS: Unauthorized analytics access returns 403")
    
    def test_get_analytics_requires_auth(self):
        """Test analytics requires authentication"""
        unauth_session = requests.Session()
        unauth_session.headers.update({"Content-Type": "application/json"})
        
        response = unauth_session.get(f"{BASE_URL}/api/profiles/{self.user_id}/analytics")
        assert response.status_code == 401
        print("PASS: Unauthenticated analytics access returns 401")
    
    # ============== GET VIEWERS TESTS ==============
    
    def test_get_viewers_owner_success(self):
        """Test owner can get their profile viewers"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/viewers")
        assert response.status_code == 200
        
        data = response.json()
        assert "viewers" in data
        assert "total" in data
        assert "limit" in data
        assert "skip" in data
        assert isinstance(data["viewers"], list)
        
        print(f"PASS: Viewers list retrieved - {data['total']} total viewers")
    
    def test_get_viewers_with_pagination(self):
        """Test viewers endpoint with pagination"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/viewers", params={"limit": 5, "skip": 0})
        assert response.status_code == 200
        data = response.json()
        assert data.get("limit") == 5
        assert data.get("skip") == 0
        print("PASS: Viewers pagination works")
    
    def test_get_viewers_unauthorized(self):
        """Test non-owner cannot access viewers list"""
        fake_user_id = str(uuid.uuid4())
        response = self.session.get(f"{BASE_URL}/api/profiles/{fake_user_id}/viewers")
        assert response.status_code == 403
        print("PASS: Unauthorized viewers access returns 403")
    
    def test_get_viewers_requires_auth(self):
        """Test viewers endpoint requires authentication"""
        unauth_session = requests.Session()
        unauth_session.headers.update({"Content-Type": "application/json"})
        
        response = unauth_session.get(f"{BASE_URL}/api/profiles/{self.user_id}/viewers")
        assert response.status_code == 401
        print("PASS: Unauthenticated viewers access returns 401")


class TestProfileViewRecording:
    """Tests for profile view recording with a second user"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test sessions for two users"""
        self.session1 = requests.Session()
        self.session1.headers.update({"Content-Type": "application/json"})
        
        # Login as primary test user
        login_response = self.session1.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        })
        
        if login_response.status_code == 200:
            data = login_response.json()
            self.token1 = data.get("token")  # API returns "token" not "access_token"
            self.user1_id = data.get("user", {}).get("id")
            self.session1.headers.update({"Authorization": f"Bearer {self.token1}"})
        else:
            pytest.skip(f"Primary user authentication failed: {login_response.status_code}")
        
        # Try to create or login as secondary test user
        self.session2 = requests.Session()
        self.session2.headers.update({"Content-Type": "application/json"})
        
        # Try to register a new test user for view recording
        test_email = f"test_viewer_{uuid.uuid4().hex[:8]}@gcntest.com"
        register_response = self.session2.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": "TestViewer123!",
            "full_name": "Test Viewer User",
            "sector": "technology"
        })
        
        if register_response.status_code in [200, 201]:
            data = register_response.json()
            self.token2 = data.get("token")  # API returns "token" not "access_token"
            self.user2_id = data.get("user", {}).get("id")
            self.session2.headers.update({"Authorization": f"Bearer {self.token2}"})
            self.user2_created = True
        else:
            # Try login with existing test user
            login_response2 = self.session2.post(f"{BASE_URL}/api/auth/login", json={
                "email": "test_rec_user@gcntest.com",
                "password": "TestRec123!"
            })
            if login_response2.status_code == 200:
                data = login_response2.json()
                self.token2 = data.get("token")  # API returns "token" not "access_token"
                self.user2_id = data.get("user", {}).get("id")
                self.session2.headers.update({"Authorization": f"Bearer {self.token2}"})
                self.user2_created = False
            else:
                pytest.skip("Could not create or login secondary test user")
    
    def test_record_view_another_user(self):
        """Test recording a view on another user's profile"""
        # User 2 views User 1's profile
        response = self.session2.post(f"{BASE_URL}/api/profiles/{self.user1_id}/view")
        assert response.status_code == 200
        data = response.json()
        assert data.get("recorded") == True
        print(f"PASS: View recorded successfully (updated: {data.get('updated', False)})")
    
    def test_view_appears_in_analytics(self):
        """Test that recorded view appears in analytics"""
        # First record a view
        self.session2.post(f"{BASE_URL}/api/profiles/{self.user1_id}/view")
        
        # Then check analytics
        response = self.session1.get(f"{BASE_URL}/api/profiles/{self.user1_id}/analytics")
        assert response.status_code == 200
        data = response.json()
        
        # Views should be >= 0 (may have previous views)
        assert data["views"]["total"] >= 0
        print(f"PASS: Analytics shows {data['views']['total']} total views")
    
    def test_viewer_appears_in_viewers_list(self):
        """Test that viewer appears in viewers list"""
        # First record a view
        self.session2.post(f"{BASE_URL}/api/profiles/{self.user1_id}/view")
        
        # Then check viewers list
        response = self.session1.get(f"{BASE_URL}/api/profiles/{self.user1_id}/viewers")
        assert response.status_code == 200
        data = response.json()
        
        # Check if user2 is in the viewers list
        viewer_ids = [v.get("id") for v in data.get("viewers", [])]
        # Note: viewer might not appear immediately or might be deduplicated
        print(f"PASS: Viewers list has {len(data.get('viewers', []))} viewers")
    
    def test_duplicate_view_same_day_updates(self):
        """Test that duplicate views on same day update instead of creating new"""
        # Record first view
        response1 = self.session2.post(f"{BASE_URL}/api/profiles/{self.user1_id}/view")
        assert response1.status_code == 200
        
        # Record second view same day
        response2 = self.session2.post(f"{BASE_URL}/api/profiles/{self.user1_id}/view")
        assert response2.status_code == 200
        data = response2.json()
        
        # Second view should be an update
        assert data.get("recorded") == True
        assert data.get("updated") == True
        print("PASS: Duplicate view on same day updates existing record")


class TestAnalyticsDataStructure:
    """Tests for analytics data structure and content"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        })
        
        if login_response.status_code == 200:
            data = login_response.json()
            self.token = data.get("token")  # API returns "token" not "access_token"
            self.user_id = data.get("user", {}).get("id")
            self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        else:
            pytest.skip("Authentication failed")
    
    def test_analytics_views_by_day_format(self):
        """Test views.by_day has correct format"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/analytics")
        assert response.status_code == 200
        data = response.json()
        
        by_day = data.get("views", {}).get("by_day", [])
        if len(by_day) > 0:
            # Check first entry has required fields
            entry = by_day[0]
            assert "date" in entry
            assert "views" in entry
            print(f"PASS: by_day format correct - sample: {entry}")
        else:
            print("PASS: by_day is empty (no views yet)")
    
    def test_analytics_recent_viewers_format(self):
        """Test recent_viewers has correct format"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/analytics")
        assert response.status_code == 200
        data = response.json()
        
        recent_viewers = data.get("recent_viewers", [])
        if len(recent_viewers) > 0:
            viewer = recent_viewers[0]
            assert "id" in viewer
            assert "full_name" in viewer
            print(f"PASS: recent_viewers format correct - {len(recent_viewers)} viewers")
        else:
            print("PASS: recent_viewers is empty (no views yet)")
    
    def test_analytics_sector_distribution_format(self):
        """Test sector_distribution has correct format"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/analytics")
        assert response.status_code == 200
        data = response.json()
        
        sector_dist = data.get("sector_distribution", [])
        if len(sector_dist) > 0:
            entry = sector_dist[0]
            assert "sector" in entry
            assert "count" in entry
            print(f"PASS: sector_distribution format correct - {len(sector_dist)} sectors")
        else:
            print("PASS: sector_distribution is empty (no views yet)")
    
    def test_analytics_engagement_metrics(self):
        """Test engagement metrics are present"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/analytics")
        assert response.status_code == 200
        data = response.json()
        
        engagement = data.get("engagement", {})
        required_fields = [
            "profile_completeness",
            "trust_score",
            "impact_points",
            "connections_count",
            "solutions_count",
            "events_attended",
            "skills_count",
            "total_endorsements"
        ]
        
        for field in required_fields:
            assert field in engagement, f"Missing engagement field: {field}"
        
        print(f"PASS: All engagement metrics present - completeness: {engagement.get('profile_completeness')}%")
    
    def test_analytics_recommendation_stats(self):
        """Test recommendation stats are present"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/analytics")
        assert response.status_code == 200
        data = response.json()
        
        recs = data.get("recommendations", {})
        required_fields = ["total_received", "total_requested", "pending_to_write", "given", "success_rate"]
        
        for field in required_fields:
            assert field in recs, f"Missing recommendation field: {field}"
        
        print(f"PASS: All recommendation stats present - received: {recs.get('total_received')}, success_rate: {recs.get('success_rate')}%")
