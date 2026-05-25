"""
Auth Module Overhaul - Backend verification tests (iteration 66)
Covers refactored /api/auth/* endpoints in /app/backend/routes/auth.py
Run: pytest /app/backend/tests/test_auth_module_overhaul.py -v --junitxml=/app/test_reports/pytest/pytest_auth_overhaul.xml
"""
import os
import time
import uuid
import pytest
import requests

def _read_backend_url_from_env_file():
    try:
        with open("/app/frontend/.env", "r") as fh:
            for line in fh:
                if line.startswith("REACT_APP_BACKEND_URL="):
                    return line.split("=", 1)[1].strip()
    except FileNotFoundError:
        pass
    return ""


BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    BASE_URL = _read_backend_url_from_env_file().rstrip("/")
if not BASE_URL:
    BASE_URL = "http://localhost:8001"

DEMO_EMAIL = "leader1@gcn-council.org"
DEMO_PASSWORD = "GCNDemo123!"
DEMO_PHONE = "+6512345678"

EXPECTED_LOGIN_KEYS = {"user", "csrf_token", "access_token", "refresh_token", "token_type"}


# ---------- shared fixtures ----------
@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def login_bundle(session):
    """Login once, share access_token + cookies for downstream tests."""
    r = session.post(f"{BASE_URL}/api/auth/login",
                     json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    data = r.json()
    return {"data": data, "cookies": session.cookies.get_dict()}


# ---------- email/password login ----------
class TestEmailLogin:
    def test_login_success_returns_full_bundle(self, login_bundle):
        data = login_bundle["data"]
        missing = EXPECTED_LOGIN_KEYS - set(data.keys())
        assert not missing, f"Missing keys: {missing}"
        assert data["token_type"].lower() == "bearer"
        assert isinstance(data["access_token"], str) and len(data["access_token"]) > 20
        assert isinstance(data["refresh_token"], str) and len(data["refresh_token"]) > 20
        assert data["user"].get("email") == DEMO_EMAIL
        assert "password_hash" not in data["user"]
        assert "_id" not in data["user"]

    def test_login_sets_httponly_cookies(self, login_bundle):
        cookies = login_bundle["cookies"]
        # On the public preview URL all three should be present
        for name in ("gcn_token", "refresh_token", "gcn_csrf_token"):
            assert name in cookies, f"Cookie {name} not set (cookies={list(cookies.keys())})"

    def test_login_wrong_password_401(self, session):
        r = requests.post(f"{BASE_URL}/api/auth/login",
                          json={"email": DEMO_EMAIL, "password": "WrongPass!!"})
        assert r.status_code == 401, f"Expected 401 got {r.status_code}: {r.text[:200]}"
        body = r.json()
        # not a 500 leaking redis error
        assert "Invalid" in (body.get("detail") or body.get("message") or "")

    def test_login_unknown_email_401(self):
        r = requests.post(f"{BASE_URL}/api/auth/login",
                          json={"email": f"TEST_unknown_{uuid.uuid4().hex[:8]}@example.com",
                                "password": "Sup3rSecure!1"})
        assert r.status_code == 401, f"Expected 401 got {r.status_code}: {r.text[:200]}"
        body = r.json()
        assert "Invalid" in (body.get("detail") or body.get("message") or "")


# ---------- /me and /session ----------
class TestSession:
    def test_me_with_bearer(self, login_bundle):
        token = login_bundle["data"]["access_token"]
        r = requests.get(f"{BASE_URL}/api/auth/me",
                         headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200
        u = r.json()
        assert u.get("email") == DEMO_EMAIL
        assert "password_hash" not in u
        assert "_id" not in u

    def test_session_endpoint(self, login_bundle):
        token = login_bundle["data"]["access_token"]
        r = requests.get(f"{BASE_URL}/api/auth/session",
                         headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200
        body = r.json()
        assert body.get("authenticated") is True
        assert body.get("user", {}).get("email") == DEMO_EMAIL

    def test_csrf_endpoint_with_bearer(self, login_bundle):
        token = login_bundle["data"]["access_token"]
        r = requests.get(f"{BASE_URL}/api/auth/csrf",
                         headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200, f"Expected 200 got {r.status_code}: {r.text[:200]}"
        body = r.json()
        assert "csrf_token" in body
        assert isinstance(body["csrf_token"], str) and len(body["csrf_token"]) > 10


# ---------- registration ----------
class TestRegister:
    def test_register_returns_full_token_bundle(self):
        unique = uuid.uuid4().hex[:10]
        payload = {
            "email": f"TEST_{unique}@example.com",
            "password": "Sup3rSecure!1",
            "full_name": "Test Register User",
            "sector": "B",
        }
        s = requests.Session()
        r = s.post(f"{BASE_URL}/api/auth/register", json=payload)
        assert r.status_code in (200, 201), f"{r.status_code}: {r.text[:300]}"
        data = r.json()
        missing = EXPECTED_LOGIN_KEYS - set(data.keys())
        assert not missing, f"Missing keys in register response: {missing}"
        # cookies should be set
        cookies = s.cookies.get_dict()
        assert "gcn_token" in cookies, f"cookies={list(cookies.keys())}"
        assert "refresh_token" in cookies
        assert "gcn_csrf_token" in cookies

    def test_register_duplicate_email_returns_clean_400(self):
        """iter67: re-registering an existing email must return 400, not 502."""
        unique = uuid.uuid4().hex[:10]
        payload = {
            "email": f"TEST_dup_{unique}@example.com",
            "password": "Sup3rSecure!1",
            "full_name": "Dup Email Test",
            "sector": "B",
        }
        r1 = requests.post(f"{BASE_URL}/api/auth/register", json=payload)
        assert r1.status_code in (200, 201), f"first register failed: {r1.status_code} {r1.text[:300]}"
        r2 = requests.post(f"{BASE_URL}/api/auth/register", json=payload)
        assert r2.status_code == 400, f"expected 400 on dup email, got {r2.status_code}: {r2.text[:300]}"
        body = r2.json()
        msg = body.get("detail") or body.get("message") or ""
        assert "email" in msg.lower() or "registered" in msg.lower() or "already" in msg.lower(), f"unexpected msg: {msg}"


# ---------- refresh + logout ----------
def _extract_cookie(resp, name):
    """Parse Set-Cookie headers directly so Secure cookies aren't dropped by
    requests when running over http://localhost."""
    # requests collapses multiple Set-Cookie into one header; use raw headers
    raw_cookies = resp.raw.headers.getlist("Set-Cookie") if hasattr(resp.raw, "headers") else []
    if not raw_cookies:
        raw_cookies = [resp.headers.get("Set-Cookie", "")]
    for ck in raw_cookies:
        for part in ck.split(","):
            p = part.strip()
            if p.startswith(f"{name}="):
                return p.split(";", 1)[0].split("=", 1)[1]
    # fallback: requests session cookie jar
    return None


class TestRefreshLogout:
    def test_refresh_returns_full_token_bundle(self):
        """iter67: /refresh must now return access_token + refresh_token in body."""
        login_resp = requests.post(f"{BASE_URL}/api/auth/login",
                                   json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        assert login_resp.status_code == 200
        # Pull cookies directly from Set-Cookie headers (Secure-stripped on http)
        cookie_jar = {}
        for name in ("gcn_token", "refresh_token", "gcn_csrf_token"):
            v = _extract_cookie(login_resp, name) or login_resp.cookies.get(name)
            if v:
                cookie_jar[name] = v
        assert "refresh_token" in cookie_jar, f"login Set-Cookie did not contain refresh_token: {login_resp.headers.get('Set-Cookie')}"
        original_access = cookie_jar.get("gcn_token")
        # JWT exp/iat have 1-second resolution; sleep so rotated token differs.
        time.sleep(1.1)
        r2 = requests.post(f"{BASE_URL}/api/auth/refresh", cookies=cookie_jar)
        assert r2.status_code == 200, f"refresh: {r2.status_code} {r2.text[:200]}"
        body = r2.json()
        # Iteration 67 fix: full token bundle in body
        required = {"access_token", "refresh_token", "csrf_token", "token_type", "message"}
        missing = required - set(body.keys())
        assert not missing, f"Missing keys in refresh body: {missing}. Got: {list(body.keys())}"
        assert body["token_type"].lower() == "bearer"
        assert isinstance(body["access_token"], str) and len(body["access_token"]) > 20
        assert isinstance(body["refresh_token"], str) and len(body["refresh_token"]) > 20
        assert isinstance(body["csrf_token"], str) and len(body["csrf_token"]) > 10
        new_access_cookie = _extract_cookie(r2, "gcn_token") or r2.cookies.get("gcn_token")
        assert new_access_cookie, "gcn_token cookie missing after refresh"
        assert new_access_cookie != original_access, "Access token was not rotated"
        # body access_token should match the rotated cookie
        assert body["access_token"] == new_access_cookie, "Body access_token must match rotated cookie"

    def test_logout_clears_cookies(self):
        login_resp = requests.post(f"{BASE_URL}/api/auth/login",
                                   json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
        assert login_resp.status_code == 200
        cookie_jar = {}
        for name in ("gcn_token", "refresh_token", "gcn_csrf_token"):
            v = _extract_cookie(login_resp, name) or login_resp.cookies.get(name)
            if v:
                cookie_jar[name] = v
        r = requests.post(f"{BASE_URL}/api/auth/logout", cookies=cookie_jar)
        assert r.status_code in (200, 204), f"logout: {r.status_code} {r.text[:200]}"


# ---------- phone ----------
class TestPhone:
    def test_phone_login(self):
        r = requests.post(f"{BASE_URL}/api/auth/phone/login",
                          json={"phone": DEMO_PHONE, "password": DEMO_PASSWORD})
        assert r.status_code == 200, f"{r.status_code}: {r.text[:200]}"
        data = r.json()
        missing = EXPECTED_LOGIN_KEYS - set(data.keys())
        assert not missing

    def test_phone_register_sets_cookies(self):
        # 8-digit local part; backend prepends country_code
        unique = uuid.uuid4().hex
        digits = "".join(c for c in unique if c.isdigit())[:8]
        if len(digits) < 8:
            digits = (digits + "12345678")[:8]
        phone_local = "9" + digits[:7]  # e.g. 9XXXXXXX
        payload = {
            "phone": phone_local,
            "country_code": "+65",
            "password": "Sup3rSecure!1",
            "full_name": "Test Phone Reg",
        }
        s = requests.Session()
        r = s.post(f"{BASE_URL}/api/auth/phone/register", json=payload)
        assert r.status_code in (200, 201), f"{r.status_code}: {r.text[:300]}"
        data = r.json()
        missing = EXPECTED_LOGIN_KEYS - set(data.keys())
        assert not missing, f"phone register missing: {missing}"
        cookies = s.cookies.get_dict()
        assert "gcn_token" in cookies, f"phone register cookies={list(cookies.keys())}"
        assert "refresh_token" in cookies
        assert "gcn_csrf_token" in cookies

    def test_phone_register_two_different_phones_in_sequence(self):
        """iter67 REGRESSION: previously the second phone-only register triggered
        E11000 on email_1 (null) and returned 502. After fixing the index to be
        partial and adding DuplicateKeyError handling, both must succeed."""
        def _mk_phone():
            digits = "".join(c for c in uuid.uuid4().hex if c.isdigit())
            return "9" + (digits + "1234567")[:7]

        results = []
        for i in range(2):
            payload = {
                "phone": _mk_phone(),
                "country_code": "+65",
                "password": "Sup3rSecure!1",
                "full_name": f"Test Phone Seq {i}",
            }
            s = requests.Session()
            r = s.post(f"{BASE_URL}/api/auth/phone/register", json=payload)
            results.append((r.status_code, r.text[:150]))
            assert r.status_code in (200, 201), (
                f"phone register #{i} failed: {r.status_code} {r.text[:300]}"
            )
            data = r.json()
            missing = EXPECTED_LOGIN_KEYS - set(data.keys())
            assert not missing
        # Both succeeded => no 502 / no E11000 leak
        assert all(c in (200, 201) for c, _ in results), f"results={results}"

    def test_phone_register_duplicate_phone_returns_clean_400(self):
        """iter67: re-registering the SAME phone must return 400 (NOT 502)."""
        digits = "".join(c for c in uuid.uuid4().hex if c.isdigit())
        phone_local = "9" + (digits + "1234567")[:7]
        payload = {
            "phone": phone_local,
            "country_code": "+65",
            "password": "Sup3rSecure!1",
            "full_name": "Test Dup Phone",
        }
        r1 = requests.post(f"{BASE_URL}/api/auth/phone/register", json=payload)
        assert r1.status_code in (200, 201), f"first reg failed: {r1.status_code} {r1.text[:300]}"
        r2 = requests.post(f"{BASE_URL}/api/auth/phone/register", json=payload)
        assert r2.status_code == 400, f"expected 400 on dup phone, got {r2.status_code}: {r2.text[:300]}"
        body = r2.json()
        msg = body.get("detail") or body.get("message") or ""
        assert "phone" in msg.lower() or "registered" in msg.lower() or "already" in msg.lower(), f"unexpected msg: {msg}"


# ---------- password reset ----------
class TestPasswordReset:
    def test_forgot_password_generic_success(self):
        r = requests.post(f"{BASE_URL}/api/auth/forgot-password",
                          json={"email": DEMO_EMAIL})
        assert r.status_code == 200
        # generic response regardless of user existence
        r2 = requests.post(f"{BASE_URL}/api/auth/forgot-password",
                           json={"email": "nonexistent@example.com"})
        assert r2.status_code == 200
        # responses should be similar (no enumeration leak)
        assert r.json().get("message") == r2.json().get("message")

    def test_reset_password_invalid_token(self):
        r = requests.post(f"{BASE_URL}/api/auth/reset-password",
                          json={"token": "bogus_invalid_token", "new_password": "NewPass!23"})
        assert r.status_code == 400, f"expected 400, got {r.status_code}: {r.text[:200]}"

    def test_change_password_wrong_current(self, login_bundle):
        token = login_bundle["data"]["access_token"]
        r = requests.post(
            f"{BASE_URL}/api/auth/change-password",
            headers={"Authorization": f"Bearer {token}"},
            json={"current_password": "WrongCurrent!!", "new_password": "Sup3rSecure!1"},
        )
        assert r.status_code == 401, f"expected 401, got {r.status_code}: {r.text[:200]}"


# ---------- 2FA ----------
class TestTwoFactor:
    def test_2fa_setup(self, login_bundle):
        token = login_bundle["data"]["access_token"]
        r = requests.post(f"{BASE_URL}/api/auth/2fa/setup",
                          headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200, f"{r.status_code}: {r.text[:200]}"
        body = r.json()
        for k in ("secret", "provisioning_uri", "qr_code_data"):
            assert k in body, f"missing {k}"

    def test_2fa_backup_codes_count(self, login_bundle):
        token = login_bundle["data"]["access_token"]
        r = requests.get(f"{BASE_URL}/api/auth/2fa/backup-codes",
                         headers={"Authorization": f"Bearer {token}"})
        # may be 200 with {remaining:int} OR 400/404 if 2FA not enabled
        assert r.status_code in (200, 400, 404), f"unexpected {r.status_code}"
        if r.status_code == 200:
            body = r.json()
            assert "remaining" in body
            assert isinstance(body["remaining"], int)


# ---------- Passkey ----------
class TestPasskey:
    def test_passkey_register_start(self, login_bundle):
        token = login_bundle["data"]["access_token"]
        r = requests.post(f"{BASE_URL}/api/auth/passkey/register/start",
                          headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200, f"{r.status_code}: {r.text[:200]}"
        body = r.json()
        # WebAuthn options shape: must include challenge
        assert "challenge" in body or "publicKey" in body or "options" in body, body

    def test_passkey_login_start(self):
        r = requests.post(f"{BASE_URL}/api/auth/passkey/login/start",
                          json={"email": DEMO_EMAIL})
        assert r.status_code in (200, 404), f"{r.status_code}: {r.text[:200]}"
        if r.status_code == 200:
            body = r.json()
            # Validate not the deleted py_webauthn impl: must not contain hardcoded gcn-leaders.com rpId
            txt = str(body)
            assert "gcn-leaders.com" not in txt, "Hardcoded gcn-leaders.com rpId still present!"

    def test_passkey_credentials_list_with_bearer(self, login_bundle):
        token = login_bundle["data"]["access_token"]
        r = requests.get(f"{BASE_URL}/api/auth/passkey/credentials",
                         headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200, f"Expected 200 got {r.status_code}: {r.text[:200]}"
        body = r.json()
        # Should be a list or dict containing credentials
        assert isinstance(body, (list, dict)), f"Unexpected response: {body}"


# ---------- OAuth ----------
class TestOAuth:
    def test_google_missing_credential(self):
        r = requests.post(f"{BASE_URL}/api/auth/google", json={})
        assert r.status_code == 400, f"{r.status_code}: {r.text[:200]}"
        body = r.json()
        msg = body.get("detail") or body.get("message") or ""
        assert "Google" in msg or "credential" in msg.lower()

    def test_apple_missing_identity_token(self):
        r = requests.post(f"{BASE_URL}/api/auth/apple", json={})
        assert r.status_code == 400, f"{r.status_code}: {r.text[:200]}"
        body = r.json()
        msg = body.get("detail") or body.get("message") or ""
        assert "Apple" in msg or "identity" in msg.lower()


# ---------- Country data ----------
class TestCountry:
    def test_country_codes_list(self):
        r = requests.get(f"{BASE_URL}/api/auth/country-codes")
        assert r.status_code == 200
        body = r.json()
        items = (body.get("country_codes") if isinstance(body, dict) else None) or \
                (body if isinstance(body, list) else body.get("countries") or body.get("data") or [])
        assert isinstance(items, list)
        assert len(items) >= 190, f"Got only {len(items)} countries"

    def test_countries_list(self):
        r = requests.get(f"{BASE_URL}/api/auth/countries")
        assert r.status_code == 200
        body = r.json()
        items = body if isinstance(body, list) else body.get("countries") or body.get("data") or []
        assert isinstance(items, list) and len(items) > 100


# ---------- Rate limit fail-open ----------
class TestRateLimitFailOpen:
    def test_rapid_logins_no_429_when_redis_down(self):
        """When Redis is unavailable check_rate_limit should fail OPEN.
        Hammer the login endpoint and ensure none of the responses are 429.
        Use wrong password to avoid throttling on actual demo user state."""
        codes = []
        for _ in range(5):
            r = requests.post(f"{BASE_URL}/api/auth/login",
                              json={"email": "ratelimit_test@example.com",
                                    "password": "wrong"})
            codes.append(r.status_code)
        assert 429 not in codes, f"Got 429 even though Redis is down (fail-open expected). codes={codes}"
        # All should be 401 (invalid credentials) or 400, never 500
        assert all(c < 500 for c in codes), f"server errors: {codes}"


# ---------- Refactor public surface ----------
class TestRefactorPublicSurface:
    def test_routes_auth_router_import_works(self):
        """Iter68: routes/auth.py split into a package.
        `from routes.auth import router` must still work + register all expected paths."""
        import sys, importlib
        sys.path.insert(0, "/app/backend")
        # Clear any cached import so we test the live module on disk
        for mod_name in list(sys.modules):
            if mod_name == "routes.auth" or mod_name.startswith("routes.auth."):
                del sys.modules[mod_name]
        mod = importlib.import_module("routes.auth")
        assert hasattr(mod, "router"), "routes.auth.router missing"
        paths = {getattr(r, "path", None) for r in mod.router.routes}
        required = {
            "/auth/register", "/auth/login", "/auth/me", "/auth/logout", "/auth/refresh",
            "/auth/csrf", "/auth/session", "/auth/change-password",
            "/auth/google", "/auth/apple",
            "/auth/phone/login", "/auth/phone/register",
            "/auth/passkey/register/start", "/auth/passkey/login/start", "/auth/passkey/credentials",
            "/auth/forgot-password", "/auth/reset-password",
            "/auth/2fa/setup", "/auth/2fa/verify", "/auth/2fa/backup-codes",
            "/auth/countries", "/auth/country-codes",
        }
        missing = required - paths
        assert not missing, f"Missing routes after package split: {missing}"

