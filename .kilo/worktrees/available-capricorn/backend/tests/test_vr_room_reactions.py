"""
VR Room Emoji Reactions API Tests
Tests for adding/removing emoji reactions to chat messages in VR rooms
"""
import pytest
import requests
import os
import time
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = os.environ.get("TEST_USER_EMAIL", "alexandra.chen@gcnleader.com")
TEST_PASSWORD = TEST_USER_PASSWORD

# Allowed reactions
ALLOWED_REACTIONS = ["👍", "❤️", "😂", "🎉", "🤔", "👏", "🔥", "💡"]


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token"""
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.json()["token"]


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Get auth headers"""
    return {
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    }


@pytest.fixture(scope="module")
def user_id(auth_token):
    """Get current user ID"""
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
    )
    return response.json()["user"]["id"]


@pytest.fixture
def test_room(auth_headers):
    """Create a test VR room and clean up after test"""
    # Create room
    response = requests.post(
        f"{BASE_URL}/api/vr-rooms",
        headers=auth_headers,
        json={"chamber_type": "council", "title": "TEST_Reaction_Room"}
    )
    assert response.status_code == 200, f"Failed to create room: {response.text}"
    room = response.json()["room"]
    
    yield room
    
    # Cleanup - leave and close room
    try:
        requests.post(f"{BASE_URL}/api/vr-rooms/{room['id']}/leave", headers=auth_headers)
    except:
        pass


@pytest.fixture
def test_message(auth_headers, test_room):
    """Create a test message in the room"""
    response = requests.post(
        f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages",
        headers=auth_headers,
        json={"content": "TEST_Message for reactions"}
    )
    assert response.status_code == 200, f"Failed to create message: {response.text}"
    return response.json()["chat_message"]


class TestAllowedReactionsEndpoint:
    """Tests for GET /api/vr-rooms/reactions/allowed"""
    
    def test_get_allowed_reactions_returns_8_emojis(self):
        """GET /api/vr-rooms/reactions/allowed returns 8 allowed emojis"""
        response = requests.get(f"{BASE_URL}/api/vr-rooms/reactions/allowed")
        
        assert response.status_code == 200
        data = response.json()
        assert "reactions" in data
        assert len(data["reactions"]) == 8
        assert data["reactions"] == ALLOWED_REACTIONS
    
    def test_allowed_reactions_contains_expected_emojis(self):
        """Verify all expected emojis are in allowed list"""
        response = requests.get(f"{BASE_URL}/api/vr-rooms/reactions/allowed")
        
        data = response.json()
        for emoji in ["👍", "❤️", "😂", "🎉", "🤔", "👏", "🔥", "💡"]:
            assert emoji in data["reactions"], f"Missing emoji: {emoji}"


class TestAddReaction:
    """Tests for POST /api/vr-rooms/{room_id}/messages/{msg_id}/reactions"""
    
    def test_add_reaction_success(self, auth_headers, test_room, test_message, user_id):
        """POST adds reaction successfully"""
        response = requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions",
            headers=auth_headers,
            json={"emoji": "👍"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Reaction added"
        assert data["emoji"] == "👍"
        assert "reactions" in data
        assert "👍" in data["reactions"]
        assert user_id in data["reactions"]["👍"]
    
    def test_add_multiple_different_reactions(self, auth_headers, test_room, test_message, user_id):
        """User can add multiple different emoji reactions to same message"""
        # Add first reaction
        response1 = requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions",
            headers=auth_headers,
            json={"emoji": "❤️"}
        )
        assert response1.status_code == 200
        
        # Add second different reaction
        response2 = requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions",
            headers=auth_headers,
            json={"emoji": "🔥"}
        )
        assert response2.status_code == 200
        
        data = response2.json()
        assert "❤️" in data["reactions"]
        assert "🔥" in data["reactions"]
    
    def test_cannot_add_same_reaction_twice(self, auth_headers, test_room, test_message):
        """Cannot add same reaction twice - returns 400"""
        # Add reaction first time
        requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions",
            headers=auth_headers,
            json={"emoji": "🎉"}
        )
        
        # Try to add same reaction again
        response = requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions",
            headers=auth_headers,
            json={"emoji": "🎉"}
        )
        
        assert response.status_code == 400
        assert "already reacted" in response.json()["detail"].lower()
    
    def test_invalid_emoji_returns_400(self, auth_headers, test_room, test_message):
        """Invalid emoji returns 400 error"""
        response = requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions",
            headers=auth_headers,
            json={"emoji": "🚀"}  # Not in allowed list
        )
        
        assert response.status_code == 400
        assert "Invalid emoji" in response.json()["detail"]
    
    def test_empty_emoji_returns_400(self, auth_headers, test_room, test_message):
        """Empty emoji returns 400 error"""
        response = requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions",
            headers=auth_headers,
            json={"emoji": ""}
        )
        
        assert response.status_code == 400
    
    def test_reaction_on_nonexistent_room_returns_404(self, auth_headers, test_message):
        """Reaction on non-existent room returns 404"""
        response = requests.post(
            f"{BASE_URL}/api/vr-rooms/nonexistent-room-id/messages/{test_message['id']}/reactions",
            headers=auth_headers,
            json={"emoji": "👍"}
        )
        
        assert response.status_code == 404
    
    def test_reaction_on_nonexistent_message_returns_404(self, auth_headers, test_room):
        """Reaction on non-existent message returns 404"""
        response = requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/nonexistent-msg-id/reactions",
            headers=auth_headers,
            json={"emoji": "👍"}
        )
        
        assert response.status_code == 404
    
    def test_reaction_requires_authentication(self, test_room, test_message):
        """Reaction requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions",
            json={"emoji": "👍"}
        )
        
        assert response.status_code == 401


class TestRemoveReaction:
    """Tests for DELETE /api/vr-rooms/{room_id}/messages/{msg_id}/reactions/{emoji}"""
    
    def test_remove_reaction_success(self, auth_headers, test_room, test_message):
        """DELETE removes reaction successfully"""
        # First add a reaction
        requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions",
            headers=auth_headers,
            json={"emoji": "👏"}
        )
        
        # Now remove it
        import urllib.parse
        emoji_encoded = urllib.parse.quote("👏")
        response = requests.delete(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions/{emoji_encoded}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Reaction removed"
        # Emoji should be removed from reactions
        assert "👏" not in data.get("reactions", {})
    
    def test_remove_nonexistent_reaction_returns_400(self, auth_headers, test_room, test_message):
        """Removing reaction user hasn't added returns 400"""
        import urllib.parse
        emoji_encoded = urllib.parse.quote("💡")
        response = requests.delete(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions/{emoji_encoded}",
            headers=auth_headers
        )
        
        assert response.status_code == 400
        assert "haven't reacted" in response.json()["detail"].lower()
    
    def test_remove_invalid_emoji_returns_400(self, auth_headers, test_room, test_message):
        """Removing invalid emoji returns 400"""
        import urllib.parse
        emoji_encoded = urllib.parse.quote("🚀")
        response = requests.delete(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions/{emoji_encoded}",
            headers=auth_headers
        )
        
        assert response.status_code == 400


