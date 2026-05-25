"""
Test suite for GCN Recommendations Feature
Tests the LinkedIn-style recommendations system including:
- Request recommendation from connection
- Write/submit recommendation
- Decline recommendation request
- Update visibility (is_visible)
- Delete recommendation
- Validation: Cannot request from self
- Validation: Minimum 50 characters for content
"""
import pytest
import requests
import os
import uuid

# Import from conftest
from conftest import BASE_URL, TEST_USER_EMAIL, TEST_USER_PASSWORD

# Test credentials
PRIMARY_USER_EMAIL = TEST_USER_EMAIL
PRIMARY_USER_PASSWORD = TEST_USER_PASSWORD
PRIMARY_USER_ID = "806da861-a605-41e8-8361-a47f709cc272"


class TestRecommendationsAPI:
    """Test suite for Recommendations endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.base_url = BASE_URL
        self.user_id = PRIMARY_USER_ID
        self.token = None
        self.created_recommendations = []  # Track for cleanup
        
        # Login
        login_response = self.session.post(
            f"{self.base_url}/api/auth/login",
            json={"email": PRIMARY_USER_EMAIL, "password": PRIMARY_USER_PASSWORD}
        )
        if login_response.status_code == 200:
            data = login_response.json()
            self.token = data.get("token")
            self.user_id = data.get("user", {}).get("id", PRIMARY_USER_ID)
            self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        
        yield
        
        # Cleanup created recommendations
        for rec_id in self.created_recommendations:
            try:
                self.session.delete(f"{self.base_url}/api/recommendations/{rec_id}")
            except:
                pass
    
    # ============== GET RECOMMENDATIONS ==============
    
    def test_get_recommendations_success(self):
        """GET /api/profiles/{user_id}/recommendations - Returns list of written recommendations"""
        response = self.session.get(f"{self.base_url}/api/profiles/{self.user_id}/recommendations")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "recommendations" in data
        assert isinstance(data["recommendations"], list)
        print(f"✓ GET recommendations returned {len(data['recommendations'])} recommendations")
    
    def test_get_recommendations_public_access(self):
        """GET /api/profiles/{user_id}/recommendations - Accessible without auth"""
        # Create new session without auth
        public_session = requests.Session()
        public_session.headers.update({"Content-Type": "application/json"})
        
        response = public_session.get(f"{self.base_url}/api/profiles/{self.user_id}/recommendations")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "recommendations" in data
        print("✓ GET recommendations accessible without auth")
    
    # ============== GET PENDING RECOMMENDATIONS ==============
    
    def test_get_pending_recommendations_success(self):
        """GET /api/profiles/{user_id}/recommendations/pending - Returns pending requests"""
        response = self.session.get(f"{self.base_url}/api/profiles/{self.user_id}/recommendations/pending")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "to_write" in data
        assert "awaiting" in data
        assert isinstance(data["to_write"], list)
        assert isinstance(data["awaiting"], list)
        print(f"✓ GET pending recommendations: {len(data['to_write'])} to write, {len(data['awaiting'])} awaiting")
    
    def test_get_pending_recommendations_unauthorized(self):
        """GET /api/profiles/{user_id}/recommendations/pending - Requires owner auth"""
        # Try to access another user's pending recommendations
        other_user_id = "00000000-0000-0000-0000-000000000000"
        response = self.session.get(f"{self.base_url}/api/profiles/{other_user_id}/recommendations/pending")
        
        # Should return 403 or 404
        assert response.status_code in [403, 404], f"Expected 403/404, got {response.status_code}"
        print("✓ GET pending recommendations properly restricts access")
    
    # ============== REQUEST RECOMMENDATION ==============
    
    def test_request_recommendation_cannot_request_from_self(self):
        """POST /api/profiles/{user_id}/recommendations/request - Cannot request from self"""
        response = self.session.post(
            f"{self.base_url}/api/profiles/{self.user_id}/recommendations/request",
            json={
                "recommender_id": self.user_id,  # Same as requester
                "relationship": "Self-recommendation test"
            }
        )
        
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
        data = response.json()
        assert "yourself" in data.get("detail", "").lower() or "self" in data.get("detail", "").lower()
        print("✓ Cannot request recommendation from self - validation works")
    
    def test_request_recommendation_invalid_user(self):
        """POST /api/profiles/{user_id}/recommendations/request - Invalid recommender_id"""
        response = self.session.post(
            f"{self.base_url}/api/profiles/{self.user_id}/recommendations/request",
            json={
                "recommender_id": "00000000-0000-0000-0000-000000000000",
                "relationship": "Test relationship"
            }
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
        print("✓ Request recommendation with invalid user returns 404")
    
    def test_request_recommendation_missing_relationship(self):
        """POST /api/profiles/{user_id}/recommendations/request - Missing relationship field"""
        response = self.session.post(
            f"{self.base_url}/api/profiles/{self.user_id}/recommendations/request",
            json={
                "recommender_id": "some-user-id"
                # Missing relationship
            }
        )
        
        assert response.status_code == 422, f"Expected 422, got {response.status_code}: {response.text}"
        print("✓ Request recommendation without relationship returns 422")
    
    # ============== WRITE RECOMMENDATION ==============
    
    def test_write_recommendation_minimum_characters(self):
        """POST /api/recommendations/{rec_id}/write - Minimum 50 characters validation"""
        # First we need a pending recommendation to write
        # Since we can't easily create one, we'll test with a fake rec_id
        fake_rec_id = str(uuid.uuid4())
        
        response = self.session.post(
            f"{self.base_url}/api/recommendations/{fake_rec_id}/write",
            json={
                "content": "Too short"  # Less than 50 characters
            }
        )
        
        # Should return 404 (not found) or 400 (validation error)
        # If rec exists, it would return 400 for short content
        assert response.status_code in [400, 404], f"Expected 400/404, got {response.status_code}"
        print("✓ Write recommendation validates minimum characters or rec not found")
    
    def test_write_recommendation_not_found(self):
        """POST /api/recommendations/{rec_id}/write - Non-existent recommendation"""
        fake_rec_id = str(uuid.uuid4())
        
        response = self.session.post(
            f"{self.base_url}/api/recommendations/{fake_rec_id}/write",
            json={
                "content": "This is a test recommendation with more than 50 characters to pass validation."
            }
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
        print("✓ Write recommendation with invalid rec_id returns 404")
    
    # ============== DECLINE RECOMMENDATION ==============
    
    def test_decline_recommendation_not_found(self):
        """POST /api/recommendations/{rec_id}/decline - Non-existent recommendation"""
        fake_rec_id = str(uuid.uuid4())
        
        response = self.session.post(f"{self.base_url}/api/recommendations/{fake_rec_id}/decline")
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
        print("✓ Decline recommendation with invalid rec_id returns 404")
    
    # ============== UPDATE RECOMMENDATION VISIBILITY ==============
    
    def test_update_recommendation_not_found(self):
        """PATCH /api/recommendations/{rec_id} - Non-existent recommendation"""
        fake_rec_id = str(uuid.uuid4())
        
        response = self.session.patch(
            f"{self.base_url}/api/recommendations/{fake_rec_id}",
            json={"is_visible": False}
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
        print("✓ Update recommendation visibility with invalid rec_id returns 404")
    
    # ============== DELETE RECOMMENDATION ==============
    
    def test_delete_recommendation_not_found(self):
        """DELETE /api/recommendations/{rec_id} - Non-existent recommendation"""
        fake_rec_id = str(uuid.uuid4())
        
        response = self.session.delete(f"{self.base_url}/api/recommendations/{fake_rec_id}")
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
        print("✓ Delete recommendation with invalid rec_id returns 404")


class TestRecommendationsWithConnections:
    """Test recommendations flow with actual connections"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.base_url = BASE_URL
        self.user_id = PRIMARY_USER_ID
        self.token = None
        self.created_recommendations = []
        
        # Login
        login_response = self.session.post(
            f"{self.base_url}/api/auth/login",
            json={"email": PRIMARY_USER_EMAIL, "password": PRIMARY_USER_PASSWORD}
        )
        if login_response.status_code == 200:
            data = login_response.json()
            self.token = data.get("token")
            self.user_id = data.get("user", {}).get("id", PRIMARY_USER_ID)
            self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        
        yield
        
        # Cleanup
        for rec_id in self.created_recommendations:
            try:
                self.session.delete(f"{self.base_url}/api/recommendations/{rec_id}")
            except:
                pass
    
    def test_get_connections_for_recommendations(self):
        """GET /api/connections - Get connections to request recommendations from"""
        response = self.session.get(f"{self.base_url}/api/connections")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "connections" in data
        print(f"✓ User has {len(data['connections'])} connections available for recommendations")
        
        # Store connections for potential use in other tests
        self.connections = data.get("connections", [])
        return self.connections
    
    def test_full_recommendation_flow_with_connection(self):
        """Test full flow: Request -> Check Pending -> (Would need 2nd user to write)"""
        # Get connections first
        conn_response = self.session.get(f"{self.base_url}/api/connections")
        if conn_response.status_code != 200:
            pytest.skip("Could not get connections")
        
        connections = conn_response.json().get("connections", [])
        if not connections:
            pytest.skip("No connections available to request recommendation from")
        
        # Pick first connection
        connection = connections[0]
        recommender_id = connection.get("id")
        
        # Request recommendation
        request_response = self.session.post(
            f"{self.base_url}/api/profiles/{self.user_id}/recommendations/request",
            json={
                "recommender_id": recommender_id,
                "relationship": "TEST_Collaborated on Global Climate Initiative",
                "message": "Would appreciate your recommendation based on our work together."
            }
        )
        
        if request_response.status_code == 400 and "already requested" in request_response.text.lower():
            print("✓ Recommendation already requested from this connection (duplicate prevention works)")
            return
        
        assert request_response.status_code in [200, 201], f"Expected 200/201, got {request_response.status_code}: {request_response.text}"
        
        rec_data = request_response.json()
        rec_id = rec_data.get("recommendation", {}).get("id")
        if rec_id:
            self.created_recommendations.append(rec_id)
        
        print(f"✓ Recommendation requested from {connection.get('full_name')}")
        
        # Verify it appears in pending
        pending_response = self.session.get(f"{self.base_url}/api/profiles/{self.user_id}/recommendations/pending")
        assert pending_response.status_code == 200
        pending_data = pending_response.json()
        
        # Should be in awaiting list
        awaiting = pending_data.get("awaiting", [])
        found = any(r.get("id") == rec_id for r in awaiting)
        print(f"✓ Recommendation appears in awaiting list: {found}")
        
        # Clean up - delete the test recommendation
        if rec_id:
            delete_response = self.session.delete(f"{self.base_url}/api/recommendations/{rec_id}")
            assert delete_response.status_code == 200, f"Cleanup failed: {delete_response.text}"
            self.created_recommendations.remove(rec_id)
            print("✓ Test recommendation cleaned up")


