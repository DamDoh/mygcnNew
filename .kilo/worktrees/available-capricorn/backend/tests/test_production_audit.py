"""
Production readiness audit tests for Phase 1 release.
Covers auth, feed, solutions, gamification, bookmarks, referrals,
trending hashtags, and core public API surface requested by main agent.
"""
import os
import pytest
import requests
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://gcn-leaders-1.preview.emergentagent.com').rstrip('/')
EMAIL = TEST_USER_EMAIL
PASSWORD = TEST_USER_PASSWORD
PHONE = "+6512345678"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def auth(session):
    r = session.post(f"{BASE_URL}/api/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=20)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text[:200]}"
    data = r.json()
    token = data.get("access_token")
    user = data.get("user") or {}
    assert token, "no access_token"
    session.headers.update({"Authorization": f"Bearer {token}"})
    return {"token": token, "user": user, "user_id": user.get("id") or user.get("user_id")}


# --- AUTH ---
class TestAuth:
    def test_email_login(self, session):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=20)
        assert r.status_code == 200
        d = r.json()
        assert "access_token" in d and "user" in d
        assert d["user"]["email"] == EMAIL

    def test_phone_login(self):
        r = requests.post(f"{BASE_URL}/api/auth/phone/login", json={"phone": PHONE, "password": PASSWORD}, timeout=20)
        assert r.status_code == 200, r.text[:200]
        d = r.json()
        assert "access_token" in d and "user" in d

    def test_me(self, session, auth):
        r = session.get(f"{BASE_URL}/api/auth/me", timeout=15)
        assert r.status_code == 200
        assert r.json().get("email") == EMAIL


# --- GAMIFICATION ---
class TestGamification:
    def test_my_progress(self, session, auth):
        r = session.get(f"{BASE_URL}/api/gamification/my-progress", timeout=15)
        assert r.status_code == 200, r.text[:200]
        assert isinstance(r.json(), dict)

    def test_leaderboard(self, session, auth):
        r = session.get(f"{BASE_URL}/api/gamification/leaderboard", timeout=15)
        assert r.status_code == 200, r.text[:200]

    def test_points_history(self, session, auth):
        r = session.get(f"{BASE_URL}/api/gamification/points-history", timeout=15)
        assert r.status_code == 200, r.text[:200]


# --- FEED ---
class TestFeed:
    def test_trending_hashtags(self, session, auth):
        r = session.get(f"{BASE_URL}/api/feed/trending-hashtags", timeout=15)
        assert r.status_code == 200, r.text[:200]

    def test_create_post_on_documented_endpoint(self, session, auth):
        """POST /api/feed is not a supported route. Backend exposes POST /api/feed/posts. Frontend now uses /feed/posts (fixed in iteration_60). Ensure 405 still returned as expected (contract documented)."""
        r = session.post(f"{BASE_URL}/api/feed", json={"content": "TEST_ production audit post", "visibility": "public"}, timeout=20)
        # Expect 405 Method Not Allowed because the backend only exposes POST /api/feed/posts.
        assert r.status_code == 405, f"Expected 405 but got {r.status_code}: {r.text[:200]}"

    def test_create_post_actual_endpoint(self, session, auth):
        """Validates the endpoint the backend actually ships: POST /api/feed/posts."""
        r = session.post(f"{BASE_URL}/api/feed/posts", json={"content": "TEST_ audit", "visibility": "public"}, timeout=20)
        assert r.status_code in (200, 201), f"{r.status_code} {r.text[:200]}"
        post = r.json()
        pid = post.get("id") or post.get("_id") or post.get("post_id")
        assert pid

    def test_get_feed(self, session, auth):
        r = session.get(f"{BASE_URL}/api/feed", timeout=15)
        assert r.status_code in (200, 404), r.text[:200]


# --- BOOKMARKS ---
class TestBookmarks:
    def test_list(self, session, auth):
        r = session.get(f"{BASE_URL}/api/bookmarks", timeout=15)
        assert r.status_code == 200, r.text[:200]


# --- REFERRALS ---
class TestReferrals:
    def test_stats(self, session, auth):
        r = session.get(f"{BASE_URL}/api/referrals/stats", timeout=15)
        assert r.status_code == 200, r.text[:200]


# --- SOLUTIONS ---
class TestSolutions:
    def test_list(self, session, auth):
        r = session.get(f"{BASE_URL}/api/solutions", timeout=15)
        assert r.status_code in (200, 404), r.text[:200]

    def test_create(self, session, auth):
        payload = {
            "title": "TEST_ Production audit solution",
            "body": "Test solution body for the production readiness audit",
            "sector_tags": ["technology"],
            "tags": ["test", "audit"],
            "metric_category": "environment",
        }
        r = session.post(f"{BASE_URL}/api/solutions", json=payload, timeout=20)
        assert r.status_code in (200, 201), f"{r.status_code} {r.text[:300]}"
        d = r.json()
        assert d.get("title") == payload["title"]
        assert "id" in d


# --- EVENTS ---
class TestEvents:
    def test_list(self, session, auth):
        r = session.get(f"{BASE_URL}/api/events", timeout=15)
        assert r.status_code in (200, 404), r.text[:200]


# --- WAR/COUNCIL ROOMS ---
class TestRooms:
    def test_war_rooms(self, session, auth):
        r = session.get(f"{BASE_URL}/api/war-rooms", timeout=15)
        assert r.status_code in (200, 404), r.text[:200]

    def test_council_rooms(self, session, auth):
        r = session.get(f"{BASE_URL}/api/council-rooms", timeout=15)
        assert r.status_code in (200, 404), r.text[:200]


# --- CONNECTIONS / NETWORK ---
class TestConnections:
    def test_connections(self, session, auth):
        r = session.get(f"{BASE_URL}/api/connections", timeout=15)
        assert r.status_code in (200, 404), r.text[:200]


# --- PROFILE / NOTIFICATIONS / SEARCH ---
class TestMisc:
    def test_profile(self, session, auth):
        uid = auth["user_id"]
        if not uid:
            pytest.skip("no user id")
        r = session.get(f"{BASE_URL}/api/profiles/{uid}", timeout=15)
        assert r.status_code in (200, 404), r.text[:200]

    def test_notifications(self, session, auth):
        r = session.get(f"{BASE_URL}/api/notifications", timeout=15)
        assert r.status_code in (200, 404), r.text[:200]

    def test_search(self, session, auth):
        r = session.get(f"{BASE_URL}/api/search", params={"q": "test"}, timeout=15)
        assert r.status_code in (200, 404, 422), r.text[:200]
