"""
VR Room Chat API Tests for GCN Backend
Tests for in-session chat messaging in VR Consultation Chambers

Features tested:
- POST /api/vr-rooms/{room_id}/messages - Send chat message
- GET /api/vr-rooms/{room_id}/messages - Get chat history
- DELETE /api/vr-rooms/{room_id}/messages/{message_id} - Delete message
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


class TestVRRoomChatAPI:
    """VR Room Chat API endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login to get auth token
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.user = login_response.json().get("user")
        else:
            pytest.skip(f"Authentication failed: {login_response.status_code}")
        
        # Create a test room for chat tests
        room_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Chat Room"
        })
        
        if room_response.status_code == 200:
            self.test_room = room_response.json()["room"]
            self.room_id = self.test_room["id"]
        else:
            pytest.skip(f"Failed to create test room: {room_response.status_code}")
        
        yield
        
        # Cleanup: Close the test room
        try:
            self.session.delete(f"{BASE_URL}/api/vr-rooms/{self.room_id}")
        except Exception:
            pass
    
    # ============== POST /api/vr-rooms/{room_id}/messages ==============
    
    def test_send_chat_message_success(self):
        """Test POST /api/vr-rooms/{room_id}/messages sends a chat message"""
        response = self.session.post(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages", json={
            "content": "Hello, this is a test message!"
        })
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        assert "chat_message" in data, "Response should contain 'chat_message'"
        
        chat_message = data["chat_message"]
        assert chat_message["content"] == "Hello, this is a test message!"
        assert chat_message["user_id"] == self.user["id"]
        assert chat_message["user_name"] == self.user["full_name"]
        assert chat_message["room_id"] == self.room_id
        assert "id" in chat_message
        assert "created_at" in chat_message
        
        print("✓ POST /api/vr-rooms/{room_id}/messages sends chat message correctly")
    
    def test_send_chat_message_empty_content(self):
        """Test POST /api/vr-rooms/{room_id}/messages rejects empty content"""
        response = self.session.post(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages", json={
            "content": ""
        })
        
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        assert "required" in response.json().get("detail", "").lower()
        
        print("✓ POST /api/vr-rooms/{room_id}/messages rejects empty content")
    
    def test_send_chat_message_whitespace_only(self):
        """Test POST /api/vr-rooms/{room_id}/messages rejects whitespace-only content"""
        response = self.session.post(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages", json={
            "content": "   "
        })
        
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        
        print("✓ POST /api/vr-rooms/{room_id}/messages rejects whitespace-only content")
    
    def test_send_chat_message_too_long(self):
        """Test POST /api/vr-rooms/{room_id}/messages rejects messages over 1000 chars"""
        long_message = "x" * 1001
        response = self.session.post(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages", json={
            "content": long_message
        })
        
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        assert "too long" in response.json().get("detail", "").lower()
        
        print("✓ POST /api/vr-rooms/{room_id}/messages rejects messages over 1000 chars")
    
    def test_send_chat_message_room_not_found(self):
        """Test POST /api/vr-rooms/{room_id}/messages returns 404 for non-existent room"""
        response = self.session.post(f"{BASE_URL}/api/vr-rooms/non-existent-room-id/messages", json={
            "content": "Test message"
        })
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        
        print("✓ POST /api/vr-rooms/{room_id}/messages returns 404 for non-existent room")
    
    def test_send_chat_message_not_participant(self):
        """Test POST /api/vr-rooms/{room_id}/messages returns 403 if not a participant"""
        # Create a room and leave it
        room_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Not Participant Room"
        })
        room_id = room_response.json()["room"]["id"]
        
        # Leave the room
        self.session.post(f"{BASE_URL}/api/vr-rooms/{room_id}/leave")
        
        # Try to send a message (room is ended now, so should fail)
        response = self.session.post(f"{BASE_URL}/api/vr-rooms/{room_id}/messages", json={
            "content": "Test message"
        })
        
        # Should return 400 (room ended) or 403 (not participant)
        assert response.status_code in [400, 403], f"Expected 400 or 403, got {response.status_code}"
        
        print("✓ POST /api/vr-rooms/{room_id}/messages returns error if not participant")
    
    # ============== GET /api/vr-rooms/{room_id}/messages ==============
    
    def test_get_chat_messages_success(self):
        """Test GET /api/vr-rooms/{room_id}/messages retrieves chat history"""
        # Send some messages first
        messages_to_send = [
            "First test message",
            "Second test message",
            "Third test message"
        ]
        
        for content in messages_to_send:
            self.session.post(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages", json={
                "content": content
            })
        
        # Get messages
        response = self.session.get(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "messages" in data, "Response should contain 'messages'"
        assert "total" in data, "Response should contain 'total'"
        assert "room_id" in data, "Response should contain 'room_id'"
        
        messages = data["messages"]
        assert len(messages) >= 3, f"Expected at least 3 messages, got {len(messages)}"
        
        # Verify messages are sorted by time (oldest first)
        for i in range(len(messages) - 1):
            assert messages[i]["created_at"] <= messages[i+1]["created_at"], "Messages should be sorted by time"
        
        # Verify message structure
        for msg in messages:
            assert "id" in msg
            assert "content" in msg
            assert "user_id" in msg
            assert "user_name" in msg
            assert "created_at" in msg
        
        print("✓ GET /api/vr-rooms/{room_id}/messages retrieves chat history correctly")
    
    def test_get_chat_messages_empty(self):
        """Test GET /api/vr-rooms/{room_id}/messages returns empty list for new room"""
        # Create a new room without messages
        room_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Empty Chat Room"
        })
        new_room_id = room_response.json()["room"]["id"]
        
        # Get messages
        response = self.session.get(f"{BASE_URL}/api/vr-rooms/{new_room_id}/messages")
        
        assert response.status_code == 200
        
        data = response.json()
        assert data["messages"] == [], "Messages should be empty for new room"
        assert data["total"] == 0
        
        print("✓ GET /api/vr-rooms/{room_id}/messages returns empty list for new room")
        
        # Cleanup
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{new_room_id}")
    
    def test_get_chat_messages_pagination(self):
        """Test GET /api/vr-rooms/{room_id}/messages supports pagination"""
        # Send multiple messages
        for i in range(5):
            self.session.post(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages", json={
                "content": f"Pagination test message {i+1}"
            })
        
        # Get first 2 messages
        response = self.session.get(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages", params={
            "skip": 0,
            "limit": 2
        })
        
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["messages"]) == 2, f"Expected 2 messages, got {len(data['messages'])}"
        
        # Get next 2 messages
        response2 = self.session.get(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages", params={
            "skip": 2,
            "limit": 2
        })
        
        assert response2.status_code == 200
        
        data2 = response2.json()
        assert len(data2["messages"]) == 2
        
        # Verify different messages
        first_ids = [m["id"] for m in data["messages"]]
        second_ids = [m["id"] for m in data2["messages"]]
        assert not any(id in first_ids for id in second_ids), "Paginated results should be different"
        
        print("✓ GET /api/vr-rooms/{room_id}/messages supports pagination correctly")
    
    def test_get_chat_messages_room_not_found(self):
        """Test GET /api/vr-rooms/{room_id}/messages returns 404 for non-existent room"""
        response = self.session.get(f"{BASE_URL}/api/vr-rooms/non-existent-room-id/messages")
        
        assert response.status_code == 404
        
        print("✓ GET /api/vr-rooms/{room_id}/messages returns 404 for non-existent room")
    
    # ============== DELETE /api/vr-rooms/{room_id}/messages/{message_id} ==============
    
    def test_delete_chat_message_success(self):
        """Test DELETE /api/vr-rooms/{room_id}/messages/{message_id} deletes own message"""
        # Send a message
        send_response = self.session.post(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages", json={
            "content": "Message to delete"
        })
        message_id = send_response.json()["chat_message"]["id"]
        
        # Delete the message
        response = self.session.delete(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages/{message_id}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        assert "deleted" in response.json().get("message", "").lower()
        
        # Verify message is gone
        get_response = self.session.get(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages")
        messages = get_response.json()["messages"]
        message_ids = [m["id"] for m in messages]
        assert message_id not in message_ids, "Deleted message should not be in list"
        
        print("✓ DELETE /api/vr-rooms/{room_id}/messages/{message_id} deletes message correctly")
    
    def test_delete_chat_message_not_found(self):
        """Test DELETE /api/vr-rooms/{room_id}/messages/{message_id} returns 404 for non-existent message"""
        response = self.session.delete(f"{BASE_URL}/api/vr-rooms/{self.room_id}/messages/non-existent-message-id")
        
        assert response.status_code == 404
        
        print("✓ DELETE /api/vr-rooms/{room_id}/messages/{message_id} returns 404 for non-existent message")
    
    def test_delete_chat_message_room_not_found(self):
        """Test DELETE /api/vr-rooms/{room_id}/messages/{message_id} returns 404 for non-existent room"""
        response = self.session.delete(f"{BASE_URL}/api/vr-rooms/non-existent-room-id/messages/some-message-id")
        
        assert response.status_code == 404
        
        print("✓ DELETE /api/vr-rooms/{room_id}/messages/{message_id} returns 404 for non-existent room")


class TestVRRoomChatIntegration:
    """Integration tests for VR Room Chat workflow"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.user = login_response.json().get("user")
        else:
            pytest.skip("Authentication failed")
        
        yield
    
    def test_full_chat_workflow(self):
        """Test complete chat workflow: create room -> send messages -> get history -> delete message"""
        # 1. Create room
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "innovation",
            "title": "TEST_Full Chat Workflow Room"
        })
        
        assert create_response.status_code == 200
        room_id = create_response.json()["room"]["id"]
        
        # 2. Send multiple messages
        message_ids = []
        for i in range(3):
            send_response = self.session.post(f"{BASE_URL}/api/vr-rooms/{room_id}/messages", json={
                "content": f"Workflow test message {i+1}"
            })
            assert send_response.status_code == 200
            message_ids.append(send_response.json()["chat_message"]["id"])
        
        # 3. Get chat history
        get_response = self.session.get(f"{BASE_URL}/api/vr-rooms/{room_id}/messages")
        assert get_response.status_code == 200
        
        messages = get_response.json()["messages"]
        assert len(messages) == 3
        
        # Verify all messages are present
        retrieved_ids = [m["id"] for m in messages]
        for msg_id in message_ids:
            assert msg_id in retrieved_ids
        
        # 4. Delete one message
        delete_response = self.session.delete(f"{BASE_URL}/api/vr-rooms/{room_id}/messages/{message_ids[0]}")
        assert delete_response.status_code == 200
        
        # 5. Verify message count decreased
        get_response2 = self.session.get(f"{BASE_URL}/api/vr-rooms/{room_id}/messages")
        assert get_response2.status_code == 200
        assert len(get_response2.json()["messages"]) == 2
        
        # 6. Cleanup - close room
        self.session.delete(f"{BASE_URL}/api/vr-rooms/{room_id}")
        
        print("✓ Full chat workflow test passed")
    
    def test_chat_persists_after_room_ends(self):
        """Test that chat messages can still be retrieved after room ends"""
        # 1. Create room
        create_response = self.session.post(f"{BASE_URL}/api/vr-rooms", json={
            "chamber_type": "council",
            "title": "TEST_Chat Persistence Room"
        })
        room_id = create_response.json()["room"]["id"]
        
        # 2. Send a message
        send_response = self.session.post(f"{BASE_URL}/api/vr-rooms/{room_id}/messages", json={
            "content": "Message before room ends"
        })
        assert send_response.status_code == 200
        
        # 3. Close the room
        close_response = self.session.delete(f"{BASE_URL}/api/vr-rooms/{room_id}")
        assert close_response.status_code == 200
        
        # 4. Verify messages can still be retrieved
        get_response = self.session.get(f"{BASE_URL}/api/vr-rooms/{room_id}/messages")
        assert get_response.status_code == 200
        
        messages = get_response.json()["messages"]
        assert len(messages) >= 1
        assert any(m["content"] == "Message before room ends" for m in messages)
        
        print("✓ Chat messages persist after room ends")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
