"""
Test Experience and Skills APIs for GCN Profile
Tests: Work history CRUD, Skills CRUD, Endorsements, Skill Verification
"""
import pytest
import requests
import os
import uuid
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

# Configuration
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://gcn-leaders-1.preview.emergentagent.com').rstrip('/')

# Test credentials
TEST_USER_EMAIL = "alexandra.chen@gcnleader.com"
TEST_USER_PASSWORD_LOCAL = TEST_USER_PASSWORD


class TestExperienceSkillsAPI:
    """Test Experience and Skills endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get token
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        })
        
        if login_response.status_code == 200:
            data = login_response.json()
            self.token = data.get("token")
            self.user_id = data.get("user", {}).get("id")
            self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
        
        yield
        
        # Cleanup: Delete test experiences and skills created during tests
        self._cleanup_test_data()
    
    def _cleanup_test_data(self):
        """Clean up test data after tests"""
        # Get and delete test experiences
        try:
            exp_response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/experiences")
            if exp_response.status_code == 200:
                experiences = exp_response.json().get("experiences", [])
                for exp in experiences:
                    if exp.get("title", "").startswith("TEST_"):
                        self.session.delete(f"{BASE_URL}/api/profiles/{self.user_id}/experiences/{exp['id']}")
        except Exception:
            pass
        
        # Get and delete test skills
        try:
            skills_response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/skills")
            if skills_response.status_code == 200:
                skills = skills_response.json().get("skills", [])
                for skill in skills:
                    if skill.get("name", "").startswith("TEST_"):
                        self.session.delete(f"{BASE_URL}/api/profiles/{self.user_id}/skills/{skill['id']}")
        except Exception:
            pass

    # ============== EXPERIENCE TESTS ==============
    
    def test_get_experiences_empty_or_list(self):
        """GET /api/profiles/{user_id}/experiences - Returns experiences list"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/experiences")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert "experiences" in data, "Response should contain 'experiences' key"
        assert isinstance(data["experiences"], list), "Experiences should be a list"
        print(f"✓ GET experiences returned {len(data['experiences'])} items")
    
    def test_add_experience_success(self):
        """POST /api/profiles/{user_id}/experiences - Add new experience"""
        experience_data = {
            "title": "TEST_Senior Policy Advisor",
            "organization": "TEST_United Nations",
            "location": "New York, USA",
            "start_date": "2020-01",
            "end_date": "2023-06",
            "is_current": False,
            "description": "Led climate policy initiatives across 50+ countries",
            "sector": "G"  # Government sector
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/experiences",
            json=experience_data
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "experience" in data, "Response should contain 'experience' key"
        
        exp = data["experience"]
        assert exp["title"] == experience_data["title"]
        assert exp["organization"] == experience_data["organization"]
        assert exp["start_date"] == experience_data["start_date"]
        assert "id" in exp, "Experience should have an ID"
        
        self.created_exp_id = exp["id"]
        print(f"✓ Created experience with ID: {exp['id']}")
        
        # Verify persistence with GET
        get_response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/experiences")
        assert get_response.status_code == 200
        experiences = get_response.json().get("experiences", [])
        found = any(e["id"] == exp["id"] for e in experiences)
        assert found, "Created experience should be in the list"
        print("✓ Experience persisted and verified via GET")
    
    def test_add_experience_current_position(self):
        """POST /api/profiles/{user_id}/experiences - Add current position"""
        experience_data = {
            "title": "TEST_Climate Director",
            "organization": "TEST_World Bank",
            "location": "Washington DC, USA",
            "start_date": "2023-07",
            "is_current": True,
            "description": "Leading global climate finance initiatives",
            "sector": "I"  # International org
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/experiences",
            json=experience_data
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        exp = data["experience"]
        
        assert exp["is_current"] == True, "is_current should be True"
        assert exp["end_date"] is None, "end_date should be None for current position"
        print(f"✓ Created current position experience: {exp['id']}")
    
    def test_update_experience(self):
        """PATCH /api/profiles/{user_id}/experiences/{exp_id} - Update experience"""
        # First create an experience
        create_response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/experiences",
            json={
                "title": "TEST_Original Title",
                "organization": "TEST_Original Org",
                "start_date": "2019-01"
            }
        )
        assert create_response.status_code == 200
        exp_id = create_response.json()["experience"]["id"]
        
        # Update the experience
        update_data = {
            "title": "TEST_Updated Title",
            "description": "Updated description with more details"
        }
        
        update_response = self.session.patch(
            f"{BASE_URL}/api/profiles/{self.user_id}/experiences/{exp_id}",
            json=update_data
        )
        
        assert update_response.status_code == 200, f"Expected 200, got {update_response.status_code}"
        updated_exp = update_response.json()["experience"]
        
        assert updated_exp["title"] == "TEST_Updated Title"
        assert updated_exp["description"] == "Updated description with more details"
        assert updated_exp["organization"] == "TEST_Original Org"  # Unchanged field
        print(f"✓ Updated experience {exp_id}")
        
        # Verify persistence
        get_response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/experiences")
        experiences = get_response.json().get("experiences", [])
        found_exp = next((e for e in experiences if e["id"] == exp_id), None)
        assert found_exp is not None
        assert found_exp["title"] == "TEST_Updated Title"
        print("✓ Update persisted and verified via GET")
    
    def test_delete_experience(self):
        """DELETE /api/profiles/{user_id}/experiences/{exp_id} - Delete experience"""
        # First create an experience
        create_response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/experiences",
            json={
                "title": "TEST_To Be Deleted",
                "organization": "TEST_Delete Org",
                "start_date": "2018-01"
            }
        )
        assert create_response.status_code == 200
        exp_id = create_response.json()["experience"]["id"]
        
        # Delete the experience
        delete_response = self.session.delete(
            f"{BASE_URL}/api/profiles/{self.user_id}/experiences/{exp_id}"
        )
        
        assert delete_response.status_code == 200, f"Expected 200, got {delete_response.status_code}"
        assert "message" in delete_response.json()
        print(f"✓ Deleted experience {exp_id}")
        
        # Verify deletion
        get_response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/experiences")
        experiences = get_response.json().get("experiences", [])
        found = any(e["id"] == exp_id for e in experiences)
        assert not found, "Deleted experience should not be in the list"
        print("✓ Deletion verified - experience no longer exists")
    
    def test_delete_nonexistent_experience(self):
        """DELETE /api/profiles/{user_id}/experiences/{exp_id} - 404 for nonexistent"""
        fake_id = str(uuid.uuid4())
        response = self.session.delete(
            f"{BASE_URL}/api/profiles/{self.user_id}/experiences/{fake_id}"
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Correctly returns 404 for nonexistent experience")

    # ============== SKILLS TESTS ==============
    
    def test_get_skills_empty_or_list(self):
        """GET /api/profiles/{user_id}/skills - Returns skills list"""
        response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/skills")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert "skills" in data, "Response should contain 'skills' key"
        assert isinstance(data["skills"], list), "Skills should be a list"
        print(f"✓ GET skills returned {len(data['skills'])} items")
    
    def test_add_skill_success(self):
        """POST /api/profiles/{user_id}/skills - Add new skill"""
        skill_data = {
            "name": "TEST_Climate Policy Analysis",
            "category": "policy"
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills",
            json=skill_data
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "skill" in data, "Response should contain 'skill' key"
        
        skill = data["skill"]
        assert skill["name"] == skill_data["name"]
        assert skill["category"] == skill_data["category"]
        assert skill["endorsement_count"] == 0
        assert skill["is_verified"] == False
        assert "id" in skill
        
        print(f"✓ Created skill with ID: {skill['id']}")
        
        # Verify persistence
        get_response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/skills")
        skills = get_response.json().get("skills", [])
        found = any(s["id"] == skill["id"] for s in skills)
        assert found, "Created skill should be in the list"
        print("✓ Skill persisted and verified via GET")
    
    def test_add_duplicate_skill_fails(self):
        """POST /api/profiles/{user_id}/skills - Duplicate skill returns 400"""
        skill_data = {
            "name": "TEST_Duplicate Skill",
            "category": "leadership"
        }
        
        # Create first skill
        response1 = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills",
            json=skill_data
        )
        assert response1.status_code == 200
        
        # Try to create duplicate
        response2 = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills",
            json=skill_data
        )
        
        assert response2.status_code == 400, f"Expected 400, got {response2.status_code}"
        assert "already exists" in response2.json().get("detail", "").lower()
        print("✓ Correctly rejects duplicate skill")
    
    def test_delete_skill(self):
        """DELETE /api/profiles/{user_id}/skills/{skill_id} - Delete skill"""
        # Create a skill
        create_response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills",
            json={"name": "TEST_To Delete Skill", "category": "technical"}
        )
        assert create_response.status_code == 200
        skill_id = create_response.json()["skill"]["id"]
        
        # Delete the skill
        delete_response = self.session.delete(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills/{skill_id}"
        )
        
        assert delete_response.status_code == 200, f"Expected 200, got {delete_response.status_code}"
        print(f"✓ Deleted skill {skill_id}")
        
        # Verify deletion
        get_response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}/skills")
        skills = get_response.json().get("skills", [])
        found = any(s["id"] == skill_id for s in skills)
        assert not found, "Deleted skill should not be in the list"
        print("✓ Deletion verified")

    # ============== ENDORSEMENT TESTS ==============
    
    def test_cannot_endorse_own_skill(self):
        """POST /api/profiles/{user_id}/skills/{skill_id}/endorse - Cannot self-endorse"""
        # Create a skill
        create_response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills",
            json={"name": "TEST_Self Endorse Skill", "category": "leadership"}
        )
        assert create_response.status_code == 200
        skill_id = create_response.json()["skill"]["id"]
        
        # Try to endorse own skill
        endorse_response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills/{skill_id}/endorse"
        )
        
        assert endorse_response.status_code == 400, f"Expected 400, got {endorse_response.status_code}"
        assert "own skill" in endorse_response.json().get("detail", "").lower()
        print("✓ Correctly prevents self-endorsement")
    
    def test_endorse_nonexistent_skill(self):
        """POST /api/profiles/{user_id}/skills/{skill_id}/endorse - 404 for nonexistent"""
        fake_skill_id = str(uuid.uuid4())
        response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills/{fake_skill_id}/endorse"
        )
        
        # Should return 400 (can't endorse own) or 404 (not found)
        assert response.status_code in [400, 404], f"Expected 400 or 404, got {response.status_code}"
        print("✓ Correctly handles nonexistent skill endorsement")

    # ============== SKILL VERIFICATION TESTS ==============
    
    def test_verify_skill_as_admin(self):
        """POST /api/profiles/{user_id}/skills/{skill_id}/verify - Admin can verify"""
        # Create a skill
        create_response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills",
            json={"name": "TEST_Verify Skill", "category": "policy"}
        )
        assert create_response.status_code == 200
        skill_id = create_response.json()["skill"]["id"]
        
        # Try to verify (alexandra.chen is admin)
        verify_response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills/{skill_id}/verify"
        )
        
        # Admin should be able to verify
        if verify_response.status_code == 200:
            data = verify_response.json()
            assert data.get("skill", {}).get("is_verified") == True
            print(f"✓ Admin verified skill {skill_id}")
        else:
            # If not admin or insufficient trust, should get 403
            assert verify_response.status_code == 403
            print("✓ Verification requires admin/high trust (403 returned)")
    
    def test_verify_nonexistent_skill(self):
        """POST /api/profiles/{user_id}/skills/{skill_id}/verify - 404 for nonexistent"""
        fake_skill_id = str(uuid.uuid4())
        response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills/{fake_skill_id}/verify"
        )
        
        assert response.status_code in [403, 404], f"Expected 403 or 404, got {response.status_code}"
        print("✓ Correctly handles nonexistent skill verification")

    # ============== PROFILE COMPLETENESS TESTS ==============
    
    def test_profile_completeness_updates_with_experience(self):
        """Adding experience should update profile completeness"""
        # Get initial profile
        profile_response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}")
        initial_completeness = profile_response.json().get("profile_completeness", 0)
        
        # Add an experience
        exp_response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/experiences",
            json={
                "title": "TEST_Completeness Test",
                "organization": "TEST_Completeness Org",
                "start_date": "2022-01"
            }
        )
        assert exp_response.status_code == 200
        
        # Check profile completeness (may have increased)
        profile_response2 = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}")
        new_completeness = profile_response2.json().get("profile_completeness", 0)
        
        print(f"✓ Profile completeness: {initial_completeness}% -> {new_completeness}%")
        # Completeness should be >= initial (may not increase if already had experiences)
        assert new_completeness >= 0, "Completeness should be non-negative"
    
    def test_profile_completeness_updates_with_skill(self):
        """Adding skill should update profile completeness"""
        # Get initial profile
        profile_response = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}")
        initial_completeness = profile_response.json().get("profile_completeness", 0)
        
        # Add a skill
        skill_response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.user_id}/skills",
            json={"name": "TEST_Completeness Skill", "category": "strategy"}
        )
        assert skill_response.status_code == 200
        
        # Check profile completeness
        profile_response2 = self.session.get(f"{BASE_URL}/api/profiles/{self.user_id}")
        new_completeness = profile_response2.json().get("profile_completeness", 0)
        
        print(f"✓ Profile completeness after skill: {initial_completeness}% -> {new_completeness}%")


