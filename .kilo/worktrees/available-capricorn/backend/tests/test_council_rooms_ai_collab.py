"""
Test Council Rooms AI Intelligence and Collaboration Features
- AI endpoints: summary, extract-actions, impact-analysis, recommend-experts, generate-briefing
- Collaboration endpoints: resources, commitments, meetings, progress-report, celebrations
"""
import pytest
import requests
import os
import time
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = os.environ.get("TEST_USER_EMAIL", "alexandra.chen@gcnleader.com")
TEST_PASSWORD = TEST_USER_PASSWORD
TEST_ROOM_ID = "269f76c2-9cb9-4410-a2b2-ab7f9dee1c4f"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip(f"Authentication failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def api_client(auth_token):
    """Authenticated requests session"""
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Authorization": f"Bearer {auth_token}"
    })
    return session


# ============== AI ENDPOINTS TESTS ==============

class TestAIEndpoints:
    """Test AI Intelligence endpoints using GPT-5.2"""
    
    def test_ai_summary_endpoint_exists(self, api_client):
        """Test AI summary endpoint responds (may fail if <3 messages)"""
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/ai/summary",
            json={"message_limit": 50}
        )
        # Either 200 (success) or 400 (not enough messages) is acceptable
        assert response.status_code in [200, 400], f"Unexpected status: {response.status_code} - {response.text}"
        
        if response.status_code == 200:
            data = response.json()
            assert "summary" in data
            assert "message_count" in data
            assert "generated_at" in data
            print(f"AI Summary generated: {len(data['summary'])} chars, {data['message_count']} messages analyzed")
        else:
            data = response.json()
            assert "detail" in data
            print(f"AI Summary skipped: {data['detail']}")
    
    def test_ai_extract_actions_endpoint(self, api_client):
        """Test AI action extraction endpoint"""
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/ai/extract-actions",
            json={"message_limit": 30}
        )
        # May return 200 or 400 depending on message count
        assert response.status_code in [200, 400], f"Unexpected status: {response.status_code}"
        
        if response.status_code == 200:
            data = response.json()
            assert "action_items" in data
            assert "generated_at" in data
            print(f"Extracted {len(data.get('action_items', []))} action items")
    
    def test_ai_impact_analysis_endpoint(self, api_client):
        """Test AI impact analysis endpoint"""
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/ai/impact-analysis"
        )
        assert response.status_code == 200, f"Impact analysis failed: {response.status_code} - {response.text}"
        
        data = response.json()
        assert "impact_analysis" in data
        assert "current_progress" in data
        assert "generated_at" in data
        
        # Verify progress structure
        progress = data["current_progress"]
        assert "tasks_completed" in progress
        assert "total_tasks" in progress
        assert "decisions_made" in progress
        print(f"Impact analysis: {progress['tasks_completed']}/{progress['total_tasks']} tasks, {progress['decisions_made']} decisions")
    
    def test_ai_recommend_experts_endpoint(self, api_client):
        """Test AI expert recommendations endpoint"""
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/ai/recommend-experts"
        )
        assert response.status_code == 200, f"Expert recommendations failed: {response.status_code} - {response.text}"
        
        data = response.json()
        assert "recommendations" in data
        assert "current_sectors" in data
        assert "missing_sectors" in data
        assert "generated_at" in data
        
        print(f"Current sectors: {data['current_sectors']}, Missing: {data['missing_sectors']}")
    
    def test_ai_generate_briefing_endpoint(self, api_client):
        """Test AI briefing generation endpoint"""
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/ai/generate-briefing"
        )
        assert response.status_code == 200, f"Briefing generation failed: {response.status_code} - {response.text}"
        
        data = response.json()
        assert "briefing" in data
        assert "room_title" in data
        assert "team_size" in data
        assert "generated_at" in data
        
        print(f"Briefing generated for '{data['room_title']}' with {data['team_size']} team members")
    
    def test_ai_get_insights_endpoint(self, api_client):
        """Test getting previously generated AI insights"""
        response = api_client.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/ai/insights"
        )
        assert response.status_code == 200, f"Get insights failed: {response.status_code}"
        
        data = response.json()
        assert "insights" in data
        print(f"Found {len(data['insights'])} stored insights")
    
    def test_ai_endpoint_requires_membership(self, api_client):
        """Test AI endpoints require room membership"""
        fake_room_id = "00000000-0000-0000-0000-000000000000"
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{fake_room_id}/ai/summary",
            json={"message_limit": 50}
        )
        assert response.status_code in [403, 404], f"Expected 403/404, got {response.status_code}"


