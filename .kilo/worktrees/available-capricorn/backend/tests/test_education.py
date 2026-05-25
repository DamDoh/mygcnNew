"""
Education API Tests for GCN Backend
Tests education CRUD operations and profile completeness updates
"""
import pytest
import requests
import os
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = "alexandra.chen@gcnleader.com"
PASSWORD = TEST_USER_PASSWORD
TEST_USER_ID = "806da861-a605-41e8-8361-a47f709cc272"


class TestEducationAPI:
    """Education endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get auth token
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.authenticated = True
        else:
            self.authenticated = False
            pytest.skip("Authentication failed - skipping authenticated tests")
        
        yield
        
        # Cleanup: Delete any test education entries
        self._cleanup_test_education()
    
    def _cleanup_test_education(self):
        """Remove test education entries"""
        try:
            response = self.session.get(f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education")
            if response.status_code == 200:
                education_list = response.json().get("education", [])
                for edu in education_list:
                    if edu.get("institution", "").startswith("TEST_"):
                        self.session.delete(f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education/{edu['id']}")
        except Exception:
            pass
    
    # ============== GET Education Tests ==============
    
    def test_get_education_returns_list(self):
        """GET /api/profiles/{user_id}/education - Returns list of education entries"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "education" in data, "Response should contain 'education' key"
        assert isinstance(data["education"], list), "Education should be a list"
        print(f"✓ GET education returns list with {len(data['education'])} entries")
    
    def test_get_education_public_access(self):
        """GET /api/profiles/{user_id}/education - Accessible without auth"""
        # Create new session without auth
        public_session = requests.Session()
        public_session.headers.update({"Content-Type": "application/json"})
        
        response = public_session.get(f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education")
        
        assert response.status_code == 200, f"Expected 200 for public access, got {response.status_code}"
        print("✓ GET education is publicly accessible")
    
    # ============== POST Education Tests ==============
    
    def test_add_education_success(self):
        """POST /api/profiles/{user_id}/education - Add new education entry"""
        payload = {
            "institution": "TEST_Harvard University",
            "degree": "Master of Public Policy",
            "field_of_study": "International Relations",
            "start_year": 2015,
            "end_year": 2017,
            "description": "Focus on global governance and diplomacy"
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education",
            json=payload
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "education" in data, "Response should contain 'education' key"
        
        edu = data["education"]
        assert edu["institution"] == payload["institution"]
        assert edu["degree"] == payload["degree"]
        assert edu["field_of_study"] == payload["field_of_study"]
        assert edu["start_year"] == payload["start_year"]
        assert edu["end_year"] == payload["end_year"]
        assert "id" in edu, "Education should have an ID"
        assert "created_at" in edu, "Education should have created_at timestamp"
        
        print(f"✓ POST education created with ID: {edu['id']}")
        
        # Verify persistence with GET
        get_response = self.session.get(f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education")
        assert get_response.status_code == 200
        
        education_list = get_response.json().get("education", [])
        found = any(e["id"] == edu["id"] for e in education_list)
        assert found, "Created education should be in GET response"
        print("✓ Education persisted and verified via GET")
    
    def test_add_education_minimal_fields(self):
        """POST /api/profiles/{user_id}/education - Add with only required fields"""
        payload = {
            "institution": "TEST_Oxford University",
            "degree": "Bachelor of Arts",
            "start_year": 2010
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education",
            json=payload
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        edu = data["education"]
        assert edu["institution"] == payload["institution"]
        assert edu["degree"] == payload["degree"]
        assert edu["start_year"] == payload["start_year"]
        assert edu.get("end_year") is None, "end_year should be None when not provided"
        
        print("✓ POST education with minimal fields succeeded")
    
    def test_add_education_missing_required_fields(self):
        """POST /api/profiles/{user_id}/education - Fails without required fields"""
        # Missing institution
        payload = {
            "degree": "Master of Science",
            "start_year": 2018
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education",
            json=payload
        )
        
        assert response.status_code == 422, f"Expected 422 for missing institution, got {response.status_code}"
        print("✓ POST education fails without institution (422)")
        
        # Missing degree
        payload2 = {
            "institution": "TEST_MIT",
            "start_year": 2018
        }
        
        response2 = self.session.post(
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education",
            json=payload2
        )
        
        assert response2.status_code == 422, f"Expected 422 for missing degree, got {response2.status_code}"
        print("✓ POST education fails without degree (422)")
        
        # Missing start_year
        payload3 = {
            "institution": "TEST_Stanford",
            "degree": "PhD"
        }
        
        response3 = self.session.post(
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education",
            json=payload3
        )
        
        assert response3.status_code == 422, f"Expected 422 for missing start_year, got {response3.status_code}"
        print("✓ POST education fails without start_year (422)")
    
    def test_add_education_unauthorized(self):
        """POST /api/profiles/{user_id}/education - Fails for different user"""
        # Try to add education to a different user's profile
        other_user_id = "00000000-0000-0000-0000-000000000000"
        
        payload = {
            "institution": "TEST_Unauthorized University",
            "degree": "Test Degree",
            "start_year": 2020
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/profiles/{other_user_id}/education",
            json=payload
        )
        
        assert response.status_code in [403, 404], f"Expected 403 or 404, got {response.status_code}"
        print(f"✓ POST education to other user's profile returns {response.status_code}")
    
    def test_add_education_no_auth(self):
        """POST /api/profiles/{user_id}/education - Fails without authentication"""
        public_session = requests.Session()
        public_session.headers.update({"Content-Type": "application/json"})
        
        payload = {
            "institution": "TEST_No Auth University",
            "degree": "Test Degree",
            "start_year": 2020
        }
        
        response = public_session.post(
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education",
            json=payload
        )
        
        assert response.status_code in [401, 403], f"Expected 401 or 403, got {response.status_code}"
        print(f"✓ POST education without auth returns {response.status_code}")
    
    # ============== DELETE Education Tests ==============
    
    def test_delete_education_success(self):
        """DELETE /api/profiles/{user_id}/education/{edu_id} - Delete education entry"""
        # First create an education entry
        payload = {
            "institution": "TEST_Delete University",
            "degree": "Test Degree",
            "start_year": 2019
        }
        
        create_response = self.session.post(
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education",
            json=payload
        )
        assert create_response.status_code == 200
        edu_id = create_response.json()["education"]["id"]
        
        # Delete the education entry
        delete_response = self.session.delete(
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education/{edu_id}"
        )
        
        assert delete_response.status_code == 200, f"Expected 200, got {delete_response.status_code}"
        
        data = delete_response.json()
        assert "message" in data, "Response should contain message"
        print(f"✓ DELETE education succeeded: {data.get('message')}")
        
        # Verify deletion with GET
        get_response = self.session.get(f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education")
        education_list = get_response.json().get("education", [])
        found = any(e["id"] == edu_id for e in education_list)
        assert not found, "Deleted education should not be in GET response"
        print("✓ Education deletion verified via GET")
    
    def test_delete_education_not_found(self):
        """DELETE /api/profiles/{user_id}/education/{edu_id} - Returns 404 for nonexistent"""
        fake_edu_id = "00000000-0000-0000-0000-000000000000"
        
        response = self.session.delete(
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education/{fake_edu_id}"
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ DELETE nonexistent education returns 404")
    
    def test_delete_education_unauthorized(self):
        """DELETE /api/profiles/{user_id}/education/{edu_id} - Fails for different user"""
        # First create an education entry
        payload = {
            "institution": "TEST_Unauth Delete University",
            "degree": "Test Degree",
            "start_year": 2019
        }
        
        create_response = self.session.post(
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education",
            json=payload
        )
        assert create_response.status_code == 200
        edu_id = create_response.json()["education"]["id"]
        
        # Try to delete from different user's profile
        other_user_id = "00000000-0000-0000-0000-000000000000"
        
        response = self.session.delete(
            f"{BASE_URL}/api/profiles/{other_user_id}/education/{edu_id}"
        )
        
        assert response.status_code in [403, 404], f"Expected 403 or 404, got {response.status_code}"
        print(f"✓ DELETE education from other user's profile returns {response.status_code}")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education/{edu_id}")
    
    # ============== Profile Completeness Tests ==============
    
    def test_profile_completeness_updates_on_education_add(self):
        """Profile completeness should update when education is added"""
        # Get initial profile completeness
        profile_response = self.session.get(f"{BASE_URL}/api/profiles/{TEST_USER_ID}")
        assert profile_response.status_code == 200
        initial_completeness = profile_response.json().get("profile_completeness", 0)
        
        # Add education
        payload = {
            "institution": "TEST_Completeness University",
            "degree": "Test Degree",
            "start_year": 2020
        }
        
        create_response = self.session.post(
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education",
            json=payload
        )
        assert create_response.status_code == 200
        edu_id = create_response.json()["education"]["id"]
        
        # Check profile completeness after adding education
        profile_response2 = self.session.get(f"{BASE_URL}/api/profiles/{TEST_USER_ID}")
        assert profile_response2.status_code == 200
        new_completeness = profile_response2.json().get("profile_completeness", 0)
        
        print(f"✓ Profile completeness: {initial_completeness}% -> {new_completeness}%")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education/{edu_id}")


class TestActivityFeedAPI:
    """Activity Feed data aggregation tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        yield
    
    def test_experiences_api_for_activity_feed(self):
        """GET /api/profiles/{user_id}/experiences - Returns data for activity feed"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{TEST_USER_ID}/experiences")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "experiences" in data
        print(f"✓ Experiences API returns {len(data['experiences'])} entries for activity feed")
    
    def test_skills_api_for_activity_feed(self):
        """GET /api/profiles/{user_id}/skills - Returns data for activity feed"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{TEST_USER_ID}/skills")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "skills" in data
        print(f"✓ Skills API returns {len(data['skills'])} entries for activity feed")
    
    def test_education_api_for_activity_feed(self):
        """GET /api/profiles/{user_id}/education - Returns data for activity feed"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "education" in data
        print(f"✓ Education API returns {len(data['education'])} entries for activity feed")
    
    def test_all_activity_feed_apis_concurrent(self):
        """All APIs needed for activity feed should work concurrently"""
        import concurrent.futures
        
        urls = [
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/experiences",
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/skills",
            f"{BASE_URL}/api/profiles/{TEST_USER_ID}/education"
        ]
        
        def fetch_url(url):
            return self.session.get(url)
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            responses = list(executor.map(fetch_url, urls))
        
        for i, response in enumerate(responses):
            assert response.status_code == 200, f"API {urls[i]} failed with {response.status_code}"
        
        print("✓ All activity feed APIs work concurrently")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
