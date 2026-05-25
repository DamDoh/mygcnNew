"""
P1 Feature Tests for GCN Platform
Tests: Event Create, Pulse AI, Solution Edit, Decline Connection
"""
import pytest
import requests
import os
import uuid
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test user credentials
TEST_USER_A = {
    "email": f"test_user_a_{uuid.uuid4().hex[:8]}@example.com",
    "password": "TestPass123!",
    "full_name": "Test User A",
    "sector": "B",
    "headline": "Business Leader"
}

TEST_USER_B = {
    "email": f"test_user_b_{uuid.uuid4().hex[:8]}@example.com",
    "password": "TestPass123!",
    "full_name": "Test User B",
    "sector": "E",
    "headline": "Education Leader"
}


class TestSetup:
    """Setup tests - register users"""
    
    @pytest.fixture(scope="class")
    def user_a_token(self):
        """Register and get token for User A"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json=TEST_USER_A)
        assert response.status_code == 200, f"Failed to register User A: {response.text}"
        data = response.json()
        assert "token" in data
        return data["token"], data["user"]["id"]
    
    @pytest.fixture(scope="class")
    def user_b_token(self):
        """Register and get token for User B"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json=TEST_USER_B)
        assert response.status_code == 200, f"Failed to register User B: {response.text}"
        data = response.json()
        assert "token" in data
        return data["token"], data["user"]["id"]


