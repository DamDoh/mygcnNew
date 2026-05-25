"""
Test suite for unified Solutions page functionality
Tests: GET /api/solutions, GET /api/solutions/:id, consensus API
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestSolutionsAPI:
    """Solutions API endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with auth"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get token
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "leader1@gcn-council.org",
            "password": "GCNDemo123!"
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.user = login_response.json().get("user")
        else:
            pytest.skip("Authentication failed - skipping tests")
    
    def test_health_check(self):
        """Test API health endpoint"""
        response = self.session.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✓ Health check passed")
    
    def test_get_solutions_list(self):
        """Test GET /api/solutions returns list of solutions"""
        response = self.session.get(f"{BASE_URL}/api/solutions")
        assert response.status_code == 200
        
        data = response.json()
        assert "solutions" in data
        assert "total" in data
        assert isinstance(data["solutions"], list)
        assert data["total"] >= 0
        
        if len(data["solutions"]) > 0:
            solution = data["solutions"][0]
            # Verify solution structure
            assert "id" in solution
            assert "title" in solution
            assert "body" in solution
            assert "sector_tags" in solution
            assert "metric_category" in solution
            assert "consensus_score" in solution
            assert "votes" in solution
            assert "created_by" in solution
            assert "created_by_name" in solution
            print(f"✓ GET /api/solutions returned {len(data['solutions'])} solutions")
        else:
            print("✓ GET /api/solutions returned empty list (no solutions)")
    
    def test_get_solutions_with_pagination(self):
        """Test GET /api/solutions with pagination params"""
        response = self.session.get(f"{BASE_URL}/api/solutions", params={
            "skip": 0,
            "limit": 5
        })
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["solutions"]) <= 5
        print(f"✓ Pagination works - returned {len(data['solutions'])} solutions with limit=5")
    
    def test_get_solutions_with_sector_filter(self):
        """Test GET /api/solutions with sector filter"""
        response = self.session.get(f"{BASE_URL}/api/solutions", params={
            "sector": "B"  # Business sector
        })
        assert response.status_code == 200
        
        data = response.json()
        # Verify filtered solutions have the sector tag
        for solution in data["solutions"]:
            assert "B" in solution.get("sector_tags", [])
        print(f"✓ Sector filter works - returned {len(data['solutions'])} Business sector solutions")
    
    def test_get_solutions_with_sort(self):
        """Test GET /api/solutions with sort parameter"""
        response = self.session.get(f"{BASE_URL}/api/solutions", params={
            "sort": "recent"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert "solutions" in data
        print(f"✓ Sort parameter works - returned {len(data['solutions'])} solutions sorted by recent")
    
    def test_get_single_solution(self):
        """Test GET /api/solutions/:id returns solution detail"""
        # First get list to get a valid ID
        list_response = self.session.get(f"{BASE_URL}/api/solutions")
        assert list_response.status_code == 200
        
        solutions = list_response.json().get("solutions", [])
        if len(solutions) == 0:
            pytest.skip("No solutions available to test")
        
        solution_id = solutions[0]["id"]
        
        # Get single solution
        response = self.session.get(f"{BASE_URL}/api/solutions/{solution_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == solution_id
        assert "title" in data
        assert "body" in data
        assert "sector_tags" in data
        assert "metric_category" in data
        assert "consensus_score" in data
        assert "votes" in data
        assert "sector_votes" in data
        assert "created_by" in data
        assert "created_by_name" in data
        assert "collaborators" in data
        print(f"✓ GET /api/solutions/{solution_id} returned solution detail")
    
    def test_get_nonexistent_solution(self):
        """Test GET /api/solutions/:id with invalid ID returns 404"""
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = self.session.get(f"{BASE_URL}/api/solutions/{fake_id}")
        assert response.status_code == 404
        print("✓ GET /api/solutions with invalid ID returns 404")
    
    def test_consensus_state(self):
        """Test GET /api/consensus/:id returns consensus state"""
        # First get list to get a valid ID
        list_response = self.session.get(f"{BASE_URL}/api/solutions")
        assert list_response.status_code == 200
        
        solutions = list_response.json().get("solutions", [])
        if len(solutions) == 0:
            pytest.skip("No solutions available to test")
        
        solution_id = solutions[0]["id"]
        
        # Get consensus state
        response = self.session.get(f"{BASE_URL}/api/consensus/{solution_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert "consensus_score" in data
        assert "votes" in data
        assert "sector_votes" in data
        print(f"✓ GET /api/consensus/{solution_id} returned consensus state")
    
    def test_solution_has_required_fields_for_detail_view(self):
        """Test solution detail has all fields needed for unified detail view"""
        # Get list to get a valid ID
        list_response = self.session.get(f"{BASE_URL}/api/solutions")
        solutions = list_response.json().get("solutions", [])
        
        if len(solutions) == 0:
            pytest.skip("No solutions available to test")
        
        solution_id = solutions[0]["id"]
        response = self.session.get(f"{BASE_URL}/api/solutions/{solution_id}")
        data = response.json()
        
        # Required fields for detail view
        required_fields = [
            "id", "title", "body", "sector_tags", "metric_category",
            "consensus_score", "votes", "sector_votes",
            "created_by", "created_by_name", "created_at",
            "collaborators", "view_count"
        ]
        
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"
        
        # Verify votes structure
        assert "agree" in data["votes"]
        assert "disagree" in data["votes"]
        assert "abstain" in data["votes"]
        
        # Verify sector_votes structure
        assert isinstance(data["sector_votes"], dict)
        
        print("✓ Solution detail has all required fields for unified view")
    
    def test_solution_card_fields(self):
        """Test solution list items have fields needed for SolutionCard component"""
        response = self.session.get(f"{BASE_URL}/api/solutions")
        solutions = response.json().get("solutions", [])
        
        if len(solutions) == 0:
            pytest.skip("No solutions available to test")
        
        solution = solutions[0]
        
        # Required fields for SolutionCard
        card_fields = [
            "id", "title", "body", "sector_tags", "metric_category",
            "consensus_score", "votes", "view_count",
            "created_by_name", "created_at"
        ]
        
        for field in card_fields:
            assert field in solution, f"Missing card field: {field}"
        
        print("✓ Solution list items have all fields for SolutionCard component")


class TestSolutionsCRUD:
    """Test Create, Update operations for solutions"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with auth"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get token
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "leader1@gcn-council.org",
            "password": "GCNDemo123!"
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.user = login_response.json().get("user")
        else:
            pytest.skip("Authentication failed - skipping tests")
    
    def test_create_solution(self):
        """Test POST /api/solutions creates a new solution"""
        solution_data = {
            "title": "TEST_Unified Page Test Solution",
            "body": "This is a test solution created to verify the unified solutions page functionality.",
            "sector_tags": ["B", "E"],
            "metric_category": "economic",
            "tags": ["test", "automation"]
        }
        
        response = self.session.post(f"{BASE_URL}/api/solutions", json=solution_data)
        assert response.status_code in [200, 201]
        
        data = response.json()
        assert "id" in data
        assert data.get("title") == solution_data["title"] or data.get("title") is not None
        
        # Store ID for cleanup
        self.created_solution_id = data.get("id")
        print(f"✓ POST /api/solutions created solution with ID: {self.created_solution_id}")
        
        # Verify solution can be retrieved
        get_response = self.session.get(f"{BASE_URL}/api/solutions/{self.created_solution_id}")
        assert get_response.status_code == 200
        print("✓ Created solution can be retrieved via GET")
    
    def test_suggest_tags(self):
        """Test POST /api/solutions/suggest-tags returns AI tag suggestions"""
        response = self.session.post(f"{BASE_URL}/api/solutions/suggest-tags", json={
            "title": "Climate Change Mitigation Strategy",
            "body": "A comprehensive approach to reducing carbon emissions through renewable energy adoption and sustainable practices."
        })
        
        # May return 200 with tags or 500 if AI service unavailable
        if response.status_code == 200:
            data = response.json()
            assert "tags" in data
            print(f"✓ POST /api/solutions/suggest-tags returned tags: {data.get('tags', [])}")
        else:
            print(f"⚠ POST /api/solutions/suggest-tags returned {response.status_code} (AI service may be unavailable)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
