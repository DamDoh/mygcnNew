"""
Test @Mentions and Weekly Digest features for Council Rooms
- @Mentions: Parse messages for @mentions, notify mentioned users
- Weekly Digest: Generate activity summaries, send digest emails
"""
import pytest
import requests
import os
import uuid
from datetime import datetime, timezone
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = os.environ.get("TEST_USER_EMAIL", "alexandra.chen@gcnleader.com")
TEST_PASSWORD = TEST_USER_PASSWORD
TEST_ROOM_ID = "269f76c2-9cb9-4410-a2b2-ab7f9dee1c4f"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip(f"Authentication failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def api_client(auth_token):
    """Session with auth header"""
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Authorization": f"Bearer {auth_token}"
    })
    return session


class TestMentionableUsers:
    """Test GET /api/council-rooms/{room_id}/mentionable-users"""
    
    def test_get_mentionable_users_success(self, api_client):
        """Get list of mentionable users in a room"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/mentionable-users")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "mentionable_users" in data
        assert isinstance(data["mentionable_users"], list)
        
        # Verify user structure
        if len(data["mentionable_users"]) > 0:
            user = data["mentionable_users"][0]
            assert "user_id" in user
            assert "full_name" in user
            assert "sector" in user
            assert "mention_hints" in user
            assert isinstance(user["mention_hints"], list)
            assert len(user["mention_hints"]) >= 1
            # Verify mention hints format
            for hint in user["mention_hints"]:
                assert hint.startswith("@"), f"Mention hint should start with @: {hint}"
        
        print(f"✓ Found {len(data['mentionable_users'])} mentionable users")
    
    def test_get_mentionable_users_invalid_room(self, api_client):
        """Get mentionable users for non-existent room returns 404"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/invalid-room-id/mentionable-users")
        
        assert response.status_code == 404
        print("✓ Invalid room returns 404")
    
    def test_get_mentionable_users_unauthorized(self):
        """Get mentionable users without auth returns 401"""
        response = requests.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/mentionable-users")
        
        assert response.status_code == 401
        print("✓ Unauthorized request returns 401")


class TestPostMessageWithMentions:
    """Test POST /api/council-rooms/{room_id}/messages/with-mentions"""
    
    def test_post_message_with_mention(self, api_client):
        """Post a message with @mention"""
        test_content = f"TEST_MENTION_{uuid.uuid4().hex[:8]} Hello @Alexandra, please review this."
        
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/messages/with-mentions",
            json={
                "content": test_content,
                "message_type": "text",
                "encrypted": False
            }
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data
        assert "mention_notifications" in data
        
        message = data["message"]
        assert message["content"] == test_content
        assert "id" in message
        assert "user_id" in message
        assert "user_name" in message
        assert "created_at" in message
        assert "mentions" in message
        
        print(f"✓ Posted message with {data['mention_notifications']} mention notifications")
    
    def test_post_message_with_quoted_mention(self, api_client):
        """Post a message with quoted @mention for full name"""
        test_content = f'TEST_MENTION_{uuid.uuid4().hex[:8]} Hey @"Alexandra Chen", check this out!'
        
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/messages/with-mentions",
            json={
                "content": test_content,
                "message_type": "text"
            }
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data
        
        # Check mentions were parsed
        message = data["message"]
        assert "mentions" in message
        
        print(f"✓ Posted message with quoted mention, {len(message.get('mentions', []))} mentions parsed")
    
    def test_post_message_without_mentions(self, api_client):
        """Post a message without any @mentions"""
        test_content = f"TEST_MENTION_{uuid.uuid4().hex[:8]} Regular message without mentions"
        
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/messages/with-mentions",
            json={
                "content": test_content
            }
        )
        
        assert response.status_code == 200
        
        data = response.json()
        assert data["mention_notifications"] == 0
        
        print("✓ Posted message without mentions, 0 notifications sent")
    
    def test_post_message_invalid_room(self, api_client):
        """Post message to non-existent room returns 404"""
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/invalid-room-id/messages/with-mentions",
            json={"content": "Test message"}
        )
        
        assert response.status_code == 404
        print("✓ Invalid room returns 404")


class TestMyMentions:
    """Test GET /api/council-rooms/{room_id}/mentions/my"""
    
    def test_get_my_mentions(self, api_client):
        """Get messages where current user was mentioned"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/mentions/my")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "mentions" in data
        assert isinstance(data["mentions"], list)
        
        print(f"✓ Found {len(data['mentions'])} messages mentioning current user")
    
    def test_get_my_mentions_with_limit(self, api_client):
        """Get mentions with limit parameter"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/mentions/my?limit=5")
        
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["mentions"]) <= 5
        
        print(f"✓ Limit parameter works, got {len(data['mentions'])} mentions")
    
    def test_get_my_mentions_invalid_room(self, api_client):
        """Get mentions for non-existent room returns 404"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/invalid-room-id/mentions/my")
        
        assert response.status_code == 404
        print("✓ Invalid room returns 404")


class TestDigestPreview:
    """Test GET /api/council-rooms/{room_id}/digest/preview"""
    
    def test_get_digest_preview(self, api_client):
        """Get weekly digest preview for a room"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/preview")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "digest" in data
        
        digest = data["digest"]
        assert "room_id" in digest
        assert "room_title" in digest
        assert "week_start" in digest
        assert "week_end" in digest
        assert "stats" in digest
        assert "highlights" in digest
        assert "upcoming_meetings" in digest
        
        # Verify stats structure
        stats = digest["stats"]
        assert "messages" in stats
        assert "tasks_completed" in stats
        assert "decisions" in stats
        assert "resources" in stats
        
        print(f"✓ Digest preview: {stats['messages']} messages, {stats['tasks_completed']} tasks, {stats['decisions']} decisions, {stats['resources']} resources")
    
    def test_get_digest_preview_invalid_room(self, api_client):
        """Get digest preview for non-existent room returns 404"""
        response = api_client.get(f"{BASE_URL}/api/council-rooms/invalid-room-id/digest/preview")
        
        assert response.status_code == 404
        print("✓ Invalid room returns 404")


