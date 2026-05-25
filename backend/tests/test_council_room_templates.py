"""
Test Council Room Templates API
Tests the 8 sector-aligned action plan templates (7 sectors A-G + custom)
"""
import pytest
import requests
import os
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = "alexandra.chen@gcnleader.com"
PASSWORD = TEST_USER_PASSWORD

class TestCouncilRoomTemplates:
    """Test the GET /api/council-rooms/templates endpoint"""
    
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
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
    
    def test_templates_endpoint_returns_200(self):
        """Test that templates endpoint returns 200 OK"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: Templates endpoint returns 200")
    
    def test_templates_returns_8_templates(self):
        """Test that exactly 8 templates are returned (7 sectors + custom)"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        assert response.status_code == 200
        
        data = response.json()
        templates = data.get("templates", {})
        
        assert len(templates) == 8, f"Expected 8 templates, got {len(templates)}"
        print(f"PASS: Returns 8 templates: {list(templates.keys())}")
    
    def test_arts_entertainment_template(self):
        """Test arts_entertainment template has sector 'A' and correct structure"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        templates = response.json().get("templates", {})
        
        template = templates.get("arts_entertainment")
        assert template is not None, "arts_entertainment template not found"
        assert template.get("sector") == "A", f"Expected sector 'A', got {template.get('sector')}"
        assert template.get("name") == "Arts & Entertainment Initiative"
        assert len(template.get("phases", [])) == 4, "Expected 4 phases"
        
        # Check phase names
        phase_names = [p["name"] for p in template["phases"]]
        assert "Creative Vision" in phase_names
        assert "Program Development" in phase_names
        assert "Creative Launch" in phase_names
        assert "Cultural Impact" in phase_names
        print("PASS: arts_entertainment template has sector 'A' and 4 phases")
    
    def test_business_commerce_template(self):
        """Test business_commerce template has sector 'B' and correct structure"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        templates = response.json().get("templates", {})
        
        template = templates.get("business_commerce")
        assert template is not None, "business_commerce template not found"
        assert template.get("sector") == "B", f"Expected sector 'B', got {template.get('sector')}"
        assert template.get("name") == "Business & Commerce Initiative"
        assert len(template.get("phases", [])) == 4, "Expected 4 phases"
        
        phase_names = [p["name"] for p in template["phases"]]
        assert "Market Analysis" in phase_names
        assert "Strategy & Partnerships" in phase_names
        assert "Implementation" in phase_names
        assert "Sustainable Growth" in phase_names
        print("PASS: business_commerce template has sector 'B' and 4 phases")
    
    def test_church_spirituality_template(self):
        """Test church_spirituality template has sector 'C' and correct structure"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        templates = response.json().get("templates", {})
        
        template = templates.get("church_spirituality")
        assert template is not None, "church_spirituality template not found"
        assert template.get("sector") == "C", f"Expected sector 'C', got {template.get('sector')}"
        assert template.get("name") == "Church & Spirituality Initiative"
        assert len(template.get("phases", [])) == 4, "Expected 4 phases"
        
        phase_names = [p["name"] for p in template["phases"]]
        assert "Community Discernment" in phase_names
        assert "Ministry Development" in phase_names
        assert "Active Ministry" in phase_names
        assert "Kingdom Impact" in phase_names
        print("PASS: church_spirituality template has sector 'C' and 4 phases")
    
    def test_healthcare_medical_template(self):
        """Test healthcare_medical template has sector 'D' and correct structure"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        templates = response.json().get("templates", {})
        
        template = templates.get("healthcare_medical")
        assert template is not None, "healthcare_medical template not found"
        assert template.get("sector") == "D", f"Expected sector 'D', got {template.get('sector')}"
        assert template.get("name") == "Healthcare & Medical Initiative"
        assert len(template.get("phases", [])) == 4, "Expected 4 phases"
        
        phase_names = [p["name"] for p in template["phases"]]
        assert "Health Assessment" in phase_names
        assert "Resource Mobilization" in phase_names
        assert "Active Care" in phase_names
        assert "Health Systems" in phase_names
        print("PASS: healthcare_medical template has sector 'D' and 4 phases")
    
    def test_education_academia_template(self):
        """Test education_academia template has sector 'E' and correct structure"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        templates = response.json().get("templates", {})
        
        template = templates.get("education_academia")
        assert template is not None, "education_academia template not found"
        assert template.get("sector") == "E", f"Expected sector 'E', got {template.get('sector')}"
        assert template.get("name") == "Education & Academia Initiative"
        assert len(template.get("phases", [])) == 4, "Expected 4 phases"
        
        phase_names = [p["name"] for p in template["phases"]]
        assert "Educational Assessment" in phase_names
        assert "Curriculum Development" in phase_names
        assert "Pilot Programs" in phase_names
        assert "Educational Scale" in phase_names
        print("PASS: education_academia template has sector 'E' and 4 phases")
    
    def test_family_community_template(self):
        """Test family_community template has sector 'F' and correct structure"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        templates = response.json().get("templates", {})
        
        template = templates.get("family_community")
        assert template is not None, "family_community template not found"
        assert template.get("sector") == "F", f"Expected sector 'F', got {template.get('sector')}"
        assert template.get("name") == "Family & Community Initiative"
        assert len(template.get("phases", [])) == 4, "Expected 4 phases"
        
        phase_names = [p["name"] for p in template["phases"]]
        assert "Community Needs" in phase_names
        assert "Program Design" in phase_names
        assert "Community Engagement" in phase_names
        assert "Thriving Communities" in phase_names
        print("PASS: family_community template has sector 'F' and 4 phases")
    
    def test_government_law_template(self):
        """Test government_law template has sector 'G' and correct structure"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        templates = response.json().get("templates", {})
        
        template = templates.get("government_law")
        assert template is not None, "government_law template not found"
        assert template.get("sector") == "G", f"Expected sector 'G', got {template.get('sector')}"
        assert template.get("name") == "Government & Law Initiative"
        assert len(template.get("phases", [])) == 4, "Expected 4 phases"
        
        phase_names = [p["name"] for p in template["phases"]]
        assert "Policy Analysis" in phase_names
        assert "Policy Development" in phase_names
        assert "Implementation" in phase_names
        assert "Governance Impact" in phase_names
        print("PASS: government_law template has sector 'G' and 4 phases")
    
    def test_custom_template(self):
        """Test custom template has sector null and empty phases"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        templates = response.json().get("templates", {})
        
        template = templates.get("custom")
        assert template is not None, "custom template not found"
        assert template.get("sector") is None, f"Expected sector None, got {template.get('sector')}"
        assert template.get("name") == "Custom Action Plan"
        assert len(template.get("phases", [])) == 0, "Expected 0 phases for custom"
        print("PASS: custom template has sector null and empty phases")
    
    def test_all_templates_have_required_fields(self):
        """Test all templates have name, description, sector, icon, and phases fields"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        templates = response.json().get("templates", {})
        
        required_fields = ["name", "description", "sector", "icon", "phases"]
        
        for template_id, template in templates.items():
            for field in required_fields:
                assert field in template, f"Template {template_id} missing field: {field}"
        
        print("PASS: All templates have required fields (name, description, sector, icon, phases)")
    
    def test_each_phase_has_tasks(self):
        """Test each phase in sector templates has tasks"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/templates")
        templates = response.json().get("templates", {})
        
        sector_templates = [k for k in templates.keys() if k != "custom"]
        
        for template_id in sector_templates:
            template = templates[template_id]
            for phase in template.get("phases", []):
                assert "tasks" in phase, f"Phase {phase.get('name')} in {template_id} missing tasks"
                assert len(phase["tasks"]) > 0, f"Phase {phase.get('name')} in {template_id} has no tasks"
        
        print("PASS: All sector template phases have tasks")