# ============== RESOURCES ENDPOINTS TESTS ==============

class TestResourcesEndpoints:
    """Test Resource Library endpoints"""
    
    def test_get_resources_empty_or_list(self, api_client):
        """Test getting resources from a council room"""
        response = api_client.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/resources"
        )
        assert response.status_code == 200, f"Get resources failed: {response.status_code}"
        
        data = response.json()
        assert "resources" in data
        assert isinstance(data["resources"], list)
        print(f"Found {len(data['resources'])} resources")
    
    def test_add_resource(self, api_client):
        """Test adding a resource to the library"""
        resource_data = {
            "title": "TEST_Resource_Climate_Report",
            "url": "https://example.com/climate-report.pdf",
            "description": "Test climate report for testing",
            "resource_type": "document",
            "category": "research"
        }
        
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/resources",
            json=resource_data
        )
        assert response.status_code == 200, f"Add resource failed: {response.status_code} - {response.text}"
        
        data = response.json()
        assert data["title"] == resource_data["title"]
        assert data["url"] == resource_data["url"]
        assert data["resource_type"] == "document"
        assert data["category"] == "research"
        assert "id" in data
        assert "added_by" in data
        assert "added_at" in data
        
        print(f"Resource created with ID: {data['id']}")
        return data["id"]
    
    def test_get_resources_with_filter(self, api_client):
        """Test filtering resources by category"""
        response = api_client.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/resources?category=research"
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "resources" in data
        # All returned resources should be in research category
        for resource in data["resources"]:
            assert resource["category"] == "research"
        print(f"Found {len(data['resources'])} research resources")
    
    def test_pin_resource(self, api_client):
        """Test pinning a resource (requires leader/facilitator role)"""
        # First create a resource
        resource_data = {
            "title": "TEST_Resource_To_Pin",
            "url": "https://example.com/pin-test.pdf",
            "resource_type": "link",
            "category": "general"
        }
        create_response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/resources",
            json=resource_data
        )
        assert create_response.status_code == 200
        resource_id = create_response.json()["id"]
        
        # Try to pin it
        pin_response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/resources/{resource_id}/pin"
        )
        # May succeed (200) or fail (403) depending on user role
        assert pin_response.status_code in [200, 403], f"Unexpected status: {pin_response.status_code}"
        
        if pin_response.status_code == 200:
            data = pin_response.json()
            assert "pinned" in data
            print(f"Resource pinned: {data['pinned']}")
        else:
            print("Pin failed - user may not be leader/facilitator")
    
    def test_delete_resource(self, api_client):
        """Test deleting a resource"""
        # First create a resource
        resource_data = {
            "title": "TEST_Resource_To_Delete",
            "url": "https://example.com/delete-test.pdf",
            "resource_type": "link",
            "category": "general"
        }
        create_response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/resources",
            json=resource_data
        )
        assert create_response.status_code == 200
        resource_id = create_response.json()["id"]
        
        # Delete it
        delete_response = api_client.delete(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/resources/{resource_id}"
        )
        assert delete_response.status_code == 200, f"Delete failed: {delete_response.status_code}"
        
        data = delete_response.json()
        assert "message" in data
        print(f"Resource deleted: {data['message']}")


# ============== COMMITMENTS ENDPOINTS TESTS ==============

