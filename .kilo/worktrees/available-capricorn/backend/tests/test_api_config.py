"""
Test API Configuration Routes for GCN Admin Dashboard
Tests the new admin API settings panel for managing third-party service API keys
"""
import pytest
import requests
import os

# Import shared configuration
from conftest import BASE_URL, TEST_ADMIN_EMAIL, TEST_ADMIN_PASSWORD

# Supported services to test
SUPPORTED_SERVICES = ["stripe", "resend", "emergent_llm", "openai"]


class TestAPIConfigEndpoints:
    """Test suite for /api/admin/config/* endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Authenticate
        login_response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_ADMIN_EMAIL, "password": TEST_ADMIN_PASSWORD}
        )
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.authenticated = True
        else:
            self.authenticated = False
            pytest.skip(f"Authentication failed: {login_response.status_code}")
    
    # ==================== GET /api/admin/config/status ====================
    
    def test_get_config_status_authenticated(self):
        """Test GET /api/admin/config/status returns list of all services with configuration status"""
        response = self.session.get(f"{BASE_URL}/api/admin/config/status")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "configs" in data, "Response should contain 'configs' key"
        
        configs = data["configs"]
        
        # Verify all supported services are present
        for service_id in SUPPORTED_SERVICES:
            assert service_id in configs, f"Service '{service_id}' should be in configs"
            
            service_config = configs[service_id]
            
            # Verify required fields for each service
            assert "configured" in service_config, f"'{service_id}' should have 'configured' field"
            assert "source" in service_config, f"'{service_id}' should have 'source' field"
            assert "enabled" in service_config, f"'{service_id}' should have 'enabled' field"
            assert "name" in service_config, f"'{service_id}' should have 'name' field"
            assert "description" in service_config, f"'{service_id}' should have 'description' field"
            assert "docs_url" in service_config, f"'{service_id}' should have 'docs_url' field"
            assert "icon" in service_config, f"'{service_id}' should have 'icon' field"
            
            # If configured, verify masked_key is present
            if service_config["configured"]:
                assert "masked_key" in service_config, f"Configured service '{service_id}' should have 'masked_key'"
                # Verify source is either 'database' or 'environment'
                assert service_config["source"] in ["database", "environment"], \
                    f"Source should be 'database' or 'environment', got '{service_config['source']}'"
    
    def test_get_config_status_unauthenticated(self):
        """Test GET /api/admin/config/status requires authentication"""
        unauthenticated_session = requests.Session()
        response = unauthenticated_session.get(f"{BASE_URL}/api/admin/config/status")
        
        # Should return 401 or 403
        assert response.status_code in [401, 403], \
            f"Expected 401/403 for unauthenticated request, got {response.status_code}"
    
    def test_get_config_status_service_metadata(self):
        """Test that service metadata is correctly returned"""
        response = self.session.get(f"{BASE_URL}/api/admin/config/status")
        
        assert response.status_code == 200
        configs = response.json()["configs"]
        
        # Verify Stripe metadata
        assert configs["stripe"]["name"] == "Stripe"
        assert "Payment" in configs["stripe"]["description"]
        assert configs["stripe"]["icon"] == "credit-card"
        
        # Verify Resend metadata
        assert configs["resend"]["name"] == "Resend"
        assert "Email" in configs["resend"]["description"]
        assert configs["resend"]["icon"] == "envelope"
        
        # Verify Emergent LLM metadata
        assert configs["emergent_llm"]["name"] == "Emergent LLM"
        assert "AI" in configs["emergent_llm"]["description"]
        assert configs["emergent_llm"]["icon"] == "brain"
        
        # Verify OpenAI metadata
        assert configs["openai"]["name"] == "OpenAI"
        assert configs["openai"]["icon"] == "sparkle"
    
    # ==================== GET /api/admin/config/services ====================
    
    def test_get_supported_services(self):
        """Test GET /api/admin/config/services returns list of supported services"""
        response = self.session.get(f"{BASE_URL}/api/admin/config/services")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "services" in data, "Response should contain 'services' key"
        
        services = data["services"]
        
        # Verify all supported services are present
        for service_id in SUPPORTED_SERVICES:
            assert service_id in services, f"Service '{service_id}' should be in services"
            
            service_info = services[service_id]
            assert "name" in service_info
            assert "description" in service_info
            assert "key_prefix" in service_info
            assert "docs_url" in service_info
            assert "required_env" in service_info
    
    # ==================== PUT /api/admin/config/{service_id} ====================
    
    def test_update_api_config_valid_key(self):
        """Test PUT /api/admin/config/{service_id} updates API key for a service"""
        # Use a test key with correct prefix for Stripe
        test_key = "sk_test_emergent_testing_key_12345"
        
        response = self.session.put(
            f"{BASE_URL}/api/admin/config/stripe",
            json={"api_key": test_key}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data
        assert "Stripe" in data["message"]
        assert data["service"] == "stripe"
        assert data["updated"] == True
        
        # Verify the config was saved by checking status
        status_response = self.session.get(f"{BASE_URL}/api/admin/config/status")
        assert status_response.status_code == 200
        
        stripe_config = status_response.json()["configs"]["stripe"]
        assert stripe_config["configured"] == True
        assert stripe_config["source"] == "database"
        # Verify key is masked
        assert "••••" in stripe_config["masked_key"]
    
    def test_update_api_config_invalid_prefix(self):
        """Test PUT /api/admin/config/{service_id} rejects invalid key prefix"""
        # Use an invalid key prefix for Stripe (should start with sk_)
        invalid_key = "invalid_key_without_proper_prefix"
        
        response = self.session.put(
            f"{BASE_URL}/api/admin/config/stripe",
            json={"api_key": invalid_key}
        )
        
        assert response.status_code == 400, f"Expected 400 for invalid prefix, got {response.status_code}"
        
        data = response.json()
        assert "detail" in data
        assert "prefix" in data["detail"].lower()
    
    def test_update_api_config_unsupported_service(self):
        """Test PUT /api/admin/config/{service_id} rejects unsupported service"""
        response = self.session.put(
            f"{BASE_URL}/api/admin/config/unsupported_service",
            json={"api_key": "some_key"}
        )
        
        assert response.status_code == 400, f"Expected 400 for unsupported service, got {response.status_code}"
        
        data = response.json()
        assert "detail" in data
        assert "unsupported" in data["detail"].lower()
    
    def test_update_api_config_toggle_enabled(self):
        """Test PUT /api/admin/config/{service_id} can toggle enabled status"""
        # First ensure the service is configured
        self.session.put(
            f"{BASE_URL}/api/admin/config/stripe",
            json={"api_key": "sk_test_toggle_test_key"}
        )
        
        # Disable the service
        response = self.session.put(
            f"{BASE_URL}/api/admin/config/stripe",
            json={"enabled": False}
        )
        
        assert response.status_code == 200
        
        # Verify it's disabled
        status_response = self.session.get(f"{BASE_URL}/api/admin/config/status")
        stripe_config = status_response.json()["configs"]["stripe"]
        assert stripe_config["enabled"] == False
        
        # Re-enable the service
        response = self.session.put(
            f"{BASE_URL}/api/admin/config/stripe",
            json={"enabled": True}
        )
        
        assert response.status_code == 200
        
        # Verify it's enabled
        status_response = self.session.get(f"{BASE_URL}/api/admin/config/status")
        stripe_config = status_response.json()["configs"]["stripe"]
        assert stripe_config["enabled"] == True
    
    def test_update_api_config_with_additional_config(self):
        """Test PUT /api/admin/config/{service_id} with additional config (e.g., sender_email for Resend)"""
        response = self.session.put(
            f"{BASE_URL}/api/admin/config/resend",
            json={
                "api_key": "re_test_resend_key_12345",
                "additional_config": {"sender_email": "test@example.com"}
            }
        )
        
        assert response.status_code == 200
        
        # Verify additional config was saved
        status_response = self.session.get(f"{BASE_URL}/api/admin/config/status")
        resend_config = status_response.json()["configs"]["resend"]
        assert resend_config["additional_config"].get("sender_email") == "test@example.com"
    
    # ==================== POST /api/admin/config/{service_id}/test ====================
    
    def test_test_api_connection_no_key(self):
        """Test POST /api/admin/config/{service_id}/test with no key configured"""
        # First delete any existing config
        self.session.delete(f"{BASE_URL}/api/admin/config/openai")
        
        response = self.session.post(f"{BASE_URL}/api/admin/config/openai/test")
        
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == False
        assert "No API key configured" in data.get("error", "")
    
    def test_test_api_connection_with_key(self):
        """Test POST /api/admin/config/{service_id}/test with key configured"""
        # Configure a test key first
        self.session.put(
            f"{BASE_URL}/api/admin/config/emergent_llm",
            json={"api_key": "sk-emergent-test-key-12345"}
        )
        
        response = self.session.post(f"{BASE_URL}/api/admin/config/emergent_llm/test")
        
        assert response.status_code == 200
        
        data = response.json()
        assert "success" in data
        assert "service" in data
        assert data["service"] == "emergent_llm"
        # For LLM services, it validates format only
        if data["success"]:
            assert "message" in data
    
    def test_test_api_connection_unsupported_service(self):
        """Test POST /api/admin/config/{service_id}/test with unsupported service"""
        response = self.session.post(f"{BASE_URL}/api/admin/config/unsupported_service/test")
        
        assert response.status_code == 400
    
    # ==================== DELETE /api/admin/config/{service_id} ====================
    
    def test_delete_api_config(self):
        """Test DELETE /api/admin/config/{service_id} removes database config"""
        # First configure a service
        self.session.put(
            f"{BASE_URL}/api/admin/config/openai",
            json={"api_key": "sk-test-openai-key-to-delete"}
        )
        
        # Verify it's configured
        status_response = self.session.get(f"{BASE_URL}/api/admin/config/status")
        openai_config = status_response.json()["configs"]["openai"]
        assert openai_config["configured"] == True
        assert openai_config["source"] == "database"
        
        # Delete the config
        response = self.session.delete(f"{BASE_URL}/api/admin/config/openai")
        
        assert response.status_code == 200
        
        data = response.json()
        assert "message" in data
        assert "deleted" in data["message"].lower() or "fall back" in data["message"].lower()
        
        # Verify it's no longer in database (may fall back to env var)
        status_response = self.session.get(f"{BASE_URL}/api/admin/config/status")
        openai_config = status_response.json()["configs"]["openai"]
        # Source should no longer be 'database'
        if openai_config["configured"]:
            assert openai_config["source"] == "environment"
    
    def test_delete_api_config_not_found(self):
        """Test DELETE /api/admin/config/{service_id} returns 404 if not in database"""
        # First ensure it's not in database
        self.session.delete(f"{BASE_URL}/api/admin/config/openai")
        
        # Try to delete again
        response = self.session.delete(f"{BASE_URL}/api/admin/config/openai")
        
        assert response.status_code == 404
    
    def test_delete_api_config_unsupported_service(self):
        """Test DELETE /api/admin/config/{service_id} with unsupported service"""
        response = self.session.delete(f"{BASE_URL}/api/admin/config/unsupported_service")
        
        assert response.status_code == 400
    
    # ==================== Admin Access Restriction ====================
    
    def test_admin_access_restriction(self):
        """Test that non-admin users cannot access API config endpoints"""
        # This test would require a non-admin user account
        # For now, we verify that unauthenticated requests are rejected
        unauthenticated_session = requests.Session()
        unauthenticated_session.headers.update({"Content-Type": "application/json"})
        
        # Test all endpoints
        endpoints = [
            ("GET", f"{BASE_URL}/api/admin/config/status"),
            ("GET", f"{BASE_URL}/api/admin/config/services"),
            ("PUT", f"{BASE_URL}/api/admin/config/stripe"),
            ("POST", f"{BASE_URL}/api/admin/config/stripe/test"),
            ("DELETE", f"{BASE_URL}/api/admin/config/stripe"),
        ]
        
        for method, url in endpoints:
            if method == "GET":
                response = unauthenticated_session.get(url)
            elif method == "PUT":
                response = unauthenticated_session.put(url, json={"api_key": "test"})
            elif method == "POST":
                response = unauthenticated_session.post(url)
            elif method == "DELETE":
                response = unauthenticated_session.delete(url)
            
            assert response.status_code in [401, 403], \
                f"{method} {url} should require auth, got {response.status_code}"
    
    # ==================== Masked API Key Display ====================
    
    def test_masked_api_key_format(self):
        """Test that API keys are properly masked (show first 8 and last 4 characters)"""
        # Configure a service with a known key
        test_key = "sk_test_1234567890abcdefghijklmnop"
        
        self.session.put(
            f"{BASE_URL}/api/admin/config/stripe",
            json={"api_key": test_key}
        )
        
        # Get status and check masked key
        status_response = self.session.get(f"{BASE_URL}/api/admin/config/status")
        stripe_config = status_response.json()["configs"]["stripe"]
        
        masked_key = stripe_config["masked_key"]
        
        # Verify masking format: first 8 chars + •••• + last 4 chars
        assert masked_key.startswith(test_key[:8]), f"Masked key should start with first 8 chars"
        assert masked_key.endswith(test_key[-4:]), f"Masked key should end with last 4 chars"
        assert "••••" in masked_key, "Masked key should contain masking characters"
    
    # ==================== Source Badge Verification ====================
    
    def test_source_badge_database(self):
        """Test that source is 'database' when configured via dashboard"""
        self.session.put(
            f"{BASE_URL}/api/admin/config/stripe",
            json={"api_key": "sk_test_database_source_test"}
        )
        
        status_response = self.session.get(f"{BASE_URL}/api/admin/config/status")
        stripe_config = status_response.json()["configs"]["stripe"]
        
        assert stripe_config["source"] == "database"
    
    def test_source_badge_environment(self):
        """Test that source is 'environment' when configured via env var only"""
        # Delete database config for a service that has env var
        self.session.delete(f"{BASE_URL}/api/admin/config/emergent_llm")
        
        status_response = self.session.get(f"{BASE_URL}/api/admin/config/status")
        emergent_config = status_response.json()["configs"]["emergent_llm"]
        
        # If configured, source should be environment (since we deleted database config)
        if emergent_config["configured"]:
            assert emergent_config["source"] == "environment"


class TestAPIConfigCleanup:
    """Cleanup test data after tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        login_response = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_ADMIN_EMAIL, "password": TEST_ADMIN_PASSWORD}
        )
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        
        yield
        
        # Cleanup: Delete test configs
        for service in ["stripe", "resend", "openai"]:
            try:
                self.session.delete(f"{BASE_URL}/api/admin/config/{service}")
            except:
                pass
    
    def test_cleanup_test_configs(self):
        """Cleanup any test configurations created during testing"""
        # This test just ensures cleanup runs
        pass
