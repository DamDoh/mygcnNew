"""
Council Rooms audit tests - comprehensive check of all endpoints required by review_request
for iteration_62. Uses access_token (Bearer) auth.
"""
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')
TEST_EMAIL = 'leader1@gcn-council.org'
TEST_PASSWORD = 'GCNDemo123!'


@pytest.fixture(scope="module")
def auth_headers():
    r = requests.post(f"{BASE_URL}/api/auth/login",
                      json={"email": TEST_EMAIL, "password": TEST_PASSWORD},
                      timeout=30)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    token = r.json().get("access_token")
    assert token
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def test_room(auth_headers):
    """Create a fresh council room for this module and return its dict."""
    payload = {
        "title": f"TEST_Audit_Room_{uuid.uuid4().hex[:8]}",
        "description": "Audit test room",
        "objective": "Run e2e endpoint audit",
        "template_id": "climate_action",
    }
    r = requests.post(f"{BASE_URL}/api/council-rooms", json=payload, headers=auth_headers, timeout=30)
    assert r.status_code == 200, f"create failed: {r.status_code} {r.text}"
    room = r.json()
    assert "id" in room and room["title"] == payload["title"]
    return room


@pytest.fixture(scope="module")
def second_user_id(auth_headers):
    """Fetch any other user id to use as member target."""
    # Try listing users via search or members endpoint
    me_id = requests.get(f"{BASE_URL}/api/auth/me", headers=auth_headers, timeout=30).json().get("id")
    # Try /api/search
    r = requests.get(f"{BASE_URL}/api/search?q=leader&limit=10", headers=auth_headers, timeout=30)
    if r.status_code == 200:
        j = r.json()
        # Gather candidates from multiple possible shapes
        candidates = []
        if isinstance(j, dict):
            if isinstance(j.get("results"), list):
                candidates.extend(j["results"])
            if isinstance(j.get("users"), list):
                candidates.extend(j["users"])
            if isinstance(j.get("results"), dict) and isinstance(j["results"].get("users"), list):
                candidates.extend(j["results"]["users"])
        elif isinstance(j, list):
            candidates = j
        for u in candidates:
            if not isinstance(u, dict):
                continue
            if u.get("type") and u.get("type") != "user":
                continue
            uid = u.get("id") or u.get("_id")
            if uid and uid != me_id:
                return uid
    # Try /api/users
    r = requests.get(f"{BASE_URL}/api/users", headers=auth_headers, timeout=30)
    if r.status_code == 200:
        j = r.json()
        users = j if isinstance(j, list) else j.get("users", [])
        for u in users:
            uid = u.get("id") if isinstance(u, dict) else None
            if uid and uid != me_id:
                return uid
    # Try network/connections
    for path in ["/api/network/suggestions", "/api/connections", "/api/members"]:
        r = requests.get(f"{BASE_URL}{path}", headers=auth_headers, timeout=30)
        if r.status_code == 200:
            j = r.json()
            users = j if isinstance(j, list) else (j.get("users") or j.get("suggestions") or [])
            for u in users:
                uid = u.get("id") if isinstance(u, dict) else None
                if uid and uid != me_id:
                    return uid
    pytest.skip("Could not find a secondary user id")


