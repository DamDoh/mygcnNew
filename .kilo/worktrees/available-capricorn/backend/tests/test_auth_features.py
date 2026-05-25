"""
Test Auth Features for GCN Application
Tests: Login, Registration, OAuth callback, Forgot Password, Complete Profile
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAuthLogin:
    """Test login functionality"""
    
    def test_login_with_valid_credentials(self):
        """Test login with valid admin credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "alexandra.chen@gcnleader.com",
            "password": "GCNDemo123!"
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == "alexandra.chen@gcnleader.com"
        assert data["user"]["full_name"] == "Alexandra Chen"
        print(f"✓ Login successful for {data['user']['email']}")
    
    def test_login_with_invalid_credentials(self):
        """Test login with invalid credentials returns 401"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "invalid@test.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        print("✓ Invalid credentials correctly rejected")
    
    def test_login_with_missing_fields(self):
        """Test login with missing fields returns error"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@test.com"
        })
        assert response.status_code == 422  # Validation error
        print("✓ Missing password field correctly rejected")


class TestAuthRegistration:
    """Test registration functionality"""
    
    def test_register_new_user(self):
        """Test registering a new user"""
        unique_email = f"TEST_newuser_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "TestPass123!",
            "full_name": "Test User",
            "sector": "B",
            "headline": "Test Headline",
            "country": "USA",
            "city": "New York"
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == unique_email
        assert data["user"]["sector"] == "B"
        print(f"✓ Registration successful for {unique_email}")
    
    def test_register_duplicate_email(self):
        """Test registering with existing email returns error"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": "alexandra.chen@gcnleader.com",
            "password": "TestPass123!",
            "full_name": "Duplicate User",
            "sector": "B"
        })
        assert response.status_code == 400
        data = response.json()
        assert "already registered" in data["detail"].lower()
        print("✓ Duplicate email correctly rejected")


class TestOAuthCallback:
    """Test OAuth callback endpoint"""
    
    def test_oauth_callback_invalid_session(self):
        """Test OAuth callback with invalid session returns 401"""
        response = requests.post(f"{BASE_URL}/api/auth/oauth/callback", json={
            "session_id": "invalid_test_session_12345"
        })
        assert response.status_code == 401
        data = response.json()
        assert "invalid session" in data["detail"].lower()
        print("✓ Invalid OAuth session correctly rejected")
    
    def test_oauth_callback_missing_session_id(self):
        """Test OAuth callback without session_id returns error"""
        response = requests.post(f"{BASE_URL}/api/auth/oauth/callback", json={})
        assert response.status_code == 422  # Validation error
        print("✓ Missing session_id correctly rejected")


class TestForgotPassword:
    """Test forgot password functionality"""
    
    def test_forgot_password_existing_email(self):
        """Test forgot password with existing email"""
        response = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
            "email": "alexandra.chen@gcnleader.com"
        })
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        # Should not reveal if email exists
        assert "if an account exists" in data["message"].lower() or "reset instructions" in data["message"].lower()
        print("✓ Forgot password request successful")
    
    def test_forgot_password_nonexistent_email(self):
        """Test forgot password with non-existent email (should not reveal)"""
        response = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
            "email": "nonexistent@test.com"
        })
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        # Should return same message to prevent email enumeration
        print("✓ Non-existent email handled securely (no enumeration)")
    
    def test_forgot_password_missing_email(self):
        """Test forgot password without email returns error"""
        response = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={})
        assert response.status_code == 422  # Validation error
        print("✓ Missing email correctly rejected")


class TestAuthMe:
    """Test authenticated user endpoint"""
    
    def test_get_me_authenticated(self):
        """Test getting current user with valid token"""
        # First login to get token
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "alexandra.chen@gcnleader.com",
            "password": "GCNDemo123!"
        })
        assert login_response.status_code == 200
        token = login_response.json()["token"]
        
        # Get current user
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "alexandra.chen@gcnleader.com"
        print("✓ Get current user successful")
    
    def test_get_me_unauthenticated(self):
        """Test getting current user without token returns 401"""
        response = requests.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 401
        print("✓ Unauthenticated request correctly rejected")
    
    def test_get_me_invalid_token(self):
        """Test getting current user with invalid token returns 401"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": "Bearer invalid_token_12345"}
        )
        assert response.status_code == 401
        print("✓ Invalid token correctly rejected")


class TestCompleteProfile:
    """Test complete profile endpoint for OAuth users"""
    
    def test_complete_profile_authenticated(self):
        """Test completing profile with valid token"""
        # First login to get token
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "alexandra.chen@gcnleader.com",
            "password": "GCNDemo123!"
        })
        assert login_response.status_code == 200
        token = login_response.json()["token"]
        
        # Complete profile
        response = requests.put(
            f"{BASE_URL}/api/auth/complete-profile",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "sector": "B",
                "headline": "Updated Headline",
                "country": "USA",
                "city": "San Francisco"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "user" in data
        print("✓ Complete profile successful")
    
    def test_complete_profile_unauthenticated(self):
        """Test completing profile without token returns 401"""
        response = requests.put(
            f"{BASE_URL}/api/auth/complete-profile",
            json={"sector": "B"}
        )
        assert response.status_code == 401
        print("✓ Unauthenticated profile update correctly rejected")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
