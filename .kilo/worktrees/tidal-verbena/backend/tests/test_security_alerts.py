"""
Security Alerts API Tests
Tests for email/Slack/in-app alerting feature for critical security events
"""
import pytest
import requests
import os
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
EMAIL = TEST_USER_EMAIL
PASSWORD = TEST_USER_PASSWORD


class TestSecurityAlertsAPI:
    """Security Alerts endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup: Get auth token for admin user"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get token
        login_response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.token = token
        else:
            pytest.skip(f"Login failed: {login_response.status_code} - {login_response.text}")
    
    # ============== GET /api/admin/security-alerts/settings ==============
    
    def test_get_alert_settings_returns_200(self):
        """GET /api/admin/security-alerts/settings returns 200 for admin"""
        response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/settings")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("PASS: GET /api/admin/security-alerts/settings returns 200")
    
    def test_get_alert_settings_has_required_fields(self):
        """GET /api/admin/security-alerts/settings returns all required fields"""
        response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/settings")
        assert response.status_code == 200
        data = response.json()
        
        # Check required fields
        required_fields = [
            "email_enabled", "slack_enabled", "inapp_enabled",
            "slack_webhook_url", "alert_recipients", "thresholds",
            "window_minutes", "cooldown_minutes"
        ]
        for field in required_fields:
            assert field in data, f"Missing field: {field}"
        
        # Check thresholds structure
        thresholds = data.get("thresholds", {})
        threshold_keys = ["failed_logins_per_ip", "failed_logins_global", "rate_limit_violations", "auth_blocked"]
        for key in threshold_keys:
            assert key in thresholds, f"Missing threshold: {key}"
        
        print(f"PASS: Alert settings has all required fields: {list(data.keys())}")
    
    def test_get_alert_settings_default_values(self):
        """GET /api/admin/security-alerts/settings returns correct default values"""
        response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/settings")
        assert response.status_code == 200
        data = response.json()
        
        # Verify default thresholds
        thresholds = data.get("thresholds", {})
        assert thresholds.get("failed_logins_per_ip") == 10, f"Expected 10, got {thresholds.get('failed_logins_per_ip')}"
        assert thresholds.get("failed_logins_global") == 25, f"Expected 25, got {thresholds.get('failed_logins_global')}"
        assert thresholds.get("rate_limit_violations") == 5, f"Expected 5, got {thresholds.get('rate_limit_violations')}"
        assert thresholds.get("auth_blocked") == 3, f"Expected 3, got {thresholds.get('auth_blocked')}"
        
        # Verify window/cooldown
        assert data.get("window_minutes") == 15, f"Expected 15, got {data.get('window_minutes')}"
        assert data.get("cooldown_minutes") == 30, f"Expected 30, got {data.get('cooldown_minutes')}"
        
        print("PASS: Default threshold values are correct")
    
    # ============== PUT /api/admin/security-alerts/settings ==============
    
    def test_update_alert_settings_returns_200(self):
        """PUT /api/admin/security-alerts/settings returns 200"""
        response = self.session.put(
            f"{BASE_URL}/api/admin/security-alerts/settings",
            json={"email_enabled": True}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("PASS: PUT /api/admin/security-alerts/settings returns 200")
    
    def test_update_alert_settings_persists_changes(self):
        """PUT /api/admin/security-alerts/settings persists changes"""
        # Update a setting
        new_window = 20
        update_response = self.session.put(
            f"{BASE_URL}/api/admin/security-alerts/settings",
            json={"window_minutes": new_window}
        )
        assert update_response.status_code == 200
        
        # Verify change persisted
        get_response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/settings")
        assert get_response.status_code == 200
        data = get_response.json()
        assert data.get("window_minutes") == new_window, f"Expected {new_window}, got {data.get('window_minutes')}"
        
        # Restore default
        self.session.put(
            f"{BASE_URL}/api/admin/security-alerts/settings",
            json={"window_minutes": 15}
        )
        print("PASS: Settings update persists correctly")
    
    def test_update_thresholds(self):
        """PUT /api/admin/security-alerts/settings can update thresholds"""
        new_thresholds = {
            "failed_logins_per_ip": 15,
            "failed_logins_global": 30,
            "rate_limit_violations": 8,
            "auth_blocked": 5
        }
        
        update_response = self.session.put(
            f"{BASE_URL}/api/admin/security-alerts/settings",
            json={"thresholds": new_thresholds}
        )
        assert update_response.status_code == 200
        
        # Verify
        get_response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/settings")
        data = get_response.json()
        thresholds = data.get("thresholds", {})
        
        assert thresholds.get("failed_logins_per_ip") == 15
        assert thresholds.get("failed_logins_global") == 30
        
        # Restore defaults
        self.session.put(
            f"{BASE_URL}/api/admin/security-alerts/settings",
            json={"thresholds": {
                "failed_logins_per_ip": 10,
                "failed_logins_global": 25,
                "rate_limit_violations": 5,
                "auth_blocked": 3
            }}
        )
        print("PASS: Thresholds update correctly")
    
    def test_toggle_notification_channels(self):
        """PUT /api/admin/security-alerts/settings can toggle channels"""
        # Get current state
        get_response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/settings")
        original = get_response.json()
        
        # Toggle email_enabled
        new_email_state = not original.get("email_enabled", True)
        update_response = self.session.put(
            f"{BASE_URL}/api/admin/security-alerts/settings",
            json={"email_enabled": new_email_state}
        )
        assert update_response.status_code == 200
        
        # Verify
        verify_response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/settings")
        data = verify_response.json()
        assert data.get("email_enabled") == new_email_state
        
        # Restore
        self.session.put(
            f"{BASE_URL}/api/admin/security-alerts/settings",
            json={"email_enabled": original.get("email_enabled", True)}
        )
        print("PASS: Notification channel toggle works")
    
    # ============== GET /api/admin/security-alerts/history ==============
    
    def test_get_alert_history_returns_200(self):
        """GET /api/admin/security-alerts/history returns 200"""
        response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/history")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("PASS: GET /api/admin/security-alerts/history returns 200")
    
    def test_get_alert_history_returns_alerts_array(self):
        """GET /api/admin/security-alerts/history returns alerts array"""
        response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/history")
        assert response.status_code == 200
        data = response.json()
        
        assert "alerts" in data, "Response missing 'alerts' field"
        assert isinstance(data["alerts"], list), "alerts should be a list"
        print(f"PASS: Alert history returns {len(data['alerts'])} alerts")
    
    def test_get_alert_history_with_limit(self):
        """GET /api/admin/security-alerts/history respects limit param"""
        response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/history?limit=5")
        assert response.status_code == 200
        data = response.json()
        
        assert len(data.get("alerts", [])) <= 5, "Should respect limit parameter"
        print("PASS: Alert history respects limit parameter")
    
    def test_alert_history_entry_structure(self):
        """Alert history entries have correct structure"""
        response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/history")
        assert response.status_code == 200
        data = response.json()
        
        if len(data.get("alerts", [])) > 0:
            alert = data["alerts"][0]
            expected_fields = ["id", "alert_key", "alert_type", "severity", "message", "details", "created_at"]
            for field in expected_fields:
                assert field in alert, f"Alert missing field: {field}"
            print(f"PASS: Alert entry has correct structure: {list(alert.keys())}")
        else:
            print("SKIP: No alerts in history to verify structure")
    
    # ============== POST /api/admin/security-alerts/test ==============
    
    def test_send_test_alert_returns_200(self):
        """POST /api/admin/security-alerts/test returns 200"""
        response = self.session.post(f"{BASE_URL}/api/admin/security-alerts/test")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("PASS: POST /api/admin/security-alerts/test returns 200")
    
    def test_send_test_alert_returns_results(self):
        """POST /api/admin/security-alerts/test returns channel results"""
        response = self.session.post(f"{BASE_URL}/api/admin/security-alerts/test")
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data, "Response missing 'message' field"
        assert "results" in data, "Response missing 'results' field"
        
        results = data.get("results", {})
        # Should have results for each channel
        assert "email" in results, "Missing email result"
        assert "slack" in results, "Missing slack result"
        assert "inapp" in results, "Missing inapp result"
        
        print(f"PASS: Test alert results: {results}")
    
    def test_test_alert_logs_to_history(self):
        """POST /api/admin/security-alerts/test logs alert to history"""
        # Get current history count
        before_response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/history?limit=50")
        before_count = len(before_response.json().get("alerts", []))
        
        # Send test alert
        test_response = self.session.post(f"{BASE_URL}/api/admin/security-alerts/test")
        assert test_response.status_code == 200
        
        # Check history increased
        after_response = self.session.get(f"{BASE_URL}/api/admin/security-alerts/history?limit=50")
        after_count = len(after_response.json().get("alerts", []))
        
        assert after_count >= before_count, "Test alert should be logged to history"
        
        # Verify latest alert is test type
        alerts = after_response.json().get("alerts", [])
        if alerts:
            latest = alerts[0]
            assert latest.get("alert_type") == "test", f"Expected test alert, got {latest.get('alert_type')}"
        
        print("PASS: Test alert logged to history")
    
    # ============== Non-admin access (403) ==============
    
    def test_non_admin_cannot_access_settings(self):
        """Non-admin users get 403 on security-alerts/settings"""
        # Create a session without auth
        no_auth_session = requests.Session()
        no_auth_session.headers.update({"Content-Type": "application/json"})
        
        response = no_auth_session.get(f"{BASE_URL}/api/admin/security-alerts/settings")
        # Should be 401 (no auth) or 403 (not admin)
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print(f"PASS: Unauthenticated request returns {response.status_code}")
    
    def test_non_admin_cannot_update_settings(self):
        """Non-admin users get 403 on PUT security-alerts/settings"""
        no_auth_session = requests.Session()
        no_auth_session.headers.update({"Content-Type": "application/json"})
        
        response = no_auth_session.put(
            f"{BASE_URL}/api/admin/security-alerts/settings",
            json={"email_enabled": False}
        )
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print(f"PASS: Unauthenticated PUT returns {response.status_code}")
    
    def test_non_admin_cannot_access_history(self):
        """Non-admin users get 403 on security-alerts/history"""
        no_auth_session = requests.Session()
        no_auth_session.headers.update({"Content-Type": "application/json"})
        
        response = no_auth_session.get(f"{BASE_URL}/api/admin/security-alerts/history")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print(f"PASS: Unauthenticated history request returns {response.status_code}")
    
    def test_non_admin_cannot_send_test_alert(self):
        """Non-admin users get 403 on POST security-alerts/test"""
        no_auth_session = requests.Session()
        no_auth_session.headers.update({"Content-Type": "application/json"})
        
        response = no_auth_session.post(f"{BASE_URL}/api/admin/security-alerts/test")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print(f"PASS: Unauthenticated test alert returns {response.status_code}")
    
    # ============== Security Dashboard still works ==============
    
    def test_security_dashboard_still_works(self):
        """GET /api/admin/security-dashboard still returns 200"""
        response = self.session.get(f"{BASE_URL}/api/admin/security-dashboard")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "header_compliance" in data
        assert "threats" in data
        assert "daily_breakdown" in data
        
        print("PASS: Security Dashboard API still works correctly")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
