"""
Auth login flow tests - email + phone login + /auth/me
Verifies fixes for: phone_login cookies/csrf parity, /auth/me bearer,
and login response structure used by frontend AuthContext.
"""
import os
import pytest
import requests
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://gcn-leaders-1.preview.emergentagent.com").rstrip("/")

EMAIL = TEST_USER_EMAIL
PASSWORD = TEST_USER_PASSWORD
PHONE = "+6512345678"


@pytest.fixture
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


class TestEmailLogin:
    def test_email_login_returns_full_payload(self, client):
        r = client.post(f"{BASE_URL}/api/auth/login",
                        json={"email": EMAIL, "password": PASSWORD})
        assert r.status_code == 200, r.text
        data = r.json()
        # Required fields for frontend
        assert "user" in data
        assert "access_token" in data
        assert "csrf_token" in data
        assert "refresh_token" in data
        assert isinstance(data["access_token"], str) and len(data["access_token"]) > 10
        assert data["user"].get("email") == EMAIL
        # HttpOnly cookie set
        cookies = {c.name: c for c in client.cookies}
        assert any(k in cookies for k in ("gcn_token", "access_token")), f"cookies={list(cookies)}"

    def test_email_login_invalid_password(self, client):
        r = client.post(f"{BASE_URL}/api/auth/login",
                        json={"email": EMAIL, "password": "wrongpass"})
        assert r.status_code in (400, 401, 403), r.text


class TestPhoneLogin:
    def test_phone_login_returns_full_payload(self, client):
        r = client.post(f"{BASE_URL}/api/auth/phone/login",
                        json={"phone": PHONE, "password": PASSWORD})
        assert r.status_code == 200, r.text
        data = r.json()
        assert "user" in data
        assert "access_token" in data
        assert "csrf_token" in data
        assert "refresh_token" in data
        cookies = {c.name: c for c in client.cookies}
        assert any(k in cookies for k in ("gcn_token", "access_token")), f"cookies={list(cookies)}"


class TestGetMe:
    def test_get_me_with_bearer(self, client):
        r = client.post(f"{BASE_URL}/api/auth/login",
                        json={"email": EMAIL, "password": PASSWORD})
        assert r.status_code == 200
        token = r.json()["access_token"]
        # Use a fresh session so cookies aren't used
        s = requests.Session()
        s.headers.update({"Authorization": f"Bearer {token}"})
        me = s.get(f"{BASE_URL}/api/auth/me")
        assert me.status_code == 200, me.text
        me_data = me.json()
        assert me_data.get("email") == EMAIL
        assert me_data.get("full_name") == "Alexandra Chen"

    def test_get_me_without_auth(self):
        s = requests.Session()
        me = s.get(f"{BASE_URL}/api/auth/me")
        assert me.status_code == 401, me.text