class TestCommitmentsEndpoints:
    """Test Commitment Tracker endpoints"""
    
    def test_get_commitments(self, api_client):
        """Test getting commitments from a council room"""
        response = api_client.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/commitments"
        )
        assert response.status_code == 200, f"Get commitments failed: {response.status_code}"
        
        data = response.json()
        assert "commitments" in data
        assert isinstance(data["commitments"], list)
        print(f"Found {len(data['commitments'])} commitments")
    
    def test_create_commitment(self, api_client):
        """Test creating a new commitment"""
        commitment_data = {
            "title": "TEST_Commitment_Climate_Action",
            "description": "Test commitment for climate action",
            "commitment_type": "action",
            "priority": "high",
            "deadline": "2026-06-30"
        }
        
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/commitments",
            json=commitment_data
        )
        assert response.status_code == 200, f"Create commitment failed: {response.status_code} - {response.text}"
        
        data = response.json()
        assert data["title"] == commitment_data["title"]
        assert data["commitment_type"] == "action"
        assert data["priority"] == "high"
        assert data["status"] == "active"
        assert data["progress"] == 0
        assert "id" in data
        assert "owner_id" in data
        assert "created_at" in data
        
        print(f"Commitment created with ID: {data['id']}")
        return data["id"]
    
    def test_get_commitments_with_status_filter(self, api_client):
        """Test filtering commitments by status"""
        response = api_client.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/commitments?status=active"
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "commitments" in data
        # All returned commitments should be active
        for commitment in data["commitments"]:
            assert commitment["status"] in ["active", "overdue"]  # overdue is also checked
        print(f"Found {len(data['commitments'])} active commitments")
    
    def test_update_commitment_progress(self, api_client):
        """Test updating commitment progress"""
        # First create a commitment
        commitment_data = {
            "title": "TEST_Commitment_To_Update",
            "commitment_type": "resource",
            "priority": "medium"
        }
        create_response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/commitments",
            json=commitment_data
        )
        assert create_response.status_code == 200
        commitment_id = create_response.json()["id"]
        
        # Update progress
        update_response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/commitments/{commitment_id}",
            json={
                "progress": 50,
                "update_note": "Halfway there!"
            }
        )
        assert update_response.status_code == 200, f"Update failed: {update_response.status_code}"
        
        data = update_response.json()
        assert "message" in data
        print(f"Commitment updated: {data['message']}")
    
    def test_complete_commitment(self, api_client):
        """Test completing a commitment"""
        # First create a commitment
        commitment_data = {
            "title": "TEST_Commitment_To_Complete",
            "commitment_type": "connection",
            "priority": "low"
        }
        create_response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/commitments",
            json=commitment_data
        )
        assert create_response.status_code == 200
        commitment_id = create_response.json()["id"]
        
        # Complete it
        complete_response = api_client.patch(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/commitments/{commitment_id}",
            json={
                "status": "completed",
                "update_note": "Done!"
            }
        )
        assert complete_response.status_code == 200
        
        data = complete_response.json()
        assert "updates" in data
        assert data["updates"].get("status") == "completed"
        assert data["updates"].get("progress") == 100
        print("Commitment completed successfully")


# ============== MEETINGS ENDPOINTS TESTS ==============

class TestMeetingsEndpoints:
    """Test Meeting Scheduler endpoints"""
    
    def test_get_meetings(self, api_client):
        """Test getting meetings from a council room"""
        response = api_client.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/meetings"
        )
        assert response.status_code == 200, f"Get meetings failed: {response.status_code}"
        
        data = response.json()
        assert "meetings" in data
        assert isinstance(data["meetings"], list)
        print(f"Found {len(data['meetings'])} meetings")
    
    def test_schedule_meeting(self, api_client):
        """Test scheduling a meeting (requires leader/facilitator role)"""
        meeting_data = {
            "title": "TEST_Meeting_Climate_Discussion",
            "description": "Test meeting for climate discussion",
            "meeting_type": "discussion",
            "scheduled_time": "2026-04-15T14:00:00Z",
            "duration_minutes": 60,
            "timezone": "UTC",
            "location": "Virtual",
            "agenda": ["Welcome", "Discussion", "Action Items"]
        }
        
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/meetings",
            json=meeting_data
        )
        # May succeed (200) or fail (403) depending on user role
        assert response.status_code in [200, 403], f"Unexpected status: {response.status_code}"
        
        if response.status_code == 200:
            data = response.json()
            assert data["title"] == meeting_data["title"]
            assert data["meeting_type"] == "discussion"
            assert data["status"] == "scheduled"
            assert "id" in data
            assert "attendees" in data
            print(f"Meeting scheduled with ID: {data['id']}")
            return data["id"]
        else:
            print("Meeting scheduling failed - user may not be leader/facilitator")
            return None
    
    def test_get_upcoming_meetings(self, api_client):
        """Test getting upcoming meetings only"""
        response = api_client.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/meetings?upcoming_only=true"
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "meetings" in data
        print(f"Found {len(data['meetings'])} upcoming meetings")