class TestEventCreate:
    """Test Event Creation functionality"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get auth token for event tests"""
        user_data = {
            "email": f"test_event_{uuid.uuid4().hex[:8]}@example.com",
            "password": "TestPass123!",
            "full_name": "Event Organizer",
            "sector": "B"
        }
        response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
        assert response.status_code == 200
        return response.json()["token"]
    
    def test_create_event_success(self, auth_token):
        """Test creating an event with all required fields"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        # Set dates in the future
        starts_at = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%dT10:00")
        ends_at = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%dT18:00")
        
        event_data = {
            "title": "Global Climate Strategy Summit 2026",
            "description": "A gathering of leaders to discuss climate action strategies",
            "event_type": "sector_collision",
            "format": "virtual",
            "sector_requirements": ["B", "G"],
            "metric_focus": "economic",
            "max_attendees": 100,
            "virtual_room_url": "https://zoom.us/j/test123",
            "starts_at": starts_at,
            "ends_at": ends_at,
            "is_invitation_only": False
        }
        
        response = requests.post(f"{BASE_URL}/api/events", json=event_data, headers=headers)
        assert response.status_code == 200, f"Failed to create event: {response.text}"
        
        data = response.json()
        assert "id" in data
        assert data["title"] == event_data["title"]
        assert data["description"] == event_data["description"]
        assert data["event_type"] == event_data["event_type"]
        assert data["format"] == event_data["format"]
        assert data["metric_focus"] == event_data["metric_focus"]
        assert data["status"] == "planning"
        
        # Verify event can be retrieved
        get_response = requests.get(f"{BASE_URL}/api/events/{data['id']}", headers=headers)
        assert get_response.status_code == 200
        fetched = get_response.json()
        assert fetched["title"] == event_data["title"]
        
        print(f"✓ Event created successfully with ID: {data['id']}")
        return data["id"]
    
    def test_create_event_physical_format(self, auth_token):
        """Test creating a physical event with location"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        starts_at = (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%dT09:00")
        ends_at = (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%dT17:00")
        
        event_data = {
            "title": "Grand Council Summit",
            "description": "All-sector summit for global transformation",
            "event_type": "grand_council",
            "format": "physical",
            "sector_requirements": [],
            "metric_focus": "political",
            "max_attendees": 500,
            "location_name": "Geneva Convention Center, Switzerland",
            "starts_at": starts_at,
            "ends_at": ends_at,
            "is_invitation_only": True
        }
        
        response = requests.post(f"{BASE_URL}/api/events", json=event_data, headers=headers)
        assert response.status_code == 200, f"Failed to create physical event: {response.text}"
        
        data = response.json()
        assert data["format"] == "physical"
        assert data["location_name"] == event_data["location_name"]
        assert data["is_invitation_only"] == True
        
        print(f"✓ Physical event created successfully with ID: {data['id']}")
    
    def test_create_event_missing_fields(self, auth_token):
        """Test event creation fails with missing required fields"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        # Missing title and description
        event_data = {
            "event_type": "sector_collision",
            "format": "virtual",
            "metric_focus": "economic",
            "starts_at": "2026-03-25T10:00",
            "ends_at": "2026-03-25T18:00"
        }
        
        response = requests.post(f"{BASE_URL}/api/events", json=event_data, headers=headers)
        assert response.status_code == 422, "Should fail with missing required fields"
        print("✓ Event creation correctly fails with missing fields")


class TestPulseAI:
    """Test Pulse AI endpoints"""
    
    @pytest.fixture(scope="class")
    def auth_token(self):
        """Get auth token for pulse tests"""
        user_data = {
            "email": f"test_pulse_{uuid.uuid4().hex[:8]}@example.com",
            "password": "TestPass123!",
            "full_name": "Pulse Tester",
            "sector": "D"
        }
        response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
        assert response.status_code == 200
        return response.json()["token"]
    
    def test_get_pulse_alerts(self, auth_token):
        """Test getting AI pulse alerts"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = requests.get(f"{BASE_URL}/api/pulse/alerts", headers=headers)
        assert response.status_code == 200, f"Failed to get pulse alerts: {response.text}"
        
        data = response.json()
        assert "ai_alerts" in data
        assert "trending_solutions" in data
        
        print(f"✓ Pulse alerts retrieved successfully")
        print(f"  - AI alerts present: {bool(data['ai_alerts'])}")
        print(f"  - Trending solutions count: {len(data.get('trending_solutions', []))}")
    
    def test_get_impact_quests(self, auth_token):
        """Test getting personalized impact quests"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = requests.get(f"{BASE_URL}/api/pulse/quests", headers=headers)
        assert response.status_code == 200, f"Failed to get quests: {response.text}"
        
        data = response.json()
        assert "quests" in data
        
        print(f"✓ Impact quests retrieved successfully")
        print(f"  - Quests present: {bool(data['quests'])}")


class TestSolutionEdit:
    """Test Solution Edit functionality"""
    
    @pytest.fixture(scope="class")
    def auth_data(self):
        """Get auth token and user ID for solution tests"""
        user_data = {
            "email": f"test_solution_{uuid.uuid4().hex[:8]}@example.com",
            "password": "TestPass123!",
            "full_name": "Solution Author",
            "sector": "E"
        }
        response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
        assert response.status_code == 200
        data = response.json()
        return data["token"], data["user"]["id"]
    
    def test_create_and_edit_solution(self, auth_data):
        """Test creating a solution and then editing it"""
        token, user_id = auth_data
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create solution
        solution_data = {
            "title": "Original Solution Title",
            "body": "This is the original solution body with detailed description.",
            "sector_tags": ["E", "D"],
            "metric_category": "intellectual"
        }
        
        create_response = requests.post(f"{BASE_URL}/api/solutions", json=solution_data, headers=headers)
        assert create_response.status_code == 200, f"Failed to create solution: {create_response.text}"
        
        created = create_response.json()
        solution_id = created["id"]
        assert created["title"] == solution_data["title"]
        assert created["body"] == solution_data["body"]
        assert created["created_by"] == user_id
        
        print(f"✓ Solution created with ID: {solution_id}")
        
        # Edit solution
        update_data = {
            "title": "Updated Solution Title",
            "body": "This is the updated solution body with new information and improvements."
        }
        
        update_response = requests.patch(f"{BASE_URL}/api/solutions/{solution_id}", json=update_data, headers=headers)
        assert update_response.status_code == 200, f"Failed to update solution: {update_response.text}"
        
        updated = update_response.json()
        assert updated["title"] == update_data["title"]
        assert updated["body"] == update_data["body"]
        
        print(f"✓ Solution updated successfully")
        
        # Verify changes persisted
        get_response = requests.get(f"{BASE_URL}/api/solutions/{solution_id}", headers=headers)
        assert get_response.status_code == 200
        
        fetched = get_response.json()
        assert fetched["title"] == update_data["title"]
        assert fetched["body"] == update_data["body"]
        
        print(f"✓ Solution changes verified in database")
        return solution_id
    
    def test_edit_solution_sector_tags(self, auth_data):
        """Test editing solution sector tags"""
        token, user_id = auth_data
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create solution
        solution_data = {
            "title": "Multi-Sector Solution",
            "body": "A solution spanning multiple sectors.",
            "sector_tags": ["B"],
            "metric_category": "economic"
        }
        
        create_response = requests.post(f"{BASE_URL}/api/solutions", json=solution_data, headers=headers)
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Update sector tags
        update_data = {
            "sector_tags": ["B", "G", "E"],
            "metric_category": "political"
        }
        
        update_response = requests.patch(f"{BASE_URL}/api/solutions/{solution_id}", json=update_data, headers=headers)
        assert update_response.status_code == 200
        
        updated = update_response.json()
        assert set(updated["sector_tags"]) == set(update_data["sector_tags"])
        assert updated["metric_category"] == update_data["metric_category"]
        
        print(f"✓ Solution sector tags and metric updated successfully")
    
    def test_edit_solution_unauthorized(self, auth_data):
        """Test that non-author cannot edit solution"""
        token, user_id = auth_data
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create solution as original user
        solution_data = {
            "title": "Protected Solution",
            "body": "Only the author can edit this.",
            "sector_tags": ["A"],
            "metric_category": "spiritual"
        }
        
        create_response = requests.post(f"{BASE_URL}/api/solutions", json=solution_data, headers=headers)
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Register a different user
        other_user = {
            "email": f"test_other_{uuid.uuid4().hex[:8]}@example.com",
            "password": "TestPass123!",
            "full_name": "Other User",
            "sector": "C"
        }
        other_response = requests.post(f"{BASE_URL}/api/auth/register", json=other_user)
        assert other_response.status_code == 200
        other_token = other_response.json()["token"]
        
        # Try to edit as other user
        other_headers = {"Authorization": f"Bearer {other_token}"}
        update_data = {"title": "Hacked Title"}
        
        update_response = requests.patch(f"{BASE_URL}/api/solutions/{solution_id}", json=update_data, headers=other_headers)
        assert update_response.status_code == 403, "Should not allow non-author to edit"
        
        print(f"✓ Solution edit correctly blocked for non-author")


class TestDeclineConnection:
    """Test Decline Connection Request functionality"""
    
    def test_decline_connection_flow(self):
        """Test full flow: User A sends request, User B declines"""
        # Register User A
        user_a = {
            "email": f"test_conn_a_{uuid.uuid4().hex[:8]}@example.com",
            "password": "TestPass123!",
            "full_name": "Connection User A",
            "sector": "B"
        }
        response_a = requests.post(f"{BASE_URL}/api/auth/register", json=user_a)
        assert response_a.status_code == 200, f"Failed to register User A: {response_a.text}"
        token_a = response_a.json()["token"]
        user_a_id = response_a.json()["user"]["id"]
        
        # Register User B
        user_b = {
            "email": f"test_conn_b_{uuid.uuid4().hex[:8]}@example.com",
            "password": "TestPass123!",
            "full_name": "Connection User B",
            "sector": "E"
        }
        response_b = requests.post(f"{BASE_URL}/api/auth/register", json=user_b)
        assert response_b.status_code == 200, f"Failed to register User B: {response_b.text}"
        token_b = response_b.json()["token"]
        user_b_id = response_b.json()["user"]["id"]
        
        headers_a = {"Authorization": f"Bearer {token_a}"}
        headers_b = {"Authorization": f"Bearer {token_b}"}
        
        # User A sends connection request to User B
        request_data = {
            "target_user_id": user_b_id,
            "message": "Let's connect!"
        }
        send_response = requests.post(f"{BASE_URL}/api/connections/request", json=request_data, headers=headers_a)
        assert send_response.status_code == 200, f"Failed to send connection request: {send_response.text}"
        
        connection = send_response.json()["connection"]
        connection_id = connection["id"]
        
        print(f"✓ Connection request sent from User A to User B (ID: {connection_id})")
        
        # User B checks pending connections
        pending_response = requests.get(f"{BASE_URL}/api/connections/pending", headers=headers_b)
        assert pending_response.status_code == 200
        
        pending = pending_response.json()["pending"]
        assert len(pending) > 0, "User B should have pending connection"
        assert any(p["id"] == connection_id for p in pending), "Connection should be in pending list"
        
        print(f"✓ User B sees pending connection request")
        
        # User B declines the connection
        decline_response = requests.post(f"{BASE_URL}/api/connections/{connection_id}/decline", headers=headers_b)
        assert decline_response.status_code == 200, f"Failed to decline connection: {decline_response.text}"
        
        print(f"✓ User B declined the connection request")
        
        # Verify connection is removed from pending
        pending_after = requests.get(f"{BASE_URL}/api/connections/pending", headers=headers_b)
        assert pending_after.status_code == 200
        
        pending_list = pending_after.json()["pending"]
        assert not any(p["id"] == connection_id for p in pending_list), "Declined connection should be removed"
        
        print(f"✓ Connection request removed from pending list after decline")
        
        # Verify connection is not in accepted connections
        connections_a = requests.get(f"{BASE_URL}/api/connections", headers=headers_a)
        assert connections_a.status_code == 200
        
        conn_list = connections_a.json()["connections"]
        assert not any(c["connection"]["id"] == connection_id for c in conn_list), "Declined connection should not be in connections"
        
        print(f"✓ Declined connection not in accepted connections list")
    
    def test_decline_nonexistent_connection(self):
        """Test declining a non-existent connection returns 404"""
        user = {
            "email": f"test_decline_{uuid.uuid4().hex[:8]}@example.com",
            "password": "TestPass123!",
            "full_name": "Decline Tester",
            "sector": "G"
        }
        response = requests.post(f"{BASE_URL}/api/auth/register", json=user)
        assert response.status_code == 200
        token = response.json()["token"]
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to decline non-existent connection
        fake_id = str(uuid.uuid4())
        decline_response = requests.post(f"{BASE_URL}/api/connections/{fake_id}/decline", headers=headers)
        assert decline_response.status_code == 404, "Should return 404 for non-existent connection"
        
        print(f"✓ Correctly returns 404 for non-existent connection")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