class TestCouncilRoomCreationWithTemplate:
    """Test creating council rooms with different templates"""
    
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
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
    
    def test_create_council_room_with_arts_template(self):
        """Test creating a council room with arts_entertainment template"""
        response = self.session.post(f"{BASE_URL}/api/council-rooms", json={
            "title": "TEST_Arts Initiative 2026",
            "description": "Testing arts template",
            "template_id": "arts_entertainment"
        })
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("action_plan") is not None, "Action plan should be created"
        assert data["action_plan"].get("template_id") == "arts_entertainment"
        assert len(data["action_plan"].get("phases", [])) == 4
        
        # Verify first phase is in_progress
        phases = data["action_plan"]["phases"]
        assert phases[0]["status"] == "in_progress"
        assert phases[1]["status"] == "pending"
        
        print("PASS: Council room created with arts_entertainment template and 4 phases")
    
    def test_create_council_room_with_business_template(self):
        """Test creating a council room with business_commerce template"""
        response = self.session.post(f"{BASE_URL}/api/council-rooms", json={
            "title": "TEST_Business Initiative 2026",
            "description": "Testing business template",
            "template_id": "business_commerce"
        })
        
        assert response.status_code == 200
        
        data = response.json()
        assert data["action_plan"]["template_id"] == "business_commerce"
        assert len(data["action_plan"]["phases"]) == 4
        
        # Check phase names
        phase_names = [p["name"] for p in data["action_plan"]["phases"]]
        assert "Market Analysis" in phase_names
        
        print("PASS: Council room created with business_commerce template")
    
    def test_create_council_room_with_custom_template(self):
        """Test creating a council room with custom template (no phases)"""
        response = self.session.post(f"{BASE_URL}/api/council-rooms", json={
            "title": "TEST_Custom Initiative 2026",
            "description": "Testing custom template",
            "template_id": "custom"
        })
        
        assert response.status_code == 200
        
        data = response.json()
        # Custom template should not create action plan
        assert data.get("action_plan") is None, "Custom template should not create action plan"
        
        print("PASS: Council room created with custom template (no action plan)")
    
    def test_create_council_room_with_healthcare_template(self):
        """Test creating a council room with healthcare_medical template"""
        response = self.session.post(f"{BASE_URL}/api/council-rooms", json={
            "title": "TEST_Healthcare Initiative 2026",
            "description": "Testing healthcare template",
            "template_id": "healthcare_medical"
        })
        
        assert response.status_code == 200
        
        data = response.json()
        assert data["action_plan"]["template_id"] == "healthcare_medical"
        assert data["action_plan"]["template_name"] == "Healthcare & Medical Initiative"
        
        # Verify tasks exist in phases
        for phase in data["action_plan"]["phases"]:
            assert len(phase["tasks"]) > 0, f"Phase {phase['name']} should have tasks"
            for task in phase["tasks"]:
                assert "id" in task
                assert "title" in task
                assert task["completed"] == False
        
        print("PASS: Council room created with healthcare_medical template with tasks")


class TestCouncilRoomRoles:
    """Test the GET /api/council-rooms/roles endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
    
    def test_roles_endpoint_returns_200(self):
        """Test that roles endpoint returns 200 OK"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/roles")
        assert response.status_code == 200
        print("PASS: Roles endpoint returns 200")
    
    def test_roles_returns_5_roles(self):
        """Test that 5 member roles are returned"""
        response = self.session.get(f"{BASE_URL}/api/council-rooms/roles")
        roles = response.json().get("roles", {})
        
        assert len(roles) == 5, f"Expected 5 roles, got {len(roles)}"
        
        expected_roles = ["leader", "facilitator", "expert", "contributor", "observer"]
        for role in expected_roles:
            assert role in roles, f"Missing role: {role}"
        
        print(f"PASS: Returns 5 roles: {list(roles.keys())}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
