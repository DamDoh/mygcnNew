"""
Test Council Rooms API Endpoints
Tests for the enhanced Council Rooms feature including:
- Council Rooms CRUD operations
- Action Plan templates
- Member management with roles
- Decision creation and voting
- Task completion
- Impact metrics
"""
import pytest
import requests
import os
import uuid
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

# Test credentials from environment variables
TEST_USER_EMAIL = os.environ.get('TEST_USER_EMAIL', 'alexandra.chen@gcnleader.com')
TEST_USER_PASSWORD = TEST_USER_PASSWORD

# Test council room ID from environment
TEST_COUNCIL_ROOM_ID = os.environ.get('TEST_COUNCIL_ROOM_ID', '269f76c2-9cb9-4410-a2b2-ab7f9dee1c4f')


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for test user"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_USER_EMAIL,
        "password": TEST_USER_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip(f"Authentication failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Get headers with auth token"""
    return {
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    }


class TestCouncilRoomsTemplates:
    """Test Action Plan Templates endpoint"""
    
    def test_get_templates(self, auth_headers):
        """GET /api/council-rooms/templates - Returns available templates"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/templates", headers=auth_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "templates" in data
        templates = data["templates"]
        
        # Verify expected templates exist
        expected_templates = ["climate_action", "health_crisis", "education_reform", "economic_development", "humanitarian_aid", "custom"]
        for template_id in expected_templates:
            assert template_id in templates, f"Missing template: {template_id}"
        
        # Verify template structure
        climate_template = templates.get("climate_action", {})
        assert "name" in climate_template
        assert climate_template["name"] == "Climate Action Initiative"
        assert "phases" in climate_template
        assert len(climate_template["phases"]) == 4  # 4 phases in climate action template
        
        print(f"PASS: GET /api/council-rooms/templates - Found {len(templates)} templates")


class TestCouncilRoomsRoles:
    """Test Member Roles endpoint"""
    
    def test_get_roles(self, auth_headers):
        """GET /api/council-rooms/roles - Returns available member roles"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/roles", headers=auth_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "roles" in data
        roles = data["roles"]
        
        # Verify expected roles exist
        expected_roles = ["leader", "facilitator", "expert", "contributor", "observer"]
        for role_id in expected_roles:
            assert role_id in roles, f"Missing role: {role_id}"
        
        # Verify role structure
        leader_role = roles.get("leader", {})
        assert leader_role.get("name") == "Chamber Leader"
        assert "permissions" in leader_role
        assert "manage_members" in leader_role["permissions"]
        
        print(f"PASS: GET /api/council-rooms/roles - Found {len(roles)} roles")


class TestCouncilRoomsList:
    """Test Council Rooms list endpoint"""
    
    def test_get_council_rooms_list(self, auth_headers):
        """GET /api/council-rooms - Returns user's council rooms"""
        response = requests.get(f"{BASE_URL}/api/council-rooms", headers=auth_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "council_rooms" in data
        rooms = data["council_rooms"]
        
        # Should have at least the test room
        assert len(rooms) >= 1, "Expected at least 1 council room"
        
        # Find the test room
        test_room = next((r for r in rooms if r.get("id") == TEST_COUNCIL_ROOM_ID), None)
        assert test_room is not None, f"Test room {TEST_COUNCIL_ROOM_ID} not found"
        
        # Verify room structure
        assert "title" in test_room
        assert "status" in test_room
        assert "members" in test_room
        
        print(f"PASS: GET /api/council-rooms - Found {len(rooms)} council rooms")
    
    def test_get_council_rooms_requires_auth(self):
        """GET /api/council-rooms - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/council-rooms")
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: GET /api/council-rooms - Requires authentication (401)")


class TestCouncilRoomDetail:
    """Test Council Room detail endpoint"""
    
    def test_get_council_room_detail(self, auth_headers):
        """GET /api/council-rooms/{room_id} - Returns room with full details"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{TEST_COUNCIL_ROOM_ID}", headers=auth_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        room = response.json()
        
        # Verify basic fields
        assert room.get("id") == TEST_COUNCIL_ROOM_ID
        assert "title" in room
        assert "status" in room
        assert "members" in room
        assert "messages" in room
        
        # Verify action plan structure (should have template)
        action_plan = room.get("action_plan")
        if action_plan:
            assert "template_id" in action_plan or "template_name" in action_plan
            if action_plan.get("phases"):
                phase = action_plan["phases"][0]
                assert "id" in phase
                assert "name" in phase
                assert "tasks" in phase
        
        # Verify members_details populated
        assert "members_details" in room
        
        # Verify encryption key exists
        assert "encryption_key" in room
        
        print(f"PASS: GET /api/council-rooms/{TEST_COUNCIL_ROOM_ID} - Room detail loaded with {len(room.get('members', []))} members")
    
    def test_get_council_room_not_found(self, auth_headers):
        """GET /api/council-rooms/{room_id} - Returns 404 for invalid room"""
        fake_id = str(uuid.uuid4())
        response = requests.get(f"{BASE_URL}/api/council-rooms/{fake_id}", headers=auth_headers)
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("PASS: GET /api/council-rooms/{invalid_id} - Returns 404")


class TestCouncilRoomCreation:
    """Test Council Room creation"""
    
    def test_create_council_room_with_template(self, auth_headers):
        """POST /api/council-rooms - Creates room with action plan template"""
        room_data = {
            "title": f"TEST_Council_Room_{uuid.uuid4().hex[:8]}",
            "description": "Test council room for automated testing",
            "objective": "Test the council room creation flow",
            "template_id": "health_crisis"
        }
        
        response = requests.post(f"{BASE_URL}/api/council-rooms", json=room_data, headers=auth_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        room = response.json()
        
        # Verify room created
        assert "id" in room
        assert room.get("title") == room_data["title"]
        assert room.get("status") == "active"
        
        # Verify action plan from template
        action_plan = room.get("action_plan")
        assert action_plan is not None, "Action plan should be created from template"
        assert action_plan.get("template_id") == "health_crisis"
        assert action_plan.get("template_name") == "Health Crisis Response"
        assert len(action_plan.get("phases", [])) == 4  # Health crisis has 4 phases
        
        # Verify creator is leader
        members = room.get("members", [])
        assert len(members) == 1
        assert members[0].get("role") == "leader"
        
        # Verify impact metrics initialized
        metrics = room.get("impact_metrics")
        assert metrics is not None
        assert metrics.get("people_reached") == 0
        
        print(f"PASS: POST /api/council-rooms - Created room with Health Crisis template")
        
        # Store room ID for cleanup
        return room.get("id")
    
    def test_create_council_room_custom(self, auth_headers):
        """POST /api/council-rooms - Creates room without template (custom)"""
        room_data = {
            "title": f"TEST_Custom_Room_{uuid.uuid4().hex[:8]}",
            "description": "Custom council room without template",
            "template_id": "custom"
        }
        
        response = requests.post(f"{BASE_URL}/api/council-rooms", json=room_data, headers=auth_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        room = response.json()
        
        # Custom template should have no phases
        action_plan = room.get("action_plan")
        assert action_plan is None or len(action_plan.get("phases", [])) == 0
        
        print("PASS: POST /api/council-rooms - Created custom room without template")


class TestCouncilRoomMessages:
    """Test Council Room messaging"""
    
    def test_post_message(self, auth_headers):
        """POST /api/council-rooms/{room_id}/messages - Posts a message"""
        message_data = {
            "content": f"Test message from automated testing - {uuid.uuid4().hex[:8]}",
            "encrypted": False
        }
        
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/{TEST_COUNCIL_ROOM_ID}/messages",
            json=message_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data
        message = data["message"]
        
        assert "id" in message
        assert message.get("content") == message_data["content"]
        assert "user_id" in message
        assert "user_name" in message
        assert "created_at" in message
        
        print(f"PASS: POST /api/council-rooms/{TEST_COUNCIL_ROOM_ID}/messages - Message posted")


class TestCouncilRoomDecisions:
    """Test Council Room decision and voting"""
    
    def test_create_decision(self, auth_headers):
        """POST /api/council-rooms/{room_id}/decisions - Creates a decision"""
        decision_data = {
            "title": f"TEST_Decision_{uuid.uuid4().hex[:8]}",
            "description": "Test decision for automated testing",
            "decision_type": "approval",
            "options": ["Approve", "Reject", "Abstain"]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/{TEST_COUNCIL_ROOM_ID}/decisions",
            json=decision_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "decision" in data
        decision = data["decision"]
        
        assert "id" in decision
        assert decision.get("title") == decision_data["title"]
        assert decision.get("status") == "open"
        assert decision.get("options") == decision_data["options"]
        
        print(f"PASS: POST /api/council-rooms/{TEST_COUNCIL_ROOM_ID}/decisions - Decision created")
        
        return decision.get("id")
    
    def test_vote_on_decision(self, auth_headers):
        """POST /api/council-rooms/{room_id}/decisions/{decision_id}/vote - Casts a vote"""
        # First create a decision
        decision_data = {
            "title": f"TEST_Vote_Decision_{uuid.uuid4().hex[:8]}",
            "description": "Decision for vote testing",
            "options": ["Approve", "Reject", "Abstain"]
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/council-rooms/{TEST_COUNCIL_ROOM_ID}/decisions",
            json=decision_data,
            headers=auth_headers
        )
        
        assert create_response.status_code == 200
        decision_id = create_response.json()["decision"]["id"]
        
        # Now vote on it
        vote_data = {
            "choice": "Approve",
            "comment": "Test vote"
        }
        
        vote_response = requests.post(
            f"{BASE_URL}/api/council-rooms/{TEST_COUNCIL_ROOM_ID}/decisions/{decision_id}/vote",
            json=vote_data,
            headers=auth_headers
        )
        
        assert vote_response.status_code == 200, f"Expected 200, got {vote_response.status_code}: {vote_response.text}"
        
        data = vote_response.json()
        assert "vote" in data
        vote = data["vote"]
        
        assert vote.get("choice") == "Approve"
        assert "user_id" in vote
        assert "voted_at" in vote
        
        print(f"PASS: POST /api/council-rooms/{TEST_COUNCIL_ROOM_ID}/decisions/{decision_id}/vote - Vote recorded")


class TestCouncilRoomActionPlan:
    """Test Action Plan task management"""
    
    def test_toggle_task_completion(self, auth_headers):
        """PATCH /api/council-rooms/{room_id}/action-plan/tasks/{task_id} - Toggles task completion"""
        # First get the room to find a task
        room_response = requests.get(f"{BASE_URL}/api/council-rooms/{TEST_COUNCIL_ROOM_ID}", headers=auth_headers)
        assert room_response.status_code == 200
        
        room = room_response.json()
        action_plan = room.get("action_plan")
        
        if not action_plan or not action_plan.get("phases"):
            pytest.skip("No action plan with phases in test room")
        
        # Find a task to toggle
        task_id = None
        for phase in action_plan.get("phases", []):
            for task in phase.get("tasks", []):
                task_id = task.get("id")
                break
            if task_id:
                break
        
        if not task_id:
            pytest.skip("No tasks found in action plan")
        
        # Toggle task completion
        task_data = {"completed": True}
        
        response = requests.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_COUNCIL_ROOM_ID}/action-plan/tasks/{task_id}",
            json=task_data,
            headers=auth_headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("message") == "Task updated"
        
        print(f"PASS: PATCH /api/council-rooms/{TEST_COUNCIL_ROOM_ID}/action-plan/tasks/{task_id} - Task toggled")


class TestLegacyWarRoomsEndpoints:
    """Test legacy war-rooms endpoints still work"""
    
    def test_legacy_get_war_rooms(self, auth_headers):
        """GET /api/war-rooms - Legacy endpoint returns council rooms"""
        response = requests.get(f"{BASE_URL}/api/war-rooms", headers=auth_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "council_rooms" in data
        
        print("PASS: GET /api/war-rooms - Legacy endpoint works")
    
    def test_legacy_get_war_room_detail(self, auth_headers):
        """GET /api/war-rooms/{room_id} - Legacy endpoint returns room detail"""
        response = requests.get(f"{BASE_URL}/api/war-rooms/{TEST_COUNCIL_ROOM_ID}", headers=auth_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        room = response.json()
        assert room.get("id") == TEST_COUNCIL_ROOM_ID
        
        print(f"PASS: GET /api/war-rooms/{TEST_COUNCIL_ROOM_ID} - Legacy endpoint works")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
