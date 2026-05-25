"""
Test Code Quality Refactoring - Iteration 28
Tests for:
1. Backend email_templates module extraction
2. Impact report scheduler using email_templates module
3. Health check endpoint
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestHealthCheck:
    """Health check endpoint tests"""
    
    def test_health_endpoint_returns_200(self):
        """Test that health endpoint returns 200 OK"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data
        print(f"Health check passed: version={data['version']}")


class TestEmailTemplatesModule:
    """Test that email_templates module is properly integrated"""
    
    def test_email_templates_module_exists(self):
        """Verify email_templates.py exists and has required functions"""
        import sys
        sys.path.insert(0, '/app/backend')
        
        from core.email_templates import (
            build_achievements_html,
            build_contributors_html,
            build_decisions_html,
            build_next_steps_html,
            build_custom_note_html,
            build_metrics_row_html,
            get_impact_report_email_template,
            get_reminder_email_template
        )
        
        # Verify functions exist and are callable
        assert callable(build_achievements_html)
        assert callable(build_contributors_html)
        assert callable(build_decisions_html)
        assert callable(build_next_steps_html)
        assert callable(build_custom_note_html)
        assert callable(build_metrics_row_html)
        assert callable(get_impact_report_email_template)
        assert callable(get_reminder_email_template)
        print("All email template functions exist and are callable")
    
    def test_build_achievements_html_empty(self):
        """Test achievements HTML with empty list"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.email_templates import build_achievements_html
        
        result = build_achievements_html([])
        assert result == ""
        print("Empty achievements returns empty string")
    
    def test_build_achievements_html_with_data(self):
        """Test achievements HTML with data"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.email_templates import build_achievements_html
        
        achievements = [
            {"emoji": "✅", "title": "Test Achievement", "description": "Test description"}
        ]
        result = build_achievements_html(achievements)
        
        assert "Key Achievements" in result
        assert "Test Achievement" in result
        assert "Test description" in result
        print("Achievements HTML generated correctly")
    
    def test_build_contributors_html_empty(self):
        """Test contributors HTML with empty list"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.email_templates import build_contributors_html
        
        result = build_contributors_html([])
        assert result == ""
        print("Empty contributors returns empty string")
    
    def test_build_contributors_html_with_data(self):
        """Test contributors HTML with data"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.email_templates import build_contributors_html
        
        contributors = [
            {"name": "John Doe", "contribution": "10 messages", "score": 100}
        ]
        result = build_contributors_html(contributors)
        
        assert "Top Contributors" in result
        assert "John Doe" in result
        assert "100 pts" in result
        print("Contributors HTML generated correctly")
    
    def test_build_decisions_html_empty(self):
        """Test decisions HTML with empty list"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.email_templates import build_decisions_html
        
        result = build_decisions_html([])
        assert result == ""
        print("Empty decisions returns empty string")
    
    def test_build_next_steps_html_empty(self):
        """Test next steps HTML with empty list"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.email_templates import build_next_steps_html
        
        result = build_next_steps_html([])
        assert result == ""
        print("Empty next steps returns empty string")
    
    def test_build_custom_note_html_empty(self):
        """Test custom note HTML with empty string"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.email_templates import build_custom_note_html
        
        result = build_custom_note_html("")
        assert result == ""
        print("Empty custom note returns empty string")
    
    def test_build_custom_note_html_with_data(self):
        """Test custom note HTML with data"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.email_templates import build_custom_note_html
        
        result = build_custom_note_html("This is a test note")
        assert "This is a test note" in result
        print("Custom note HTML generated correctly")
    
    def test_build_metrics_row_html(self):
        """Test metrics row HTML generation"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.email_templates import build_metrics_row_html
        
        metrics = {
            "people_reached": 100,
            "tasks_completed": 25,
            "decisions_made": 10,
            "funds_mobilized": 50000
        }
        result = build_metrics_row_html(metrics)
        
        assert "100" in result  # people_reached
        assert "25" in result   # tasks_completed
        assert "10" in result   # decisions_made
        assert "50,000" in result  # funds_mobilized formatted
        print("Metrics row HTML generated correctly")
    
    def test_get_impact_report_email_template(self):
        """Test full impact report email template generation"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.email_templates import get_impact_report_email_template
        
        html = get_impact_report_email_template(
            room_title="Test Council Room",
            report_period="March 1 - March 31, 2026",
            metrics={"people_reached": 50, "tasks_completed": 10, "decisions_made": 5, "funds_mobilized": 10000},
            achievements=[{"emoji": "✅", "title": "Test", "description": "Test desc"}],
            contributors=[{"name": "Test User", "contribution": "5 messages", "score": 50}],
            decisions=[{"title": "Test Decision", "result": "Approved"}],
            next_steps=["Step 1", "Step 2"],
            custom_note="Test note"
        )
        
        assert "Test Council Room" in html
        assert "March 1 - March 31, 2026" in html
        assert "MONTHLY IMPACT REPORT" in html
        assert "GCN" in html
        print("Full impact report email template generated correctly")
    
    def test_get_reminder_email_template(self):
        """Test reminder email template generation"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.email_templates import get_reminder_email_template
        
        html = get_reminder_email_template(
            room_title="Test Council Room",
            send_date="April 1, 2026",
            room_id="test-room-id",
            snooze_token="test-token",
            days_until=3
        )
        
        assert "Test Council Room" in html
        assert "3 days" in html
        assert "Impact Report Reminder" in html
        assert "Snooze" in html
        print("Reminder email template generated correctly")


class TestImpactReportSchedulerIntegration:
    """Test that impact_report_scheduler uses email_templates correctly"""
    
    def test_scheduler_imports_email_templates(self):
        """Verify scheduler imports from email_templates module"""
        import sys
        sys.path.insert(0, '/app/backend')
        
        # This should not raise ImportError
        from core.impact_report_scheduler import (
            get_impact_report_html,
            get_reminder_email_html
        )
        
        assert callable(get_impact_report_html)
        assert callable(get_reminder_email_html)
        print("Impact report scheduler correctly imports email template functions")
    
    def test_get_impact_report_html_delegates_to_template(self):
        """Test that get_impact_report_html delegates to email_templates"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.impact_report_scheduler import get_impact_report_html
        
        html = get_impact_report_html(
            room_title="Delegation Test Room",
            report_period="Test Period",
            metrics={"people_reached": 10, "tasks_completed": 5, "decisions_made": 2, "funds_mobilized": 1000},
            achievements=[],
            contributors=[],
            decisions=[],
            next_steps=[],
            custom_note=""
        )
        
        assert "Delegation Test Room" in html
        assert "Test Period" in html
        print("get_impact_report_html correctly delegates to email_templates")
    
    def test_get_reminder_email_html_delegates_to_template(self):
        """Test that get_reminder_email_html delegates to email_templates"""
        import sys
        sys.path.insert(0, '/app/backend')
        from core.impact_report_scheduler import get_reminder_email_html
        
        html = get_reminder_email_html(
            room_title="Delegation Test Room",
            send_date="Test Date",
            room_id="test-id",
            snooze_token="test-token",
            days_until=3
        )
        
        assert "Delegation Test Room" in html
        assert "Test Date" in html
        print("get_reminder_email_html correctly delegates to email_templates")


class TestAuthentication:
    """Test login functionality after code changes"""
    
    def test_login_with_valid_credentials(self):
        """Test login with valid credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={
                "email": "alexandra.chen@gcnleader.com",
                "password": "GCNDemo123!"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == "alexandra.chen@gcnleader.com"
        print(f"Login successful for user: {data['user']['full_name']}")
        return data["token"]
    
    def test_login_with_invalid_credentials(self):
        """Test login with invalid credentials returns 401"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={
                "email": "invalid@example.com",
                "password": "wrongpassword"
            }
        )
        
        assert response.status_code == 401
        print("Invalid credentials correctly rejected with 401")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
