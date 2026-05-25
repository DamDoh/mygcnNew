"""
Test Auth Login Endpoints for GCN Backend
Tests phone login, email login, passkey endpoints, and country codes
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from requirements
PHONE_CREDENTIALS = {
    "phone": "+6512345678",
    "password": "GCNDemo123!"
}

EMAIL_CREDENTIALS = {
    "email": "leader1@gcn-council.org",
    "password": "GCNDemo123!"
}


class TestCountryCodes:
    """Test country codes endpoint"""
    
    def test_get_country_codes(self):
        """Test GET /api/auth/country-codes returns list of country codes"""
        response = requests.get(f"{BASE_URL}/api/auth/country-codes")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "country_codes" in data, "Response should contain 'country_codes' key"
        assert isinstance(data["country_codes"], list), "country_codes should be a list"
        assert len(data["country_codes"]) > 0, "country_codes should not be empty"
        
        # Check structure of first country code
        first_code = data["country_codes"][0]
        assert "code" in first_code, "Country code should have 'code' field"
        assert "country" in first_code, "Country code should have 'country' field"
        assert "flag" in first_code, "Country code should have 'flag' field"
        
        # Check Singapore is in the list
        singapore = next((c for c in data["country_codes"] if c["code"] == "+65"), None)
        assert singapore is not None, "Singapore (+65) should be in country codes"
        assert singapore["country"] == "Singapore", "Singapore country name should match"
        print(f"PASS: Found {len(data['country_codes'])} country codes including Singapore")


class TestPhoneLogin:
    """Test phone login endpoint"""
    
    def test_phone_login_success(self):
        """Test POST /api/auth/phone/login with valid credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/phone/login",
            json=PHONE_CREDENTIALS,
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "token" in data, "Response should contain 'token'"
        assert "user" in data, "Response should contain 'user'"
        assert isinstance(data["token"], str), "Token should be a string"
        assert len(data["token"]) > 0, "Token should not be empty"
        
        # Verify user data
        user = data["user"]
        assert "id" in user, "User should have 'id'"
        assert "email" in user, "User should have 'email'"
        print(f"PASS: Phone login successful for user {user.get('email')}")
    
    def test_phone_login_invalid_credentials(self):
        """Test POST /api/auth/phone/login with invalid credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/phone/login",
            json={"phone": "+6599999999", "password": "wrongpassword"},
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: Invalid phone credentials correctly rejected with 401")
    
    def test_phone_login_invalid_format(self):
        """Test POST /api/auth/phone/login with invalid phone format"""
        response = requests.post(
            f"{BASE_URL}/api/auth/phone/login",
            json={"phone": "12345", "password": "password"},
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print("PASS: Invalid phone format correctly rejected with 400")


class TestEmailLogin:
    """Test email login endpoint"""
    
    def test_email_login_success(self):
        """Test POST /api/auth/login with valid email credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json=EMAIL_CREDENTIALS,
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "token" in data, "Response should contain 'token'"
        assert "user" in data, "Response should contain 'user'"
        
        # Verify user data matches email
        user = data["user"]
        assert user["email"] == EMAIL_CREDENTIALS["email"], "User email should match login email"
        print(f"PASS: Email login successful for {user['email']}")
    
    def test_email_login_invalid_credentials(self):
        """Test POST /api/auth/login with invalid credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "wrong@example.com", "password": "wrongpassword"},
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: Invalid email credentials correctly rejected with 401")


class TestPasskeyEndpoints:
    """Test passkey/WebAuthn endpoints"""
    
    def test_passkey_login_start(self):
        """Test POST /api/auth/passkey/login/start returns challenge"""
        response = requests.post(
            f"{BASE_URL}/api/auth/passkey/login/start",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "challenge" in data, "Response should contain 'challenge'"
        assert "challenge_id" in data, "Response should contain 'challenge_id'"
        assert "timeout" in data, "Response should contain 'timeout'"
        assert "allowCredentials" in data, "Response should contain 'allowCredentials'"
        assert "userVerification" in data, "Response should contain 'userVerification'"
        
        # Verify challenge is a non-empty string
        assert isinstance(data["challenge"], str), "Challenge should be a string"
        assert len(data["challenge"]) > 0, "Challenge should not be empty"
        print(f"PASS: Passkey login start returned challenge: {data['challenge'][:20]}...")
    
    def test_passkey_register_start_requires_auth(self):
        """Test POST /api/auth/passkey/register/start requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/auth/passkey/register/start",
            headers={"Content-Type": "application/json"}
        )
        # Should return 401 or 403 without auth token
        assert response.status_code in [401, 403, 422], f"Expected 401/403/422, got {response.status_code}"
        print("PASS: Passkey register start correctly requires authentication")


class TestAuthMe:
    """Test authenticated user endpoint"""
    
    def test_get_me_requires_auth(self):
        """Test GET /api/auth/me requires authentication"""
        response = requests.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code in [401, 403, 422], f"Expected 401/403/422, got {response.status_code}"
        print("PASS: /api/auth/me correctly requires authentication")
    
    def test_get_me_with_valid_token(self):
        """Test GET /api/auth/me with valid token returns user data"""
        # First login to get token
        login_response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json=EMAIL_CREDENTIALS,
            headers={"Content-Type": "application/json"}
        )
        assert login_response.status_code == 200, "Login should succeed"
        token = login_response.json()["token"]
        
        # Now test /me endpoint
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "email" in data, "Response should contain 'email'"
        assert data["email"] == EMAIL_CREDENTIALS["email"], "Email should match logged in user"
        print(f"PASS: /api/auth/me returned user data for {data['email']}")


class TestForgotPassword:
    """Test forgot password endpoint"""
    
    def test_forgot_password_valid_email(self):
        """Test POST /api/auth/forgot-password with valid email"""
        response = requests.post(
            f"{BASE_URL}/api/auth/forgot-password",
            json={"email": EMAIL_CREDENTIALS["email"]},
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        print(f"PASS: Forgot password returned message: {data['message']}")
    
    def test_forgot_password_invalid_email(self):
        """Test POST /api/auth/forgot-password with non-existent email (should still return 200)"""
        response = requests.post(
            f"{BASE_URL}/api/auth/forgot-password",
            json={"email": "nonexistent@example.com"},
            headers={"Content-Type": "application/json"}
        )
        # Should return 200 to prevent email enumeration
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: Forgot password correctly returns 200 for non-existent email (prevents enumeration)")


class TestHealthCheck:
    """Test health endpoint"""
    
    def test_health_check(self):
        """Test GET /api/health returns healthy status"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("status") == "healthy", "Status should be 'healthy'"
        print(f"PASS: Health check returned status: {data.get('status')}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
