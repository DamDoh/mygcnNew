"""
Security Dashboard API Tests
Tests for the new Security Dashboard widget in God's Eye admin panel
"""
import pytest
import requests
import os
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
EMAIL = TEST_USER_EMAIL
PASSWORD = TEST_USER_PASSWORD


class TestSecurityDashboardAPI:
    """Tests for /api/admin/security-dashboard endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token before each test"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        if response.status_code == 200:
            self.token = response.json().get("token")
            self.headers = {"Authorization": f"Bearer {self.token}"}
        else:
            pytest.skip("Authentication failed - skipping tests")
    
    def test_security_dashboard_returns_200(self):
        """Test that security dashboard endpoint returns 200 for admin user"""
        response = requests.get(
            f"{BASE_URL}/api/admin/security-dashboard",
            headers=self.headers
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: Security dashboard returns 200")
    
    def test_security_dashboard_has_header_compliance(self):
        """Test that response includes header compliance data"""
        response = requests.get(
            f"{BASE_URL}/api/admin/security-dashboard",
            headers=self.headers
        )
        data = response.json()
        
        assert "header_compliance" in data, "Missing header_compliance field"
        compliance = data["header_compliance"]
        
        assert "score" in compliance, "Missing compliance score"
        assert "headers" in compliance, "Missing headers list"
        assert compliance["score"] == 100, f"Expected 100% compliance, got {compliance['score']}%"
        
        # Verify all required headers are present
        header_names = [h["name"] for h in compliance["headers"]]
        required_headers = [
            "Strict-Transport-Security",
            "Content-Security-Policy",
            "X-Content-Type-Options",
            "X-Frame-Options",
            "X-XSS-Protection",
            "Referrer-Policy",
            "Permissions-Policy"
        ]
        for header in required_headers:
            assert header in header_names, f"Missing required header: {header}"
        
        print(f"PASS: Header compliance score is {compliance['score']}%")
    
    def test_security_dashboard_has_threats_data(self):
        """Test that response includes threat metrics"""
        response = requests.get(
            f"{BASE_URL}/api/admin/security-dashboard",
            headers=self.headers
        )
        data = response.json()
        
        assert "threats" in data, "Missing threats field"
        threats = data["threats"]
        
        # Check all required threat fields
        required_fields = [
            "failed_logins_24h",
            "failed_logins_7d",
            "rate_limit_violations_24h",
            "rate_limit_violations_7d",
            "blocked_auth_24h",
            "blocked_auth_7d",
            "suspicious_activity_24h"
        ]
        for field in required_fields:
            assert field in threats, f"Missing threat field: {field}"
            assert isinstance(threats[field], int), f"{field} should be an integer"
        
        print(f"PASS: Threats data present - Failed logins 24h: {threats['failed_logins_24h']}")
    
    def test_security_dashboard_has_daily_breakdown(self):
        """Test that response includes 7-day breakdown"""
        response = requests.get(
            f"{BASE_URL}/api/admin/security-dashboard",
            headers=self.headers
        )
        data = response.json()
        
        assert "daily_breakdown" in data, "Missing daily_breakdown field"
        breakdown = data["daily_breakdown"]
        
        assert len(breakdown) == 7, f"Expected 7 days, got {len(breakdown)}"
        
        for day in breakdown:
            assert "date" in day, "Missing date in daily breakdown"
            assert "failed_logins" in day, "Missing failed_logins in daily breakdown"
            assert "rate_limited" in day, "Missing rate_limited in daily breakdown"
        
        print(f"PASS: Daily breakdown has {len(breakdown)} days")
    
    def test_security_dashboard_has_recent_events(self):
        """Test that response includes recent security events"""
        response = requests.get(
            f"{BASE_URL}/api/admin/security-dashboard",
            headers=self.headers
        )
        data = response.json()
        
        assert "recent_events" in data, "Missing recent_events field"
        events = data["recent_events"]
        
        assert isinstance(events, list), "recent_events should be a list"
        
        # If there are events, verify structure
        if len(events) > 0:
            event = events[0]
            assert "event_type" in event, "Missing event_type in event"
            assert "created_at" in event, "Missing created_at in event"
            print(f"PASS: Recent events present - {len(events)} events found")
        else:
            print("PASS: Recent events list is empty (no security events)")
    
    def test_security_dashboard_has_user_security(self):
        """Test that response includes user security breakdown"""
        response = requests.get(
            f"{BASE_URL}/api/admin/security-dashboard",
            headers=self.headers
        )
        data = response.json()
        
        assert "user_security" in data, "Missing user_security field"
        user_sec = data["user_security"]
        
        required_fields = ["total_users", "oauth_users", "passkey_users", "banned_users"]
        for field in required_fields:
            assert field in user_sec, f"Missing user_security field: {field}"
            assert isinstance(user_sec[field], int), f"{field} should be an integer"
        
        print(f"PASS: User security - Total: {user_sec['total_users']}, OAuth: {user_sec['oauth_users']}, Passkey: {user_sec['passkey_users']}, Banned: {user_sec['banned_users']}")
    
    def test_security_dashboard_has_security_config(self):
        """Test that response includes security configuration"""
        response = requests.get(
            f"{BASE_URL}/api/admin/security-dashboard",
            headers=self.headers
        )
        data = response.json()
        
        assert "security_config" in data, "Missing security_config field"
        config = data["security_config"]
        
        required_fields = [
            "jwt_expiry_hours",
            "bcrypt_rounds",
            "auth_rate_limit",
            "global_rate_limit",
            "ws_max_connections",
            "ai_daily_limit",
            "cors_mode",
            "hsts_enabled",
            "csp_enabled"
        ]
        for field in required_fields:
            assert field in config, f"Missing security_config field: {field}"
        
        assert config["hsts_enabled"] == True, "HSTS should be enabled"
        assert config["csp_enabled"] == True, "CSP should be enabled"
        
        print(f"PASS: Security config - HSTS: {config['hsts_enabled']}, CSP: {config['csp_enabled']}")
    
    def test_security_dashboard_requires_auth(self):
        """Test that endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/security-dashboard")
        assert response.status_code in [401, 403], f"Expected 401/403 without auth, got {response.status_code}"
        print("PASS: Security dashboard requires authentication")


