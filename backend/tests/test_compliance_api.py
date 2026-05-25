"""
Test Compliance API Endpoints
Tests for Terms of Service, Privacy Policy, Cookie Policy, Acceptable Use Policy
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestCompliancePublicEndpoints:
    """Test public compliance document endpoints (no auth required)"""
    
    def test_get_terms_of_service(self):
        """Test GET /api/compliance/public/terms_of_service"""
        response = requests.get(f"{BASE_URL}/api/compliance/public/terms_of_service")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "id" in data, "Response should contain 'id'"
        assert "title" in data, "Response should contain 'title'"
        assert "content" in data, "Response should contain 'content'"
        assert "version" in data, "Response should contain 'version'"
        assert data["document_type"] == "terms_of_service"
        assert "Terms of Service" in data["title"]
        
        # Check for professional content sections
        content = data["content"]
        assert "Agreement to Terms" in content, "Should contain Agreement to Terms section"
        assert "Eligibility and Account Registration" in content
        assert "User Obligations and Conduct" in content
        assert "Content and Intellectual Property" in content
        print(f"SUCCESS: Terms of Service loaded - Version {data['version']}")
    
    def test_get_privacy_policy(self):
        """Test GET /api/compliance/public/privacy_policy"""
        response = requests.get(f"{BASE_URL}/api/compliance/public/privacy_policy")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["document_type"] == "privacy_policy"
        assert "Privacy Policy" in data["title"]
        
        # Check for professional content sections
        content = data["content"]
        assert "Introduction" in content
        assert "Information We Collect" in content
        assert "How We Use Your Information" in content
        assert "Data Security" in content
        print(f"SUCCESS: Privacy Policy loaded - Version {data['version']}")
    
    def test_get_cookie_policy(self):
        """Test GET /api/compliance/public/cookie_policy"""
        response = requests.get(f"{BASE_URL}/api/compliance/public/cookie_policy")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["document_type"] == "cookie_policy"
        assert "Cookie Policy" in data["title"]
        
        # Check for professional content sections
        content = data["content"]
        assert "What Are Cookies" in content
        assert "How GCN Uses Cookies" in content
        assert "Strictly Necessary Cookies" in content
        print(f"SUCCESS: Cookie Policy loaded - Version {data['version']}")
    
    def test_get_acceptable_use(self):
        """Test GET /api/compliance/public/acceptable_use"""
        response = requests.get(f"{BASE_URL}/api/compliance/public/acceptable_use")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["document_type"] == "acceptable_use"
        assert "Acceptable Use" in data["title"]
        
        # Check for professional content sections
        content = data["content"]
        assert "Purpose" in content
        assert "Prohibited Activities" in content
        assert "Enforcement" in content
        print(f"SUCCESS: Acceptable Use Policy loaded - Version {data['version']}")
    
    def test_get_nonexistent_document(self):
        """Test GET /api/compliance/public/nonexistent returns 404"""
        response = requests.get(f"{BASE_URL}/api/compliance/public/nonexistent_policy")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("SUCCESS: Nonexistent document returns 404")


class TestComplianceFooterLinks:
    """Test footer links endpoint"""
    
    def test_get_footer_links(self):
        """Test GET /api/compliance/footer-links"""
        response = requests.get(f"{BASE_URL}/api/compliance/footer-links")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "links" in data, "Response should contain 'links'"
        print(f"SUCCESS: Footer links endpoint works - {len(data['links'])} links returned")


class TestComplianceBadges:
    """Test compliance badges endpoint"""
    
    def test_get_badges(self):
        """Test GET /api/compliance/badges"""
        response = requests.get(f"{BASE_URL}/api/compliance/badges")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "badges" in data, "Response should contain 'badges'"
        print(f"SUCCESS: Badges endpoint works - {len(data['badges'])} badges returned")


class TestComplianceAuthenticatedEndpoints:
    """Test authenticated compliance endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "leader1@gcn-council.org",
            "password": "GCNDemo123!"
        })
        if response.status_code == 200:
            return response.json().get("token")
        pytest.skip("Authentication failed - skipping authenticated tests")
    
    def test_get_pending_policies(self, auth_token):
        """Test GET /api/compliance/pending"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/compliance/pending", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        print(f"SUCCESS: Pending policies endpoint works - {len(data)} pending policies")
    
    def test_get_user_consents(self, auth_token):
        """Test GET /api/compliance/consents"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/compliance/consents", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "consents" in data, "Response should contain 'consents'"
        assert "total" in data, "Response should contain 'total'"
        print(f"SUCCESS: User consents endpoint works - {data['total']} consents")
    
    def test_check_compliance_status(self, auth_token):
        """Test GET /api/compliance/check"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/compliance/check", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "user_id" in data, "Response should contain 'user_id'"
        assert "is_compliant" in data, "Response should contain 'is_compliant'"
        assert "pending_policies" in data, "Response should contain 'pending_policies'"
        assert "accepted_policies" in data, "Response should contain 'accepted_policies'"
        print(f"SUCCESS: Compliance check works - is_compliant: {data['is_compliant']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