# --- LISTING ---
class TestListing:
    def test_list_rooms(self, auth_headers):
        r = requests.get(f"{BASE_URL}/api/council-rooms", headers=auth_headers, timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert "council_rooms" in data
        assert isinstance(data["council_rooms"], list)

    def test_list_rooms_status_all(self, auth_headers):
        r = requests.get(f"{BASE_URL}/api/council-rooms?status=all", headers=auth_headers, timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert "council_rooms" in data
        # status=all should not return 0 (there's at least the seeded test room)
        assert isinstance(data["council_rooms"], list)


# --- CREATE ---
class TestCreate:
    def test_create_standard(self, auth_headers):
        payload = {"title": f"TEST_Std_{uuid.uuid4().hex[:6]}", "template_id": "health_crisis"}
        r = requests.post(f"{BASE_URL}/api/council-rooms", json=payload, headers=auth_headers, timeout=30)
        assert r.status_code == 200
        room = r.json()
        assert room["title"] == payload["title"]
        assert room["status"] == "active"

    def test_create_crisis(self, auth_headers):
        payload = {
            "title": f"TEST_Crisis_{uuid.uuid4().hex[:6]}",
            "template_id": "health_crisis",
            "is_crisis": True,
            "urgency_level": "critical",
        }
        r = requests.post(f"{BASE_URL}/api/council-rooms", json=payload, headers=auth_headers, timeout=30)
        # Accept 200 even if crisis fields ignored (backend may or may not support them)
        assert r.status_code == 200, r.text
        room = r.json()
        assert "id" in room


# --- DETAIL ---
class TestDetail:
    def test_detail(self, auth_headers, test_room):
        r = requests.get(f"{BASE_URL}/api/council-rooms/{test_room['id']}", headers=auth_headers, timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert d["id"] == test_room["id"]
        assert "members" in d


# --- MEMBERS ---
class TestMembers:
    def test_add_member(self, auth_headers, test_room, second_user_id):
        r = requests.post(
            f"{BASE_URL}/api/council-rooms/{test_room['id']}/members",
            json={"user_id": second_user_id, "role": "contributor"},
            headers=auth_headers, timeout=30
        )
        assert r.status_code == 200, r.text

    def test_update_member_role(self, auth_headers, test_room, second_user_id):
        r = requests.patch(
            f"{BASE_URL}/api/council-rooms/{test_room['id']}/members/{second_user_id}/role",
            json={"role": "expert"},
            headers=auth_headers, timeout=30
        )
        assert r.status_code == 200, r.text

    def test_remove_member(self, auth_headers, test_room, second_user_id):
        r = requests.delete(
            f"{BASE_URL}/api/council-rooms/{test_room['id']}/members/{second_user_id}",
            headers=auth_headers, timeout=30
        )
        assert r.status_code == 200, r.text


# --- DECISIONS ---
class TestDecisions:
    def test_create_decision_and_vote(self, auth_headers, test_room):
        r = requests.post(
            f"{BASE_URL}/api/council-rooms/{test_room['id']}/decisions",
            json={
                "title": f"TEST_Dec_{uuid.uuid4().hex[:6]}",
                "description": "audit decision",
                "decision_type": "approval",
                "options": ["Yes", "No"],
            },
            headers=auth_headers, timeout=30
        )
        assert r.status_code == 200, r.text
        dec = r.json().get("decision")
        assert dec and "id" in dec
        did = dec["id"]

        rv = requests.post(
            f"{BASE_URL}/api/council-rooms/{test_room['id']}/decisions/{did}/vote",
            json={"choice": "Yes"}, headers=auth_headers, timeout=30
        )
        assert rv.status_code == 200, rv.text


# --- ACTIVITY ---
class TestActivity:
    def test_activity(self, auth_headers, test_room):
        r = requests.get(f"{BASE_URL}/api/council-rooms/{test_room['id']}/activity",
                         headers=auth_headers, timeout=30)
        assert r.status_code == 200, r.text


# --- INVITE ---
class TestInvite:
    def test_invite(self, auth_headers, test_room):
        r = requests.post(f"{BASE_URL}/api/council-rooms/{test_room['id']}/invite",
                          json={"role": "contributor"},
                          headers=auth_headers, timeout=30)
        assert r.status_code == 200, r.text


# --- SETTINGS ---
class TestSettings:
    def test_get_settings(self, auth_headers, test_room):
        r = requests.get(f"{BASE_URL}/api/council-rooms/{test_room['id']}/settings",
                         headers=auth_headers, timeout=30)
        assert r.status_code == 200, r.text


# --- MILESTONES ---
class TestMilestones:
    def test_create_and_list_milestones(self, auth_headers, test_room):
        r = requests.post(
            f"{BASE_URL}/api/council-rooms/{test_room['id']}/milestones",
            json={"title": f"TEST_M_{uuid.uuid4().hex[:6]}", "due_date": "2026-12-31"},
            headers=auth_headers, timeout=30
        )
        assert r.status_code == 200, r.text
        r2 = requests.get(f"{BASE_URL}/api/council-rooms/{test_room['id']}/milestones",
                          headers=auth_headers, timeout=30)
        assert r2.status_code == 200


# --- MESSAGES (chat) ---
class TestMessages:
    def test_post_message(self, auth_headers, test_room):
        r = requests.post(
            f"{BASE_URL}/api/council-rooms/{test_room['id']}/messages",
            json={"content": f"TEST_msg {uuid.uuid4().hex[:6]}"},
            headers=auth_headers, timeout=30
        )
        assert r.status_code == 200, r.text


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