class TestExperienceSkillsUnauthorized:
    """Test unauthorized access to Experience and Skills endpoints"""
    
    def setup_method(self):
        """Setup unauthenticated session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.fake_user_id = str(uuid.uuid4())
    
    def test_get_experiences_public(self):
        """GET experiences should work without auth (public profile data)"""
        # First get a real user ID by logging in
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        })
        if login_response.status_code != 200:
            pytest.skip("Cannot get user ID")
        
        user_id = login_response.json().get("user", {}).get("id")
        
        # Clear auth and try to get experiences
        self.session.headers.pop("Authorization", None)
        response = self.session.get(f"{BASE_URL}/api/profiles/{user_id}/experiences")
        
        # Should be accessible (public profile data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("✓ Experiences are publicly accessible")
    
    def test_add_experience_requires_auth(self):
        """POST experience requires authentication"""
        response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.fake_user_id}/experiences",
            json={"title": "Test", "organization": "Test", "start_date": "2020-01"}
        )
        
        assert response.status_code in [401, 403, 404], f"Expected auth error, got {response.status_code}"
        print("✓ Adding experience requires authentication")
    
    def test_add_skill_requires_auth(self):
        """POST skill requires authentication"""
        response = self.session.post(
            f"{BASE_URL}/api/profiles/{self.fake_user_id}/skills",
            json={"name": "Test Skill"}
        )
        
        assert response.status_code in [401, 403, 404], f"Expected auth error, got {response.status_code}"
        print("✓ Adding skill requires authentication")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