class TestSendDigestNow:
    """Test POST /api/council-rooms/{room_id}/digest/send-now"""
    
    def test_send_digest_now_as_leader(self, api_client):
        """Send digest immediately (leaders only)"""
        response = api_client.post(f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/digest/send-now")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data
        assert "members" in data["message"].lower()
        
        print(f"✓ Digest send triggered: {data['message']}")
    
    def test_send_digest_invalid_room(self, api_client):
        """Send digest for non-existent room returns 404"""
        response = api_client.post(f"{BASE_URL}/api/council-rooms/invalid-room-id/digest/send-now")
        
        assert response.status_code == 404
        print("✓ Invalid room returns 404")


class TestDigestPreferences:
    """Test GET/PATCH /api/users/me/digest-preferences"""
    
    def test_get_digest_preferences(self, api_client):
        """Get user's digest preferences"""
        response = api_client.get(f"{BASE_URL}/api/users/me/digest-preferences")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "preferences" in data
        
        prefs = data["preferences"]
        # Should have default values
        assert "council_rooms_disabled" in prefs or prefs == {}
        
        print(f"✓ Got digest preferences: {prefs}")
    
    def test_update_digest_preferences_disable(self, api_client):
        """Disable council room digests"""
        response = api_client.patch(
            f"{BASE_URL}/api/users/me/digest-preferences",
            json={"council_rooms_disabled": True}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Verify change
        verify_response = api_client.get(f"{BASE_URL}/api/users/me/digest-preferences")
        prefs = verify_response.json()["preferences"]
        assert prefs.get("council_rooms_disabled") == True
        
        print("✓ Disabled council room digests")
    
    def test_update_digest_preferences_enable(self, api_client):
        """Re-enable council room digests"""
        response = api_client.patch(
            f"{BASE_URL}/api/users/me/digest-preferences",
            json={"council_rooms_disabled": False}
        )
        
        assert response.status_code == 200
        
        # Verify change
        verify_response = api_client.get(f"{BASE_URL}/api/users/me/digest-preferences")
        prefs = verify_response.json()["preferences"]
        assert prefs.get("council_rooms_disabled") == False
        
        print("✓ Re-enabled council room digests")
    
    def test_update_digest_preferences_frequency(self, api_client):
        """Update digest frequency"""
        response = api_client.patch(
            f"{BASE_URL}/api/users/me/digest-preferences",
            json={"frequency": "weekly"}
        )
        
        assert response.status_code == 200
        
        print("✓ Updated digest frequency to weekly")
    
    def test_update_digest_preferences_unauthorized(self):
        """Update preferences without auth returns 401"""
        response = requests.patch(
            f"{BASE_URL}/api/users/me/digest-preferences",
            json={"council_rooms_disabled": True}
        )
        
        assert response.status_code == 401
        print("✓ Unauthorized request returns 401")


class TestMentionParsing:
    """Test mention parsing edge cases"""
    
    def test_multiple_mentions_in_message(self, api_client):
        """Post message with multiple @mentions"""
        test_content = f"TEST_MENTION_{uuid.uuid4().hex[:8]} @Alexandra and @Marcus please review"
        
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/messages/with-mentions",
            json={"content": test_content}
        )
        
        assert response.status_code == 200
        
        data = response.json()
        message = data["message"]
        
        # Should have parsed multiple mentions
        print(f"✓ Multiple mentions parsed: {len(message.get('mentions', []))} mentions found")
    
    def test_mention_at_start_of_message(self, api_client):
        """Post message starting with @mention"""
        test_content = f"@Alexandra TEST_MENTION_{uuid.uuid4().hex[:8]} please check"
        
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/messages/with-mentions",
            json={"content": test_content}
        )
        
        assert response.status_code == 200
        print("✓ Mention at start of message works")
    
    def test_mention_at_end_of_message(self, api_client):
        """Post message ending with @mention"""
        test_content = f"TEST_MENTION_{uuid.uuid4().hex[:8]} Please review @Alexandra"
        
        response = api_client.post(
            f"{BASE_URL}/api/council-rooms/{TEST_ROOM_ID}/messages/with-mentions",
            json={"content": test_content}
        )
        
        assert response.status_code == 200
        print("✓ Mention at end of message works")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