# ============== PROGRESS REPORT ENDPOINT TEST ==============

class TestProgressReportEndpoint:
    """Test Progress Report generation"""
    
    def test_generate_progress_report(self, api_client):
        """Test generating a comprehensive progress report"""
        response = api_client.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/progress-report"
        )
        assert response.status_code == 200, f"Progress report failed: {response.status_code}"
        
        data = response.json()
        
        # Verify report structure
        assert "room_title" in data
        assert "template" in data
        assert "generated_at" in data
        assert "overall_progress" in data
        assert "decisions" in data
        assert "commitments" in data
        assert "collaboration" in data
        assert "impact" in data
        
        # Verify overall progress structure
        progress = data["overall_progress"]
        assert "tasks_completed" in progress
        assert "total_tasks" in progress
        assert "percentage" in progress
        assert "phases" in progress
        
        # Verify collaboration stats
        collab = data["collaboration"]
        assert "members" in collab
        assert "messages" in collab
        assert "resources" in collab
        
        print(f"Progress Report for '{data['room_title']}':")
        print(f"  - Tasks: {progress['tasks_completed']}/{progress['total_tasks']} ({progress['percentage']}%)")
        print(f"  - Decisions: {data['decisions']['resolved']}/{data['decisions']['total']} resolved")
        print(f"  - Commitments: {data['commitments']['completed']}/{data['commitments']['total']} completed")
        print(f"  - Members: {collab['members']}, Messages: {collab['messages']}, Resources: {collab['resources']}")


# ============== CELEBRATIONS ENDPOINTS TESTS ==============

class TestCelebrationsEndpoints:
    """Test Milestone Celebrations endpoints"""
    
    def test_get_celebrations(self, api_client):
        """Test getting celebrations from a council room"""
        response = api_client.get(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/celebrations"
        )
        assert response.status_code == 200, f"Get celebrations failed: {response.status_code}"
        
        data = response.json()
        assert "celebrations" in data
        assert isinstance(data["celebrations"], list)
        print(f"Found {len(data['celebrations'])} celebrations")
    
    def test_create_celebration(self, api_client):
        """Test creating a milestone celebration"""
        celebration_data = {
            "title": "TEST_Celebration_Phase_Complete",
            "description": "Test celebration for completing a phase",
            "milestone_type": "phase_complete"
        }
        
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/celebrations",
            json=celebration_data
        )
        assert response.status_code == 200, f"Create celebration failed: {response.status_code}"
        
        data = response.json()
        assert data["title"] == celebration_data["title"]
        assert data["milestone_type"] == "phase_complete"
        assert "id" in data
        assert "created_by" in data
        assert "reactions" in data
        assert "comments" in data
        
        print(f"Celebration created with ID: {data['id']}")
        return data["id"]
    
    def test_react_to_celebration(self, api_client):
        """Test adding a reaction to a celebration"""
        # First create a celebration
        celebration_data = {
            "title": "TEST_Celebration_To_React",
            "milestone_type": "achievement"
        }
        create_response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/celebrations",
            json=celebration_data
        )
        assert create_response.status_code == 200
        celebration_id = create_response.json()["id"]
        
        # React to it
        react_response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/celebrations/{celebration_id}/react",
            json={"emoji": "🎉"}
        )
        assert react_response.status_code == 200
        
        data = react_response.json()
        assert "message" in data
        print(f"Reaction added: {data['message']}")


# ============== AUTHENTICATION TESTS ==============

class TestAuthenticationRequired:
    """Test that endpoints require authentication"""
    
    def test_resources_requires_auth(self):
        """Test resources endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/resources")
        assert response.status_code == 401
    
    def test_commitments_requires_auth(self):
        """Test commitments endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/commitments")
        assert response.status_code == 401
    
    def test_ai_summary_requires_auth(self):
        """Test AI summary endpoint requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/ai/summary",
            json={"message_limit": 50}
        )
        assert response.status_code == 401


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
