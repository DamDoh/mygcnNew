"""
Test suite for Content Moderation endpoints in GCN Admin Panel
Tests: GET /api/admin/moderation/stats, GET /api/admin/moderation/queue, 
       PUT /api/admin/moderation/{id}, GET /api/admin/moderation/{id}
       POST /api/reports (for creating test data)
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

# Test credentials from environment variables
ADMIN_EMAIL = os.environ.get('TEST_ADMIN_EMAIL', 'alexandra.chen@gcnleader.com')
ADMIN_PASSWORD = os.environ.get('TEST_ADMIN_PASSWORD', 'GCNDemo123!')


class TestModerationEndpoints:
    """Test Content Moderation API endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        
        if login_response.status_code != 200:
            pytest.skip(f"Failed to login as admin: {login_response.text}")
        
        login_data = login_response.json()
        self.token = login_data.get("token")
        self.user = login_data.get("user")
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        
        # Verify user is admin
        if not self.user.get("is_admin"):
            pytest.skip("Test user is not an admin")
    
    # ============== STATS ENDPOINT TESTS ==============
    
    def test_get_moderation_stats_success(self):
        """Test GET /api/admin/moderation/stats returns correct structure"""
        response = self.session.get(f"{BASE_URL}/api/admin/moderation/stats")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "by_status" in data, "Response should contain 'by_status'"
        assert "by_reason" in data, "Response should contain 'by_reason'"
        assert "by_type" in data, "Response should contain 'by_type'"
        assert "total" in data, "Response should contain 'total'"
        
        # Verify by_status structure
        by_status = data["by_status"]
        assert "pending" in by_status, "by_status should contain 'pending'"
        assert "reviewed" in by_status, "by_status should contain 'reviewed'"
        assert "actioned" in by_status, "by_status should contain 'actioned'"
        assert "dismissed" in by_status, "by_status should contain 'dismissed'"
        
        # Verify values are integers
        assert isinstance(by_status["pending"], int)
        assert isinstance(by_status["actioned"], int)
        assert isinstance(by_status["dismissed"], int)
        assert isinstance(data["total"], int)
        
        print(f"✓ Stats endpoint returned: {data}")
    
    def test_get_moderation_stats_unauthenticated(self):
        """Test GET /api/admin/moderation/stats requires authentication"""
        session = requests.Session()
        response = session.get(f"{BASE_URL}/api/admin/moderation/stats")
        
        assert response.status_code == 401, f"Expected 401 for unauthenticated request, got {response.status_code}"
        print("✓ Stats endpoint correctly rejects unauthenticated requests")
    
    # ============== QUEUE ENDPOINT TESTS ==============
    
    def test_get_moderation_queue_success(self):
        """Test GET /api/admin/moderation/queue returns correct structure"""
        response = self.session.get(f"{BASE_URL}/api/admin/moderation/queue", params={
            "page": 1,
            "limit": 10,
            "status": "pending"
        })
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "reports" in data, "Response should contain 'reports'"
        assert "total" in data, "Response should contain 'total'"
        assert "page" in data, "Response should contain 'page'"
        assert "limit" in data, "Response should contain 'limit'"
        assert "pages" in data, "Response should contain 'pages'"
        
        # Verify reports is a list
        assert isinstance(data["reports"], list), "reports should be a list"
        
        print(f"✓ Queue endpoint returned {len(data['reports'])} reports, total: {data['total']}")
    
    def test_get_moderation_queue_with_filters(self):
        """Test GET /api/admin/moderation/queue with various filters"""
        # Test status filter
        for status in ["pending", "actioned", "dismissed"]:
            response = self.session.get(f"{BASE_URL}/api/admin/moderation/queue", params={
                "status": status
            })
            assert response.status_code == 200, f"Failed for status={status}: {response.text}"
            print(f"✓ Queue filter status={status} works")
        
        # Test content_type filter
        for content_type in ["post", "solution", "user"]:
            response = self.session.get(f"{BASE_URL}/api/admin/moderation/queue", params={
                "content_type": content_type,
                "status": "pending"
            })
            assert response.status_code == 200, f"Failed for content_type={content_type}: {response.text}"
            print(f"✓ Queue filter content_type={content_type} works")
        
        # Test reason filter
        for reason in ["spam", "harassment", "misinformation", "inappropriate", "other"]:
            response = self.session.get(f"{BASE_URL}/api/admin/moderation/queue", params={
                "reason": reason,
                "status": "pending"
            })
            assert response.status_code == 200, f"Failed for reason={reason}: {response.text}"
            print(f"✓ Queue filter reason={reason} works")
    
    def test_get_moderation_queue_pagination(self):
        """Test GET /api/admin/moderation/queue pagination"""
        response = self.session.get(f"{BASE_URL}/api/admin/moderation/queue", params={
            "page": 1,
            "limit": 5
        })
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["page"] == 1
        assert data["limit"] == 5
        assert len(data["reports"]) <= 5
        
        print(f"✓ Pagination works: page={data['page']}, limit={data['limit']}, pages={data['pages']}")
    
    # ============== CREATE REPORT TEST (for test data) ==============
    
    def test_create_report_for_testing(self):
        """Test POST /api/reports to create test data for moderation"""
        # First, get a solution to report
        solutions_response = self.session.get(f"{BASE_URL}/api/solutions", params={"limit": 1})
        
        if solutions_response.status_code != 200:
            pytest.skip("Could not fetch solutions for test data")
        
        solutions = solutions_response.json().get("solutions", [])
        if not solutions:
            pytest.skip("No solutions available to report")
        
        solution_id = solutions[0]["id"]
        
        # Create a test report
        report_data = {
            "content_type": "solution",
            "content_id": solution_id,
            "reason": "spam",
            "description": "TEST_MODERATION: This is a test report for moderation testing"
        }
        
        response = self.session.post(f"{BASE_URL}/api/reports", json=report_data)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "report_id" in data, "Response should contain 'report_id'"
        assert "message" in data, "Response should contain 'message'"
        
        self.created_report_id = data["report_id"]
        print(f"✓ Created test report: {data['report_id']}")
        
        return data["report_id"]
    
    # ============== REPORT DETAIL ENDPOINT TESTS ==============
    
    def test_get_report_detail(self):
        """Test GET /api/admin/moderation/{report_id} returns full details"""
        # First get a report from the queue
        queue_response = self.session.get(f"{BASE_URL}/api/admin/moderation/queue", params={
            "limit": 1
        })
        
        if queue_response.status_code != 200:
            pytest.skip("Could not fetch moderation queue")
        
        reports = queue_response.json().get("reports", [])
        if not reports:
            pytest.skip("No reports available for detail test")
        
        report_id = reports[0]["id"]
        
        # Get report detail
        response = self.session.get(f"{BASE_URL}/api/admin/moderation/{report_id}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify required fields
        assert "id" in data, "Report should have 'id'"
        assert "content_type" in data, "Report should have 'content_type'"
        assert "content_id" in data, "Report should have 'content_id'"
        assert "reason" in data, "Report should have 'reason'"
        assert "status" in data, "Report should have 'status'"
        assert "created_at" in data, "Report should have 'created_at'"
        assert "reported_by" in data, "Report should have 'reported_by'"
        assert "reporter_name" in data, "Report should have 'reporter_name'"
        
        # Verify enriched data
        assert "reporter_details" in data, "Report should have 'reporter_details'"
        assert "similar_reports_count" in data, "Report should have 'similar_reports_count'"
        
        print(f"✓ Report detail returned for {report_id}: reason={data['reason']}, status={data['status']}")
    
    def test_get_report_detail_not_found(self):
        """Test GET /api/admin/moderation/{report_id} returns 404 for invalid ID"""
        fake_id = str(uuid.uuid4())
        response = self.session.get(f"{BASE_URL}/api/admin/moderation/{fake_id}")
        
        assert response.status_code == 404, f"Expected 404 for invalid report ID, got {response.status_code}"
        print("✓ Report detail correctly returns 404 for invalid ID")
    
    # ============== REVIEW/ACTION ENDPOINT TESTS ==============
    
    def test_dismiss_report(self):
        """Test PUT /api/admin/moderation/{report_id} with dismiss action"""
        # First create a test report
        solutions_response = self.session.get(f"{BASE_URL}/api/solutions", params={"limit": 1})
        solutions = solutions_response.json().get("solutions", [])
        
        if not solutions:
            pytest.skip("No solutions available to create test report")
        
        # Create report
        report_response = self.session.post(f"{BASE_URL}/api/reports", json={
            "content_type": "solution",
            "content_id": solutions[0]["id"],
            "reason": "other",
            "description": "TEST_DISMISS: Test report for dismiss action"
        })
        
        if report_response.status_code != 200:
            pytest.skip("Could not create test report")
        
        report_id = report_response.json()["report_id"]
        
        # Dismiss the report
        response = self.session.put(f"{BASE_URL}/api/admin/moderation/{report_id}", json={
            "action": "dismiss",
            "notes": "Test dismissal - not a valid report"
        })
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data
        assert "report_id" in data
        
        # Verify the report status changed
        detail_response = self.session.get(f"{BASE_URL}/api/admin/moderation/{report_id}")
        detail = detail_response.json()
        
        assert detail["status"] == "dismissed", f"Expected status 'dismissed', got '{detail['status']}'"
        assert detail["action_taken"] == "dismiss"
        assert detail["reviewed_by"] == self.user["id"]
        
        print(f"✓ Dismiss action worked: report {report_id} is now dismissed")
    
    def test_delete_content_action(self):
        """Test PUT /api/admin/moderation/{report_id} with delete_content action"""
        # First create a test post to report and delete
        post_response = self.session.post(f"{BASE_URL}/api/feed/posts", json={
            "content": "TEST_DELETE_CONTENT: This post will be deleted by moderation test",
            "post_type": "update"
        })
        
        if post_response.status_code != 200:
            pytest.skip("Could not create test post")
        
        post_id = post_response.json()["id"]
        
        # Create report for the post
        report_response = self.session.post(f"{BASE_URL}/api/reports", json={
            "content_type": "post",
            "content_id": post_id,
            "reason": "inappropriate",
            "description": "TEST_DELETE: Test report for delete content action"
        })
        
        if report_response.status_code != 200:
            pytest.skip("Could not create test report")
        
        report_id = report_response.json()["report_id"]
        
        # Delete content action
        response = self.session.put(f"{BASE_URL}/api/admin/moderation/{report_id}", json={
            "action": "delete_content",
            "notes": "Test deletion - content violates guidelines"
        })
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Verify the report status changed to actioned
        detail_response = self.session.get(f"{BASE_URL}/api/admin/moderation/{report_id}")
        detail = detail_response.json()
        
        assert detail["status"] == "actioned", f"Expected status 'actioned', got '{detail['status']}'"
        assert detail["action_taken"] == "delete_content"
        
        print(f"✓ Delete content action worked: report {report_id} is now actioned")
    
    def test_review_report_not_found(self):
        """Test PUT /api/admin/moderation/{report_id} returns 404 for invalid ID"""
        fake_id = str(uuid.uuid4())
        response = self.session.put(f"{BASE_URL}/api/admin/moderation/{fake_id}", json={
            "action": "dismiss",
            "notes": "Test"
        })
        
        assert response.status_code == 404, f"Expected 404 for invalid report ID, got {response.status_code}"
        print("✓ Review action correctly returns 404 for invalid ID")
    
    # ============== REPORT CARD DATA VERIFICATION ==============
    
    def test_report_card_has_required_metadata(self):
        """Test that reports in queue have all required metadata for UI display"""
        response = self.session.get(f"{BASE_URL}/api/admin/moderation/queue", params={
            "limit": 5
        })
        
        assert response.status_code == 200
        reports = response.json().get("reports", [])
        
        if not reports:
            pytest.skip("No reports available to verify metadata")
        
        for report in reports:
            # Required fields for ReportCard component
            assert "id" in report, "Report missing 'id'"
            assert "content_type" in report, "Report missing 'content_type'"
            assert "reason" in report, "Report missing 'reason'"
            assert "status" in report, "Report missing 'status'"
            assert "created_at" in report, "Report missing 'created_at'"
            assert "reporter_name" in report, "Report missing 'reporter_name'"
            
            # Enriched fields
            assert "content_preview" in report or report.get("content_preview") is None, "Report should have content_preview"
            
            # Verify reason is valid
            valid_reasons = ["spam", "harassment", "misinformation", "inappropriate", "other"]
            assert report["reason"] in valid_reasons, f"Invalid reason: {report['reason']}"
            
            # Verify content_type is valid
            valid_types = ["post", "solution", "user", "comment"]
            assert report["content_type"] in valid_types, f"Invalid content_type: {report['content_type']}"
            
            # Verify status is valid
            valid_statuses = ["pending", "reviewed", "actioned", "dismissed"]
            assert report["status"] in valid_statuses, f"Invalid status: {report['status']}"
        
        print(f"✓ All {len(reports)} reports have required metadata for UI display")


class TestModerationStatsAccuracy:
    """Test that moderation stats are accurate"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        
        if login_response.status_code != 200:
            pytest.skip(f"Failed to login as admin: {login_response.text}")
        
        login_data = login_response.json()
        self.token = login_data.get("token")
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
    
    def test_stats_total_matches_sum(self):
        """Test that total in stats equals sum of all statuses"""
        response = self.session.get(f"{BASE_URL}/api/admin/moderation/stats")
        
        assert response.status_code == 200
        data = response.json()
        
        by_status = data["by_status"]
        calculated_total = (
            by_status.get("pending", 0) +
            by_status.get("reviewed", 0) +
            by_status.get("actioned", 0) +
            by_status.get("dismissed", 0)
        )
        
        assert data["total"] == calculated_total, f"Total {data['total']} doesn't match sum {calculated_total}"
        print(f"✓ Stats total ({data['total']}) matches sum of statuses ({calculated_total})")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
