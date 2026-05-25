"""
Comprehensive tests for enhanced messaging features
Tests: Edit, Forward, Reply, Pin, Mute, Archive, Drafts, Presence, Invite Links
"""

import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from bson import ObjectId

from backend.core.auth import create_access_token
from backend.core.database import db


class TestMessageEditing:
    """Test message editing functionality"""

    def test_edit_own_message(self, client: TestClient, test_user, test_recipient, test_message):
        """User can edit their own message"""
        token = create_access_token(test_user["id"])
        response = client.put(
            f"/messages/{test_message['id']}/edit",
            json={"content": "Updated message content"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["content"] == "Updated message content"
        assert data["edited_at"] is not None

    def test_cannot_edit_others_message(self, client: TestClient, test_user, test_message):
        """User cannot edit someone else's message"""
        token = create_access_token(test_user["id"])
        response = client.put(
            f"/messages/{test_message['id']}/edit",
            json={"content": "Trying to edit"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403

    def test_edit_empty_content_fails(self, client: TestClient, test_user, test_message):
        """Cannot edit message to empty content"""
        token = create_access_token(test_user["id"])
        response = client.put(
            f"/messages/{test_message['id']}/edit",
            json={"content": "   "},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 400


class TestMessageForwarding:
    """Test message forwarding"""

    def test_forward_message_to_user(self, client: TestClient, test_user, test_recipient, test_message):
        """User can forward message to another user"""
        token = create_access_token(test_user["id"])
        response = client.post(
            f"/messages/{test_message['id']}/forward",
            json={
                "conversation_id": test_recipient["id"],
                "forward_note": "Check this out"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "new_message_id" in data
        assert data["conversation_id"] == test_recipient["id"]

    def test_forward_message_to_group(self, client: TestClient, test_user, test_group, test_message):
        """User can forward message to group"""
        token = create_access_token(test_user["id"])
        response = client.post(
            f"/messages/{test_message['id']}/forward",
            json={"conversation_id": test_group["id"]},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200


class TestMessageReply:
    """Test threaded replies"""

    def test_reply_to_message(self, client: TestClient, test_user, test_recipient, test_message):
        """User can reply to a message creating thread"""
        token = create_access_token(test_user["id"])
        response = client.post(
            "/messages/reply",
            json={
                "parent_message_id": test_message["id"],
                "content": "This is a reply"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["parent_message_id"] == test_message["id"]
        assert data["content"] == "This is a reply"

    def test_reply_increments_parent_count(self, client: TestClient, test_user, test_message):
        """Replying increases parent message reply_count"""
        token = create_access_token(test_user["id"])
        # Get initial count
        initial = client.get(
            f"/messages/conversation/{test_message['recipient_id']}",
            headers={"Authorization": f"Bearer {token}"}
        )
        parent_msg = [m for m in initial.json()["messages"] if m["id"] == test_message["id"]][0]
        initial_count = parent_msg.get("reply_count", 0)

        # Send reply
        client.post(
            "/messages/reply",
            json={
                "parent_message_id": test_message["id"],
                "content": "Reply"
            },
            headers={"Authorization": f"Bearer {token}"}
        )

        # Check count increased
        updated = client.get(
            f"/messages/conversation/{test_message['recipient_id']}",
            headers={"Authorization": f"Bearer {token}"}
        )
        parent_msg = [m for m in updated.json()["messages"] if m["id"] == test_message["id"]][0]
        assert parent_msg["reply_count"] == initial_count + 1


class TestMessagePinning:
    """Test message pinning"""

    def test_pin_message(self, client: TestClient, test_user, test_group, test_message):
        """Group member can pin a message"""
        token = create_access_token(test_user["id"])
        response = client.post(
            f"/messages/{test_message['id']}/pin",
            json={"message_id": test_message["id"], "pinned": True},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["pinned"] is True

    def test_get_pinned_messages(self, client: TestClient, test_user, test_group, test_message):
        """Can retrieve pinned messages for group"""
        # Pin a message first
        token = create_access_token(test_user["id"])
        client.post(
            f"/messages/{test_message['id']}/pin",
            json={"message_id": test_message["id"], "pinned": True},
            headers={"Authorization": f"Bearer {token}"}
        )

        # Get pinned
        response = client.get(
            f"/messages/groups/{test_group['id']}/pinned",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert len(response.json()) >= 1

    def test_unpin_message(self, client: TestClient, test_user, test_message):
        """Can unpin a message"""
        token = create_access_token(test_user["id"])
        response = client.post(
            f"/messages/{test_message['id']}/pin",
            json={"message_id": test_message["id"], "pinned": False},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["pinned"] is False


class TestConversationManagement:
    """Test conversation mute/archive"""

    def test_mute_conversation(self, client: TestClient, test_user, test_recipient):
        """User can mute a conversation"""
        token = create_access_token(test_user["id"])
        response = client.put(
            f"/messages/conversations/{test_recipient['id']}/mute",
            json={"conversation_id": test_recipient["id"], "muted": True},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["muted"] is True

    def test_archive_conversation(self, client: TestClient, test_user, test_recipient):
        """User can archive a conversation"""
        token = create_access_token(test_user["id"])
        response = client.put(
            f"/messages/conversations/{test_recipient['id']}/archive",
            json={"conversation_id": test_recipient["id"], "archived": True},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["archived"] is True

    def test_get_conversation_settings(self, client: TestClient, test_user):
        """Can retrieve user's conversation settings"""
        token = create_access_token(test_user["id"])
        response = client.get(
            "/messages/conversations/settings",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestMessageDrafts:
    """Test draft functionality"""

    def test_save_and_retrieve_draft(self, client: TestClient, test_user, test_recipient):
        """User can save and retrieve draft"""
        token = create_access_token(test_user["id"])
        
        # Save draft
        response = client.post(
            "/messages/drafts",
            json={
                "conversation_id": test_recipient["id"],
                "content": "Draft message"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200

        # Retrieve draft
        response = client.get(
            f"/messages/drafts/{test_recipient['id']}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["content"] == "Draft message"

    def test_delete_draft(self, client: TestClient, test_user, test_recipient):
        """User can delete draft"""
        token = create_access_token(test_user["id"])
        
        # Save then delete
        client.post(
            "/messages/drafts",
            json={"conversation_id": test_recipient["id"], "content": "To delete"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        response = client.delete(
            f"/messages/drafts/{test_recipient['id']}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200


class TestGroupInviteLinks:
    """Test group invite link generation"""

    def test_generate_invite_link(self, client: TestClient, test_user, test_group):
        """Group admin can generate invite link"""
        token = create_access_token(test_user["id"])
        response = client.post(
            f"/messages/groups/{test_group['id']}/invite-link",
            json={"group_id": test_group["id"], "max_uses": 5, "expires_at": None},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "invite_code" in data
        assert "invite_url" in data

    def test_join_group_by_invite(self, client: TestClient, test_user, test_invite):
        """User can join group using invite code"""
        token = create_access_token(test_user["id"])
        response = client.post(
            f"/messages/groups/join/{test_invite['code']}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["group_id"] == test_invite["group_id"]

    def test_invalid_invite_fails(self, client: TestClient, test_user):
        """Invalid invite code returns 404"""
        token = create_access_token(test_user["id"])
        response = client.post(
            "/messages/groups/join/invalidcode123",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 404


class TestOnlinePresence:
    """Test online presence system"""

    def test_update_presence(self, client: TestClient, test_user):
        """User can update their presence"""
        token = create_access_token(test_user["id"])
        response = client.post(
            "/messages/presence",
            json={"status": "online"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["status"] == "online"

    def test_get_presence(self, client: TestClient, test_user):
        """Can retrieve user presence"""
        token = create_access_token(test_user["id"])
        # First set presence
        client.post(
            "/messages/presence",
            json={"status": "online"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Get presence
        response = client.get(
            f"/messages/presence/{test_user['id']}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "online"

    def test_bulk_presence(self, client: TestClient, test_user, test_recipient):
        """Can get presence for multiple users"""
        token = create_access_token(test_user["id"])
        response = client.get(
            f"/messages/presence/bulk?user_ids={test_user['id']}&user_ids={test_recipient['id']}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert len(response.json()) == 2


class TestDeliveryStatus:
    """Test delivery status tracking"""

    def test_update_delivery_status(self, client: TestClient, test_user, test_message):
        """Can update delivery status for messages"""
        token = create_access_token(test_user["id"])
        response = client.post(
            "/messages/delivery/update",
            json={"message_ids": [test_message["id"]], "status": "delivered"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["updated"] == 1


class TestReadReceipts:
    """Test enhanced read receipts"""

    def test_mark_multiple_read(self, client: TestClient, test_user, test_messages):
        """Can mark multiple messages as read at once"""
        token = create_access_token(test_user["id"])
        message_ids = [m["id"] for m in test_messages[:3]]
        
        response = client.put(
            "/messages/read/bulk",
            json={"message_ids": message_ids, "conversation_id": test_messages[0]["recipient_id"]},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["marked_count"] == 3


# Note: Fixtures (test_user, test_recipient, test_message, test_group, test_invite) 
# should be defined in conftest.py with appropriate setup