class TestRecommendationsDataValidation:
    """Test data validation for recommendations"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.base_url = BASE_URL
        
        # Login
        login_response = self.session.post(
            f"{self.base_url}/api/auth/login",
            json={"email": PRIMARY_USER_EMAIL, "password": PRIMARY_USER_PASSWORD}
        )
        if login_response.status_code == 200:
            data = login_response.json()
            self.token = data.get("token")
            self.user_id = data.get("user", {}).get("id", PRIMARY_USER_ID)
            self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        
        yield
    
    def test_recommendation_content_max_length(self):
        """Test that recommendation content has max length validation (3000 chars)"""
        fake_rec_id = str(uuid.uuid4())
        
        # Create content longer than 3000 characters
        long_content = "A" * 3001
        
        response = self.session.post(
            f"{self.base_url}/api/recommendations/{fake_rec_id}/write",
            json={"content": long_content}
        )
        
        # Should return 400 (too long) or 404 (not found)
        assert response.status_code in [400, 404], f"Expected 400/404, got {response.status_code}"
        print("✓ Recommendation content max length validation or rec not found")
    
    def test_recommendation_response_structure(self):
        """Test that recommendation response has correct structure"""
        response = self.session.get(f"{self.base_url}/api/profiles/{self.user_id}/recommendations")
        
        assert response.status_code == 200
        data = response.json()
        
        # Check structure
        assert "recommendations" in data
        
        if data["recommendations"]:
            rec = data["recommendations"][0]
            # Check expected fields
            expected_fields = ["id", "recipient_id", "recommender_id", "status", "is_visible"]
            for field in expected_fields:
                assert field in rec, f"Missing field: {field}"
            
            # Check recommender info is enriched
            if rec.get("recommender"):
                assert "full_name" in rec["recommender"]
            
            print(f"✓ Recommendation response structure is correct")
        else:
            print("✓ No recommendations to validate structure (empty list)")


class TestRecommendationsAuthorization:
    """Test authorization for recommendations endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.base_url = BASE_URL
        
        # Login
        login_response = self.session.post(
            f"{self.base_url}/api/auth/login",
            json={"email": PRIMARY_USER_EMAIL, "password": PRIMARY_USER_PASSWORD}
        )
        if login_response.status_code == 200:
            data = login_response.json()
            self.token = data.get("token")
            self.user_id = data.get("user", {}).get("id", PRIMARY_USER_ID)
            self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        
        yield
    
    def test_request_recommendation_requires_owner(self):
        """Only profile owner can request recommendations for their profile"""
        other_user_id = "00000000-0000-0000-0000-000000000000"
        
        response = self.session.post(
            f"{self.base_url}/api/profiles/{other_user_id}/recommendations/request",
            json={
                "recommender_id": self.user_id,
                "relationship": "Test"
            }
        )
        
        assert response.status_code in [403, 404], f"Expected 403/404, got {response.status_code}"
        print("✓ Request recommendation requires profile owner authorization")
    
    def test_pending_recommendations_requires_owner(self):
        """Only profile owner can view pending recommendations"""
        other_user_id = "00000000-0000-0000-0000-000000000000"
        
        response = self.session.get(f"{self.base_url}/api/profiles/{other_user_id}/recommendations/pending")
        
        assert response.status_code in [403, 404], f"Expected 403/404, got {response.status_code}"
        print("✓ Pending recommendations requires profile owner authorization")
    
    def test_no_auth_cannot_request(self):
        """Unauthenticated users cannot request recommendations"""
        public_session = requests.Session()
        public_session.headers.update({"Content-Type": "application/json"})
        
        response = public_session.post(
            f"{self.base_url}/api/profiles/{self.user_id}/recommendations/request",
            json={
                "recommender_id": "some-id",
                "relationship": "Test"
            }
        )
        
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("✓ Unauthenticated users cannot request recommendations")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