class TestAdminStatsAPI:
    """Tests for /api/admin/stats endpoint (Overview tab)"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token before each test"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        if response.status_code == 200:
            self.token = response.json().get("token")
            self.headers = {"Authorization": f"Bearer {self.token}"}
        else:
            pytest.skip("Authentication failed - skipping tests")
    
    def test_admin_stats_returns_200(self):
        """Test that admin stats endpoint returns 200"""
        response = requests.get(
            f"{BASE_URL}/api/admin/stats",
            headers=self.headers
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: Admin stats returns 200")
    
    def test_admin_stats_has_totals(self):
        """Test that admin stats includes totals"""
        response = requests.get(
            f"{BASE_URL}/api/admin/stats",
            headers=self.headers
        )
        data = response.json()
        
        assert "totals" in data, "Missing totals field"
        totals = data["totals"]
        
        required_fields = ["users", "solutions", "events", "war_rooms", "connections"]
        for field in required_fields:
            assert field in totals, f"Missing totals field: {field}"
        
        print(f"PASS: Admin stats totals - Users: {totals['users']}, Solutions: {totals['solutions']}")


class TestLoginPage:
    """Tests for login functionality"""
    
    def test_login_with_valid_credentials(self):
        """Test login with valid credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "token" in data, "Missing token in response"
        assert "user" in data, "Missing user in response"
        assert data["user"]["email"] == TEST_EMAIL, "Email mismatch"
        
        print("PASS: Login with valid credentials works")
    
    def test_login_with_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "invalid@test.com", "password": "wrongpassword"}
        )
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: Login with invalid credentials returns 401")


class TestLandingPage:
    """Tests for landing page"""
    
    def test_landing_page_loads(self):
        """Test that landing page returns 200"""
        response = requests.get(f"{BASE_URL}/")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: Landing page loads")
    
    def test_api_root_returns_200(self):
        """Test that API root returns 200"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: API root returns 200")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