class TestReactionPersistence:
    """Tests for reaction persistence in message document"""
    
    def test_reactions_persist_in_message(self, auth_headers, test_room, test_message, user_id):
        """Reactions persist in message document and can be retrieved"""
        # Add a reaction
        requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{test_message['id']}/reactions",
            headers=auth_headers,
            json={"emoji": "🤔"}
        )
        
        # Fetch messages and verify reaction is there
        response = requests.get(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        messages = response.json()["messages"]
        
        # Find our test message
        test_msg = next((m for m in messages if m["id"] == test_message["id"]), None)
        assert test_msg is not None, "Test message not found"
        
        # Verify reaction is persisted
        assert "reactions" in test_msg
        assert "🤔" in test_msg["reactions"]
        assert user_id in test_msg["reactions"]["🤔"]
    
    def test_multiple_reactions_persist(self, auth_headers, test_room, user_id):
        """Multiple reactions from same user persist correctly"""
        # Create a new message
        msg_response = requests.post(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages",
            headers=auth_headers,
            json={"content": "TEST_Multi_reaction_message"}
        )
        message = msg_response.json()["chat_message"]
        
        # Add multiple reactions
        for emoji in ["👍", "❤️", "🔥"]:
            requests.post(
                f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages/{message['id']}/reactions",
                headers=auth_headers,
                json={"emoji": emoji}
            )
        
        # Fetch and verify
        response = requests.get(
            f"{BASE_URL}/api/vr-rooms/{test_room['id']}/messages",
            headers=auth_headers
        )
        
        messages = response.json()["messages"]
        test_msg = next((m for m in messages if m["id"] == message["id"]), None)
        
        assert "reactions" in test_msg
        for emoji in ["👍", "❤️", "🔥"]:
            assert emoji in test_msg["reactions"]
            assert user_id in test_msg["reactions"][emoji]


class TestReactionIntegration:
    """Integration tests for full reaction workflow"""
    
    def test_full_reaction_workflow(self, auth_headers, user_id):
        """Full workflow: create room -> send message -> add reaction -> verify -> remove -> verify"""
        # 1. Create room
        room_response = requests.post(
            f"{BASE_URL}/api/vr-rooms",
            headers=auth_headers,
            json={"chamber_type": "innovation", "title": "TEST_Integration_Reactions"}
        )
        assert room_response.status_code == 200
        room = room_response.json()["room"]
        
        try:
            # 2. Send message
            msg_response = requests.post(
                f"{BASE_URL}/api/vr-rooms/{room['id']}/messages",
                headers=auth_headers,
                json={"content": "TEST_Integration message for reactions"}
            )
            assert msg_response.status_code == 200
            message = msg_response.json()["chat_message"]
            
            # 3. Add reaction
            add_response = requests.post(
                f"{BASE_URL}/api/vr-rooms/{room['id']}/messages/{message['id']}/reactions",
                headers=auth_headers,
                json={"emoji": "🎉"}
            )
            assert add_response.status_code == 200
            assert "🎉" in add_response.json()["reactions"]
            
            # 4. Verify reaction persisted
            get_response = requests.get(
                f"{BASE_URL}/api/vr-rooms/{room['id']}/messages",
                headers=auth_headers
            )
            messages = get_response.json()["messages"]
            test_msg = next((m for m in messages if m["id"] == message["id"]), None)
            assert "🎉" in test_msg["reactions"]
            
            # 5. Remove reaction
            import urllib.parse
            emoji_encoded = urllib.parse.quote("🎉")
            remove_response = requests.delete(
                f"{BASE_URL}/api/vr-rooms/{room['id']}/messages/{message['id']}/reactions/{emoji_encoded}",
                headers=auth_headers
            )
            assert remove_response.status_code == 200
            
            # 6. Verify reaction removed
            get_response2 = requests.get(
                f"{BASE_URL}/api/vr-rooms/{room['id']}/messages",
                headers=auth_headers
            )
            messages2 = get_response2.json()["messages"]
            test_msg2 = next((m for m in messages2 if m["id"] == message["id"]), None)
            assert "🎉" not in test_msg2.get("reactions", {})
            
        finally:
            # Cleanup
            requests.post(f"{BASE_URL}/api/vr-rooms/{room['id']}/leave", headers=auth_headers)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
