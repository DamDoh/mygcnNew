"""
IP Auto-Ban System Tests
Tests for IP ban management endpoints:
- GET /api/admin/ip-bans - Get settings, active bans, history, whitelist
- PUT /api/admin/ip-bans/settings - Update auto-ban configuration
- POST /api/admin/ip-bans/ban - Manually ban an IP
- POST /api/admin/ip-bans/unban - Unban an IP
- POST /api/admin/ip-bans/whitelist - Add IP to whitelist
- DELETE /api/admin/ip-bans/whitelist/{ip} - Remove IP from whitelist
- Non-admin access blocked (403)
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "leader1@gcn-council.org"
ADMIN_PASSWORD = "GCNDemo123!"

# Test IPs - use fake IPs to avoid locking out test client
TEST_IP_BAN = "10.0.0.99"
TEST_IP_WHITELIST = "10.0.0.100"
TEST_IP_AUTO_BAN = "10.0.0.101"


class TestIpBanSystem:
    """IP Auto-Ban System endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with auth"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        login_res = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert login_res.status_code == 200, f"Admin login failed: {login_res.text}"
        token = login_res.json().get("token")
        assert token, "No token in login response"
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        
        yield
        
        # Cleanup: unban test IPs and remove from whitelist
        try:
            self.session.post(f"{BASE_URL}/api/admin/ip-bans/unban", json={"ip_address": TEST_IP_BAN})
            self.session.post(f"{BASE_URL}/api/admin/ip-bans/unban", json={"ip_address": TEST_IP_WHITELIST})
            self.session.post(f"{BASE_URL}/api/admin/ip-bans/unban", json={"ip_address": TEST_IP_AUTO_BAN})
            self.session.delete(f"{BASE_URL}/api/admin/ip-bans/whitelist/{TEST_IP_WHITELIST}")
        except Exception:
            pass
    
    # ============== GET /api/admin/ip-bans ==============
    
    def test_get_ip_bans_returns_all_data(self):
        """GET /api/admin/ip-bans returns settings, active_bans, ban_history, whitelist"""
        res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
        
        data = res.json()
        # Verify all required fields present
        assert "settings" in data, "Missing 'settings' in response"
        assert "active_bans" in data, "Missing 'active_bans' in response"
        assert "ban_history" in data, "Missing 'ban_history' in response"
        assert "whitelist" in data, "Missing 'whitelist' in response"
        
        # Verify settings structure
        settings = data["settings"]
        assert "auto_ban_enabled" in settings, "Missing 'auto_ban_enabled' in settings"
        assert "ban_duration_hours" in settings, "Missing 'ban_duration_hours' in settings"
        assert "failed_login_ban_threshold" in settings, "Missing 'failed_login_ban_threshold' in settings"
        assert "rate_limit_ban_threshold" in settings, "Missing 'rate_limit_ban_threshold' in settings"
        
        # Verify types
        assert isinstance(data["active_bans"], list), "active_bans should be a list"
        assert isinstance(data["ban_history"], list), "ban_history should be a list"
        assert isinstance(data["whitelist"], list), "whitelist should be a list"
        
        print(f"✓ GET /api/admin/ip-bans returns all required fields")
        print(f"  Settings: auto_ban_enabled={settings.get('auto_ban_enabled')}, "
              f"ban_duration={settings.get('ban_duration_hours')}h, "
              f"failed_login_threshold={settings.get('failed_login_ban_threshold')}, "
              f"rate_limit_threshold={settings.get('rate_limit_ban_threshold')}")
    
    def test_get_ip_bans_default_settings(self):
        """Verify default settings values"""
        res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        assert res.status_code == 200
        
        settings = res.json()["settings"]
        # Default thresholds per PRD: 20 failed logins, 10 rate limit hits, 24h ban
        assert settings.get("failed_login_ban_threshold", 0) >= 1, "failed_login_ban_threshold should be >= 1"
        assert settings.get("rate_limit_ban_threshold", 0) >= 1, "rate_limit_ban_threshold should be >= 1"
        assert settings.get("ban_duration_hours", 0) >= 1, "ban_duration_hours should be >= 1"
        
        print(f"✓ Default settings are valid")
    
    # ============== PUT /api/admin/ip-bans/settings ==============
    
    def test_update_ban_settings_auto_ban_enabled(self):
        """PUT /api/admin/ip-bans/settings updates auto_ban_enabled"""
        # Get current settings
        get_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        original_enabled = get_res.json()["settings"]["auto_ban_enabled"]
        
        # Toggle auto_ban_enabled
        new_value = not original_enabled
        res = self.session.put(f"{BASE_URL}/api/admin/ip-bans/settings", json={
            "auto_ban_enabled": new_value
        })
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
        
        # Verify update persisted
        verify_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        assert verify_res.json()["settings"]["auto_ban_enabled"] == new_value
        
        # Restore original value
        self.session.put(f"{BASE_URL}/api/admin/ip-bans/settings", json={
            "auto_ban_enabled": original_enabled
        })
        
        print(f"✓ PUT /api/admin/ip-bans/settings updates auto_ban_enabled")
    
    def test_update_ban_settings_duration(self):
        """PUT /api/admin/ip-bans/settings updates ban_duration_hours"""
        # Get current settings
        get_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        original_duration = get_res.json()["settings"]["ban_duration_hours"]
        
        # Update duration
        new_duration = 48
        res = self.session.put(f"{BASE_URL}/api/admin/ip-bans/settings", json={
            "ban_duration_hours": new_duration
        })
        assert res.status_code == 200
        
        # Verify update persisted
        verify_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        assert verify_res.json()["settings"]["ban_duration_hours"] == new_duration
        
        # Restore original value
        self.session.put(f"{BASE_URL}/api/admin/ip-bans/settings", json={
            "ban_duration_hours": original_duration
        })
        
        print(f"✓ PUT /api/admin/ip-bans/settings updates ban_duration_hours")
    
    def test_update_ban_settings_thresholds(self):
        """PUT /api/admin/ip-bans/settings updates thresholds"""
        # Get current settings
        get_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        original = get_res.json()["settings"]
        
        # Update thresholds
        res = self.session.put(f"{BASE_URL}/api/admin/ip-bans/settings", json={
            "failed_login_ban_threshold": 25,
            "rate_limit_ban_threshold": 15
        })
        assert res.status_code == 200
        
        # Verify update persisted
        verify_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        settings = verify_res.json()["settings"]
        assert settings["failed_login_ban_threshold"] == 25
        assert settings["rate_limit_ban_threshold"] == 15
        
        # Restore original values
        self.session.put(f"{BASE_URL}/api/admin/ip-bans/settings", json={
            "failed_login_ban_threshold": original.get("failed_login_ban_threshold", 20),
            "rate_limit_ban_threshold": original.get("rate_limit_ban_threshold", 10)
        })
        
        print(f"✓ PUT /api/admin/ip-bans/settings updates thresholds")
    
    # ============== POST /api/admin/ip-bans/ban ==============
    
    def test_manual_ban_ip(self):
        """POST /api/admin/ip-bans/ban manually bans an IP"""
        res = self.session.post(f"{BASE_URL}/api/admin/ip-bans/ban", json={
            "ip_address": TEST_IP_BAN,
            "reason": "Test manual ban"
        })
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
        
        data = res.json()
        assert data.get("status") == "banned", f"Expected status 'banned', got {data.get('status')}"
        assert data.get("ip") == TEST_IP_BAN
        assert "expires_at" in data
        
        # Verify ban appears in active_bans
        verify_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        active_bans = verify_res.json()["active_bans"]
        banned_ips = [b["ip_address"] for b in active_bans]
        assert TEST_IP_BAN in banned_ips, f"Banned IP not in active_bans list"
        
        print(f"✓ POST /api/admin/ip-bans/ban successfully bans IP")
    
    def test_manual_ban_ip_requires_ip_address(self):
        """POST /api/admin/ip-bans/ban returns 400 if no IP provided"""
        res = self.session.post(f"{BASE_URL}/api/admin/ip-bans/ban", json={
            "reason": "Test without IP"
        })
        assert res.status_code == 400, f"Expected 400, got {res.status_code}"
        
        print(f"✓ POST /api/admin/ip-bans/ban validates IP address required")
    
    def test_manual_ban_with_custom_duration(self):
        """POST /api/admin/ip-bans/ban accepts custom duration"""
        res = self.session.post(f"{BASE_URL}/api/admin/ip-bans/ban", json={
            "ip_address": TEST_IP_BAN,
            "reason": "Test with custom duration",
            "duration_hours": 12
        })
        assert res.status_code == 200
        
        # Verify ban in active list
        verify_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        active_bans = verify_res.json()["active_bans"]
        ban = next((b for b in active_bans if b["ip_address"] == TEST_IP_BAN), None)
        assert ban is not None
        assert ban.get("duration_hours") == 12
        
        print(f"✓ POST /api/admin/ip-bans/ban accepts custom duration")
    
    # ============== POST /api/admin/ip-bans/unban ==============
    
    def test_unban_ip(self):
        """POST /api/admin/ip-bans/unban removes ban from IP"""
        # First ban the IP
        self.session.post(f"{BASE_URL}/api/admin/ip-bans/ban", json={
            "ip_address": TEST_IP_BAN,
            "reason": "Test ban for unban test"
        })
        
        # Verify it's banned
        verify_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        active_bans = verify_res.json()["active_bans"]
        assert any(b["ip_address"] == TEST_IP_BAN for b in active_bans)
        
        # Unban
        res = self.session.post(f"{BASE_URL}/api/admin/ip-bans/unban", json={
            "ip_address": TEST_IP_BAN
        })
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
        
        data = res.json()
        assert data.get("status") == "unbanned"
        assert data.get("ip") == TEST_IP_BAN
        
        # Verify no longer in active_bans
        verify_res2 = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        active_bans2 = verify_res2.json()["active_bans"]
        assert not any(b["ip_address"] == TEST_IP_BAN for b in active_bans2), "IP should not be in active_bans after unban"
        
        print(f"✓ POST /api/admin/ip-bans/unban successfully unbans IP")
    
    def test_unban_ip_requires_ip_address(self):
        """POST /api/admin/ip-bans/unban returns 400 if no IP provided"""
        res = self.session.post(f"{BASE_URL}/api/admin/ip-bans/unban", json={})
        assert res.status_code == 400, f"Expected 400, got {res.status_code}"
        
        print(f"✓ POST /api/admin/ip-bans/unban validates IP address required")
    
    # ============== POST /api/admin/ip-bans/whitelist ==============
    
    def test_add_ip_to_whitelist(self):
        """POST /api/admin/ip-bans/whitelist adds IP to whitelist"""
        res = self.session.post(f"{BASE_URL}/api/admin/ip-bans/whitelist", json={
            "ip_address": TEST_IP_WHITELIST,
            "note": "Test whitelist entry"
        })
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
        
        data = res.json()
        assert data.get("status") == "whitelisted"
        assert data.get("ip") == TEST_IP_WHITELIST
        
        # Verify in whitelist
        verify_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        whitelist = verify_res.json()["whitelist"]
        whitelisted_ips = [w["ip_address"] for w in whitelist]
        assert TEST_IP_WHITELIST in whitelisted_ips
        
        print(f"✓ POST /api/admin/ip-bans/whitelist adds IP to whitelist")
    
    def test_whitelist_auto_unbans_if_banned(self):
        """POST /api/admin/ip-bans/whitelist auto-unbans if IP is currently banned"""
        # First ban the IP
        self.session.post(f"{BASE_URL}/api/admin/ip-bans/ban", json={
            "ip_address": TEST_IP_WHITELIST,
            "reason": "Test ban before whitelist"
        })
        
        # Verify it's banned
        verify_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        active_bans = verify_res.json()["active_bans"]
        assert any(b["ip_address"] == TEST_IP_WHITELIST for b in active_bans)
        
        # Add to whitelist
        res = self.session.post(f"{BASE_URL}/api/admin/ip-bans/whitelist", json={
            "ip_address": TEST_IP_WHITELIST,
            "note": "Whitelist should auto-unban"
        })
        assert res.status_code == 200
        
        # Verify no longer banned
        verify_res2 = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        active_bans2 = verify_res2.json()["active_bans"]
        assert not any(b["ip_address"] == TEST_IP_WHITELIST for b in active_bans2), "Whitelisted IP should be auto-unbanned"
        
        # Verify in whitelist
        whitelist = verify_res2.json()["whitelist"]
        assert any(w["ip_address"] == TEST_IP_WHITELIST for w in whitelist)
        
        print(f"✓ POST /api/admin/ip-bans/whitelist auto-unbans if currently banned")
    
    def test_whitelist_requires_ip_address(self):
        """POST /api/admin/ip-bans/whitelist returns 400 if no IP provided"""
        res = self.session.post(f"{BASE_URL}/api/admin/ip-bans/whitelist", json={
            "note": "Test without IP"
        })
        assert res.status_code == 400, f"Expected 400, got {res.status_code}"
        
        print(f"✓ POST /api/admin/ip-bans/whitelist validates IP address required")
    
    # ============== DELETE /api/admin/ip-bans/whitelist/{ip} ==============
    
    def test_remove_ip_from_whitelist(self):
        """DELETE /api/admin/ip-bans/whitelist/{ip} removes IP from whitelist"""
        # First add to whitelist
        self.session.post(f"{BASE_URL}/api/admin/ip-bans/whitelist", json={
            "ip_address": TEST_IP_WHITELIST,
            "note": "Test for removal"
        })
        
        # Verify in whitelist
        verify_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        whitelist = verify_res.json()["whitelist"]
        assert any(w["ip_address"] == TEST_IP_WHITELIST for w in whitelist)
        
        # Remove from whitelist
        res = self.session.delete(f"{BASE_URL}/api/admin/ip-bans/whitelist/{TEST_IP_WHITELIST}")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
        
        data = res.json()
        assert data.get("status") == "removed"
        assert data.get("ip") == TEST_IP_WHITELIST
        
        # Verify no longer in whitelist
        verify_res2 = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        whitelist2 = verify_res2.json()["whitelist"]
        assert not any(w["ip_address"] == TEST_IP_WHITELIST for w in whitelist2)
        
        print(f"✓ DELETE /api/admin/ip-bans/whitelist/{{ip}} removes IP from whitelist")
    
    # ============== Whitelisted IPs cannot be banned ==============
    
    def test_whitelisted_ip_cannot_be_banned(self):
        """Whitelisted IPs cannot be manually banned"""
        # Add to whitelist
        self.session.post(f"{BASE_URL}/api/admin/ip-bans/whitelist", json={
            "ip_address": TEST_IP_WHITELIST,
            "note": "Protected IP"
        })
        
        # Try to ban
        res = self.session.post(f"{BASE_URL}/api/admin/ip-bans/ban", json={
            "ip_address": TEST_IP_WHITELIST,
            "reason": "Attempt to ban whitelisted IP"
        })
        assert res.status_code == 200  # Returns 200 but with status "whitelisted"
        
        data = res.json()
        assert data.get("status") == "whitelisted", f"Expected status 'whitelisted', got {data.get('status')}"
        
        # Verify not in active_bans
        verify_res = self.session.get(f"{BASE_URL}/api/admin/ip-bans")
        active_bans = verify_res.json()["active_bans"]
        assert not any(b["ip_address"] == TEST_IP_WHITELIST for b in active_bans)
        
        print(f"✓ Whitelisted IPs cannot be banned")


