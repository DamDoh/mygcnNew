"""
Test Solutions and Consensus Engine APIs for GCN
Tests CRUD operations for solutions, voting, forking, pledging, and collaborator management
"""
import pytest
import requests
import os
import uuid
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

# Configuration
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://gcn-leaders-1.preview.emergentagent.com').rstrip('/')
TEST_USER_EMAIL = 'alexandra.chen@gcnleader.com'
TEST_USER_PASSWORD_LOCAL = TEST_USER_PASSWORD


class TestSolutionsAPI:
    """Test Solutions CRUD operations"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get auth token
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.user_id = login_response.json().get("user", {}).get("id")
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
        
        yield
        self.session.close()
    
    def test_list_solutions(self):
        """GET /api/solutions - List all solutions"""
        response = self.session.get(f"{BASE_URL}/api/solutions")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "solutions" in data, "Response should contain 'solutions' key"
        assert "total" in data, "Response should contain 'total' key"
        assert isinstance(data["solutions"], list), "Solutions should be a list"
        print(f"✓ Listed {len(data['solutions'])} solutions (total: {data['total']})")
    
    def test_list_solutions_with_sector_filter(self):
        """GET /api/solutions?sector=B - Filter by sector"""
        response = self.session.get(f"{BASE_URL}/api/solutions", params={"sector": "B"})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "solutions" in data
        # Verify all returned solutions have sector B in tags
        for solution in data["solutions"]:
            assert "B" in solution.get("sector_tags", []), f"Solution {solution['id']} should have sector B"
        print(f"✓ Sector filter working - {len(data['solutions'])} solutions with sector B")
    
    def test_list_solutions_with_metric_filter(self):
        """GET /api/solutions?metric=economic - Filter by metric"""
        response = self.session.get(f"{BASE_URL}/api/solutions", params={"metric": "economic"})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "solutions" in data
        # Verify all returned solutions have economic metric
        for solution in data["solutions"]:
            assert solution.get("metric_category") == "economic", f"Solution should have economic metric"
        print(f"✓ Metric filter working - {len(data['solutions'])} economic solutions")
    
    def test_create_solution(self):
        """POST /api/solutions - Create new solution"""
        unique_id = str(uuid.uuid4())[:8]
        solution_data = {
            "title": f"TEST_Solution_{unique_id}",
            "body": "This is a test solution for automated testing. It proposes a comprehensive approach to global challenges.",
            "sector_tags": ["B", "E"],
            "metric_category": "economic"
        }
        
        response = self.session.post(f"{BASE_URL}/api/solutions", json=solution_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "id" in data, "Response should contain solution ID"
        assert data["title"] == solution_data["title"], "Title should match"
        assert data["body"] == solution_data["body"], "Body should match"
        assert data["sector_tags"] == solution_data["sector_tags"], "Sector tags should match"
        assert data["metric_category"] == solution_data["metric_category"], "Metric category should match"
        assert data["consensus_score"] == 0.0, "Initial consensus score should be 0"
        assert data["votes"]["agree"] == 0, "Initial agree votes should be 0"
        
        # Store for cleanup
        self.created_solution_id = data["id"]
        print(f"✓ Created solution: {data['id']}")
        
        # Verify persistence with GET
        get_response = self.session.get(f"{BASE_URL}/api/solutions/{data['id']}")
        assert get_response.status_code == 200, "Should be able to GET created solution"
        fetched = get_response.json()
        assert fetched["title"] == solution_data["title"], "Fetched title should match"
        print(f"✓ Verified solution persistence via GET")
    
    def test_get_solution_details(self):
        """GET /api/solutions/{id} - Get solution with collaborators"""
        # First create a solution
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Detail_Solution_{unique_id}",
            "body": "Test solution for detail retrieval",
            "sector_tags": ["B"],
            "metric_category": "social"
        })
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Get solution details
        response = self.session.get(f"{BASE_URL}/api/solutions/{solution_id}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["id"] == solution_id
        assert "collaborators_details" in data, "Should include collaborators_details"
        assert "view_count" in data, "Should include view_count"
        assert "votes" in data, "Should include votes"
        assert "sector_votes" in data, "Should include sector_votes"
        print(f"✓ Got solution details with {len(data.get('collaborators_details', []))} collaborators")
    
    def test_get_nonexistent_solution(self):
        """GET /api/solutions/{id} - 404 for non-existent solution"""
        fake_id = str(uuid.uuid4())
        response = self.session.get(f"{BASE_URL}/api/solutions/{fake_id}")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Correctly returns 404 for non-existent solution")
    
    def test_update_solution(self):
        """PATCH /api/solutions/{id} - Update solution (author only)"""
        # Create a solution first
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Update_Solution_{unique_id}",
            "body": "Original body content",
            "sector_tags": ["B"],
            "metric_category": "economic"
        })
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Update the solution
        update_data = {
            "title": f"TEST_Updated_Solution_{unique_id}",
            "body": "Updated body content with more details"
        }
        response = self.session.patch(f"{BASE_URL}/api/solutions/{solution_id}", json=update_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["title"] == update_data["title"], "Title should be updated"
        assert data["body"] == update_data["body"], "Body should be updated"
        
        # Verify persistence
        get_response = self.session.get(f"{BASE_URL}/api/solutions/{solution_id}")
        assert get_response.json()["title"] == update_data["title"]
        print(f"✓ Updated solution and verified persistence")
    
    def test_fork_solution(self):
        """POST /api/solutions/{id}/fork - Fork a solution"""
        # Create original solution
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Original_Solution_{unique_id}",
            "body": "Original solution to be forked",
            "sector_tags": ["B", "E"],
            "metric_category": "environmental"
        })
        assert create_response.status_code == 200
        original_id = create_response.json()["id"]
        
        # Fork the solution
        response = self.session.post(f"{BASE_URL}/api/solutions/{original_id}/fork")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["id"] != original_id, "Forked solution should have new ID"
        assert data["fork_of"] == original_id, "fork_of should reference original"
        assert "[Fork]" in data["title"], "Forked title should have [Fork] prefix"
        assert data["consensus_score"] == 0.0, "Forked solution should start with 0 consensus"
        assert data["votes"]["agree"] == 0, "Forked solution should have 0 votes"
        print(f"✓ Forked solution {original_id} -> {data['id']}")
    
    def test_pledge_to_solution(self):
        """POST /api/solutions/{id}/pledge - Pledge resources"""
        # Create a solution
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Pledge_Solution_{unique_id}",
            "body": "Solution for pledge testing",
            "sector_tags": ["B"],
            "metric_category": "economic"
        })
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Make a pledge
        pledge_data = {
            "resource_type": "time",
            "amount": "10 hours",
            "description": "I pledge 10 hours of consulting time"
        }
        response = self.session.post(f"{BASE_URL}/api/solutions/{solution_id}/pledge", json=pledge_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "pledge" in data, "Response should contain pledge"
        assert data["pledge"]["resource_type"] == "time"
        assert data["pledge"]["description"] == pledge_data["description"]
        
        # Verify pledge is in solution
        get_response = self.session.get(f"{BASE_URL}/api/solutions/{solution_id}")
        pledges = get_response.json().get("pledges", [])
        assert len(pledges) >= 1, "Solution should have at least 1 pledge"
        print(f"✓ Pledge added successfully")


class TestConsensusEngine:
    """Test Consensus voting and score calculation"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.user_id = login_response.json().get("user", {}).get("id")
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
        
        yield
        self.session.close()
    
    def test_cast_agree_vote(self):
        """POST /api/consensus/vote - Cast AGREE vote"""
        # Create a solution to vote on
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Vote_Solution_{unique_id}",
            "body": "Solution for voting test",
            "sector_tags": ["B"],
            "metric_category": "economic"
        })
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Cast AGREE vote
        vote_data = {
            "solution_id": solution_id,
            "vote_type": "AGREE"
        }
        response = self.session.post(f"{BASE_URL}/api/consensus/vote", json=vote_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "consensus_score" in data, "Response should contain consensus_score"
        assert "votes" in data, "Response should contain votes"
        assert data["votes"]["agree"] >= 1, "Agree votes should be at least 1"
        # With only 1 agree vote and 0 disagree, consensus should be 100%
        assert data["consensus_score"] == 100.0, f"Consensus should be 100%, got {data['consensus_score']}"
        print(f"✓ AGREE vote cast, consensus: {data['consensus_score']}%")
    
    def test_cast_disagree_vote(self):
        """POST /api/consensus/vote - Cast DISAGREE vote"""
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Disagree_Solution_{unique_id}",
            "body": "Solution for disagree vote test",
            "sector_tags": ["B"],
            "metric_category": "social"
        })
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Cast DISAGREE vote
        vote_data = {
            "solution_id": solution_id,
            "vote_type": "DISAGREE"
        }
        response = self.session.post(f"{BASE_URL}/api/consensus/vote", json=vote_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["votes"]["disagree"] >= 1, "Disagree votes should be at least 1"
        # With only 1 disagree vote and 0 agree, consensus should be 0%
        assert data["consensus_score"] == 0.0, f"Consensus should be 0%, got {data['consensus_score']}"
        print(f"✓ DISAGREE vote cast, consensus: {data['consensus_score']}%")
    
    def test_cast_abstain_vote(self):
        """POST /api/consensus/vote - Cast ABSTAIN vote (doesn't affect score)"""
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Abstain_Solution_{unique_id}",
            "body": "Solution for abstain vote test",
            "sector_tags": ["B"],
            "metric_category": "environmental"
        })
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Cast ABSTAIN vote
        vote_data = {
            "solution_id": solution_id,
            "vote_type": "ABSTAIN"
        }
        response = self.session.post(f"{BASE_URL}/api/consensus/vote", json=vote_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["votes"]["abstain"] >= 1, "Abstain votes should be at least 1"
        # With only abstain votes, consensus should be 0 (no agree/disagree)
        assert data["consensus_score"] == 0.0, f"Consensus should be 0% with only abstain, got {data['consensus_score']}"
        print(f"✓ ABSTAIN vote cast, consensus: {data['consensus_score']}%")
    
    def test_change_vote(self):
        """POST /api/consensus/vote - Change existing vote"""
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_ChangeVote_Solution_{unique_id}",
            "body": "Solution for vote change test",
            "sector_tags": ["B"],
            "metric_category": "economic"
        })
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # First vote AGREE
        response1 = self.session.post(f"{BASE_URL}/api/consensus/vote", json={
            "solution_id": solution_id,
            "vote_type": "AGREE"
        })
        assert response1.status_code == 200
        assert response1.json()["votes"]["agree"] >= 1
        
        # Change to DISAGREE
        response2 = self.session.post(f"{BASE_URL}/api/consensus/vote", json={
            "solution_id": solution_id,
            "vote_type": "DISAGREE"
        })
        assert response2.status_code == 200
        
        data = response2.json()
        # After changing from agree to disagree, agree should decrease and disagree increase
        assert data["votes"]["disagree"] >= 1, "Disagree should be at least 1 after change"
        assert data["consensus_score"] == 0.0, f"Consensus should be 0% after changing to disagree"
        print(f"✓ Vote changed from AGREE to DISAGREE")
    
    def test_get_consensus_state(self):
        """GET /api/consensus/{id} - Get consensus state"""
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_ConsensusState_Solution_{unique_id}",
            "body": "Solution for consensus state test",
            "sector_tags": ["B"],
            "metric_category": "economic"
        })
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Cast a vote first
        self.session.post(f"{BASE_URL}/api/consensus/vote", json={
            "solution_id": solution_id,
            "vote_type": "AGREE"
        })
        
        # Get consensus state
        response = self.session.get(f"{BASE_URL}/api/consensus/{solution_id}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["solution_id"] == solution_id
        assert "consensus_score" in data
        assert "votes" in data
        assert "sector_votes" in data
        assert data["threshold"] == 70, "Threshold should be 70%"
        print(f"✓ Got consensus state: {data['consensus_score']}% (threshold: {data['threshold']}%)")
    
    def test_consensus_score_calculation(self):
        """Verify consensus score formula: agree / (agree + disagree) * 100"""
        # This test verifies the formula by checking a solution with known votes
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_ScoreCalc_Solution_{unique_id}",
            "body": "Solution for score calculation verification",
            "sector_tags": ["B"],
            "metric_category": "economic"
        })
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Cast AGREE vote
        response = self.session.post(f"{BASE_URL}/api/consensus/vote", json={
            "solution_id": solution_id,
            "vote_type": "AGREE"
        })
        assert response.status_code == 200
        
        data = response.json()
        agree = data["votes"]["agree"]
        disagree = data["votes"]["disagree"]
        
        # Calculate expected score
        if agree + disagree > 0:
            expected_score = (agree / (agree + disagree)) * 100
        else:
            expected_score = 0
        
        assert abs(data["consensus_score"] - expected_score) < 0.01, \
            f"Score mismatch: expected {expected_score}, got {data['consensus_score']}"
        print(f"✓ Consensus score formula verified: {agree}/({agree}+{disagree})*100 = {data['consensus_score']}%")