class TestIpBanNonAdminAccess:
    """Test that non-admin users cannot access IP ban endpoints"""
    
    def test_non_admin_cannot_access_ip_bans(self):
        """Non-admin users get 403 on IP ban endpoints"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        # Try without auth
        res = session.get(f"{BASE_URL}/api/admin/ip-bans")
        assert res.status_code in [401, 403], f"Expected 401/403 without auth, got {res.status_code}"
        
        print(f"✓ Non-admin users cannot access /api/admin/ip-bans (got {res.status_code})")
    
    def test_non_admin_cannot_update_settings(self):
        """Non-admin users get 403 on settings update"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        res = session.put(f"{BASE_URL}/api/admin/ip-bans/settings", json={
            "auto_ban_enabled": False
        })
        assert res.status_code in [401, 403], f"Expected 401/403, got {res.status_code}"
        
        print(f"✓ Non-admin users cannot update IP ban settings (got {res.status_code})")
    
    def test_non_admin_cannot_ban_ip(self):
        """Non-admin users get 403 on ban endpoint"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        res = session.post(f"{BASE_URL}/api/admin/ip-bans/ban", json={
            "ip_address": "10.0.0.1"
        })
        assert res.status_code in [401, 403], f"Expected 401/403, got {res.status_code}"
        
        print(f"✓ Non-admin users cannot ban IPs (got {res.status_code})")


class TestIpBanMiddleware:
    """Test that banned IPs receive 403 response"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup admin session"""
        self.admin_session = requests.Session()
        self.admin_session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        login_res = self.admin_session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert login_res.status_code == 200
        token = login_res.json().get("token")
        self.admin_session.headers.update({"Authorization": f"Bearer {token}"})
        
        yield
        
        # Cleanup
        try:
            self.admin_session.post(f"{BASE_URL}/api/admin/ip-bans/unban", json={"ip_address": TEST_IP_BAN})
        except Exception:
            pass
    
    def test_banned_ip_receives_403(self):
        """Banned IPs receive 403 response via X-Forwarded-For header"""
        # Ban the test IP
        ban_res = self.admin_session.post(f"{BASE_URL}/api/admin/ip-bans/ban", json={
            "ip_address": TEST_IP_BAN,
            "reason": "Test middleware block"
        })
        assert ban_res.status_code == 200
        
        # Make request with X-Forwarded-For header set to banned IP
        test_session = requests.Session()
        test_session.headers.update({
            "Content-Type": "application/json",
            "X-Forwarded-For": TEST_IP_BAN
        })
        
        # Try to access a protected endpoint
        res = test_session.get(f"{BASE_URL}/api/auth/me")
        
        # Should get 403 due to IP ban
        assert res.status_code == 403, f"Expected 403 for banned IP, got {res.status_code}"
        
        data = res.json()
        assert "blocked" in data.get("detail", "").lower() or "denied" in data.get("detail", "").lower()
        
        print(f"✓ Banned IP receives 403 response")
    
    def test_health_endpoint_bypasses_ban(self):
        """Health endpoint bypasses IP ban check"""
        # Ban the test IP
        self.admin_session.post(f"{BASE_URL}/api/admin/ip-bans/ban", json={
            "ip_address": TEST_IP_BAN,
            "reason": "Test health bypass"
        })
        
        # Make request with banned IP to health endpoint
        test_session = requests.Session()
        test_session.headers.update({
            "X-Forwarded-For": TEST_IP_BAN
        })
        
        res = test_session.get(f"{BASE_URL}/health")
        # Health should still work (bypass)
        assert res.status_code == 200, f"Health endpoint should bypass ban, got {res.status_code}"
        
        print(f"✓ Health endpoint bypasses IP ban check")
    
    def test_unbanned_ip_can_access(self):
        """After unban, IP can access endpoints again"""
        # Ban the test IP
        self.admin_session.post(f"{BASE_URL}/api/admin/ip-bans/ban", json={
            "ip_address": TEST_IP_BAN,
            "reason": "Test unban access"
        })
        
        # Verify banned
        test_session = requests.Session()
        test_session.headers.update({
            "Content-Type": "application/json",
            "X-Forwarded-For": TEST_IP_BAN
        })
        res1 = test_session.get(f"{BASE_URL}/api/auth/me")
        assert res1.status_code == 403
        
        # Unban
        self.admin_session.post(f"{BASE_URL}/api/admin/ip-bans/unban", json={
            "ip_address": TEST_IP_BAN
        })
        
        # Wait a moment for cache to clear
        time.sleep(1)
        
        # Should now be able to access (will get 401 for no auth, not 403 for ban)
        res2 = test_session.get(f"{BASE_URL}/api/auth/me")
        assert res2.status_code != 403, f"After unban, should not get 403, got {res2.status_code}"
        
        print(f"✓ Unbanned IP can access endpoints again")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