class TestCollaboratorManagement:
    """Test collaborator invitation and management"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.user_id = login_response.json().get("user", {}).get("id")
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
        
        yield
        self.session.close()
    
    def test_invite_collaborator(self):
        """POST /api/solutions/{id}/collaborators/invite - Invite collaborator"""
        # Create a solution
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_Collab_Solution_{unique_id}",
            "body": "Solution for collaborator invite test",
            "sector_tags": ["B"],
            "metric_category": "economic"
        })
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Get a user to invite (from connection suggestions)
        suggestions_response = self.session.get(f"{BASE_URL}/api/connections/suggestions")
        if suggestions_response.status_code != 200 or not suggestions_response.json().get("suggestions"):
            pytest.skip("No users available to invite")
        
        target_user_id = suggestions_response.json()["suggestions"][0]["id"]
        
        # Invite the user
        invite_data = {
            "user_id": target_user_id,
            "role": "contributor"
        }
        response = self.session.post(f"{BASE_URL}/api/solutions/{solution_id}/collaborators/invite", json=invite_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "invitation" in data, "Response should contain invitation"
        assert data["invitation"]["invitee_id"] == target_user_id
        assert data["invitation"]["status"] == "pending"
        print(f"✓ Invited user {target_user_id} to collaborate")
    
    def test_invite_already_collaborator(self):
        """POST /api/solutions/{id}/collaborators/invite - 400 for existing collaborator"""
        # Create a solution (creator is automatically a collaborator)
        unique_id = str(uuid.uuid4())[:8]
        create_response = self.session.post(f"{BASE_URL}/api/solutions", json={
            "title": f"TEST_SelfInvite_Solution_{unique_id}",
            "body": "Solution for self-invite test",
            "sector_tags": ["B"],
            "metric_category": "economic"
        })
        assert create_response.status_code == 200
        solution_id = create_response.json()["id"]
        
        # Try to invite self (already a collaborator)
        invite_data = {
            "user_id": self.user_id,
            "role": "contributor"
        }
        response = self.session.post(f"{BASE_URL}/api/solutions/{solution_id}/collaborators/invite", json=invite_data)
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print("✓ Correctly rejects inviting existing collaborator")
    
    def test_get_pending_invites(self):
        """GET /api/collaborator-invites/pending - Get my pending invites"""
        response = self.session.get(f"{BASE_URL}/api/collaborator-invites/pending")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "invites" in data, "Response should contain invites"
        assert isinstance(data["invites"], list)
        print(f"✓ Got {len(data['invites'])} pending invites")


class TestSolutionEdgeCases:
    """Test edge cases and error handling"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER_EMAIL,
            "password": TEST_USER_PASSWORD
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
        
        yield
        self.session.close()
    
    def test_vote_on_nonexistent_solution(self):
        """POST /api/consensus/vote - 404 for non-existent solution"""
        fake_id = str(uuid.uuid4())
        response = self.session.post(f"{BASE_URL}/api/consensus/vote", json={
            "solution_id": fake_id,
            "vote_type": "AGREE"
        })
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Correctly returns 404 for voting on non-existent solution")
    
    def test_fork_nonexistent_solution(self):
        """POST /api/solutions/{id}/fork - 404 for non-existent solution"""
        fake_id = str(uuid.uuid4())
        response = self.session.post(f"{BASE_URL}/api/solutions/{fake_id}/fork")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Correctly returns 404 for forking non-existent solution")
    
    def test_pledge_to_nonexistent_solution(self):
        """POST /api/solutions/{id}/pledge - 404 for non-existent solution"""
        fake_id = str(uuid.uuid4())
        response = self.session.post(f"{BASE_URL}/api/solutions/{fake_id}/pledge", json={
            "resource_type": "time",
            "description": "Test pledge"
        })
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Correctly returns 404 for pledging to non-existent solution")
    
    def test_consensus_state_nonexistent_solution(self):
        """GET /api/consensus/{id} - 404 for non-existent solution"""
        fake_id = str(uuid.uuid4())
        response = self.session.get(f"{BASE_URL}/api/consensus/{fake_id}")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Correctly returns 404 for consensus state of non-existent solution")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
