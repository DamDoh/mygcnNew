"""
Test Calendar Integration and Ticket Confirmation Notifications
Tests for:
- Free ticket registration creates notification
- Notification contains correct message with calendar reminder
- Calendar URL generation (tested via frontend)
"""
import pytest
import requests
import os
import uuid
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_EMAIL = os.environ.get("TEST_USER_EMAIL", "alexandra.chen@gcnleader.com")
TEST_PASSWORD = TEST_USER_PASSWORD
TEST_EVENT_ID = "33de91f5-08c4-471f-92fe-82ac988da0c3"


class TestCalendarNotifications:
    """Test calendar integration and ticket confirmation notifications"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token for Alexandra Chen"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200, f"Login failed: {response.text}"
        return response.json()["token"]
    
    @pytest.fixture
    def new_test_user(self):
        """Create a new test user for notification testing"""
        unique_id = str(uuid.uuid4())[:8]
        email = f"test_calendar_{unique_id}@gcnleader.com"
        
        response = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={
                "email": email,
                "password": "TestPass123!",
                "full_name": f"Calendar Test {unique_id}",
                "sector": "A",
                "country": "United States",
                "city": "Test City"
            }
        )
        assert response.status_code == 200, f"Registration failed: {response.text}"
        data = response.json()
        return {"token": data["token"], "user": data["user"], "email": email}
    
    def test_event_has_ticket_tiers(self, auth_token):
        """Verify test event has ticket tiers including free tier"""
        response = requests.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        
        event = response.json()
        assert "ticket_tiers" in event
        assert len(event["ticket_tiers"]) > 0
        
        # Check for free tier (Observer Pass)
        free_tiers = [t for t in event["ticket_tiers"] if t["price"] == 0]
        assert len(free_tiers) > 0, "No free ticket tier found"
        
        print(f"Found {len(event['ticket_tiers'])} ticket tiers, {len(free_tiers)} free")
    
    def test_free_ticket_registration_creates_notification(self, new_test_user):
        """Test that registering for a free ticket creates a notification"""
        token = new_test_user["token"]
        
        # Get event to find free tier
        event_response = requests.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert event_response.status_code == 200
        
        event = event_response.json()
        free_tier = next((t for t in event["ticket_tiers"] if t["price"] == 0), None)
        assert free_tier is not None, "No free tier found"
        
        # Register for free ticket
        checkout_response = requests.post(
            f"{BASE_URL}/api/payments/checkout/session",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "tier_id": free_tier["id"],
                "event_id": TEST_EVENT_ID,
                "origin_url": "https://gcn-leaders-1.preview.emergentagent.com"
            }
        )
        assert checkout_response.status_code == 200
        
        checkout_data = checkout_response.json()
        assert checkout_data.get("free_ticket") == True
        assert checkout_data.get("ticket_id") is not None
        assert checkout_data.get("message") == "Free ticket registered successfully!"
        
        print(f"Free ticket created: {checkout_data['ticket_id']}")
        
        # Check notifications
        notif_response = requests.get(
            f"{BASE_URL}/api/notifications",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert notif_response.status_code == 200
        
        notifications = notif_response.json()["notifications"]
        assert len(notifications) > 0, "No notifications found"
        
        # Find ticket confirmation notification
        ticket_notif = next(
            (n for n in notifications if n["type"] == "ticket_confirmed"),
            None
        )
        assert ticket_notif is not None, "Ticket confirmation notification not found"
        
        # Verify notification content
        assert ticket_notif["title"] == "Ticket Confirmed!"
        assert "registered for" in ticket_notif["message"]
        assert "Add it to your calendar" in ticket_notif["message"]
        assert ticket_notif["link"] == f"/events/{TEST_EVENT_ID}"
        assert ticket_notif["related_id"] == checkout_data["ticket_id"]
        assert ticket_notif["read"] == False
        
        print(f"Notification created: {ticket_notif['title']}")
        print(f"Message: {ticket_notif['message']}")
    
    def test_my_ticket_endpoint_returns_ticket(self, auth_token):
        """Test that my-ticket endpoint returns user's ticket"""
        response = requests.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/my-ticket",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "ticket" in data
        
        # Alexandra should have a ticket
        ticket = data["ticket"]
        if ticket:
            assert ticket["event_id"] == TEST_EVENT_ID
            assert ticket["status"] == "valid"
            assert "tier_name" in ticket
            print(f"User has ticket: {ticket['tier_name']} (ID: {ticket['id'][:8]}...)")
        else:
            print("User does not have a ticket for this event")
    
    def test_duplicate_ticket_registration_fails(self, auth_token):
        """Test that registering for a ticket when user already has one fails"""
        # Get event to find free tier
        event_response = requests.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        event = event_response.json()
        free_tier = next((t for t in event["ticket_tiers"] if t["price"] == 0), None)
        
        if free_tier:
            # Try to register again (should fail)
            checkout_response = requests.post(
                f"{BASE_URL}/api/payments/checkout/session",
                headers={"Authorization": f"Bearer {auth_token}"},
                json={
                    "tier_id": free_tier["id"],
                    "event_id": TEST_EVENT_ID,
                    "origin_url": "https://gcn-leaders-1.preview.emergentagent.com"
                }
            )
            # Should return 400 if user already has a ticket
            assert checkout_response.status_code == 400
            assert "already have a ticket" in checkout_response.json().get("detail", "").lower()
            print("Duplicate registration correctly rejected")
    
    def test_notifications_endpoint(self, auth_token):
        """Test notifications endpoint returns proper structure"""
        response = requests.get(
            f"{BASE_URL}/api/notifications",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "notifications" in data
        assert "unread_count" in data
        assert isinstance(data["notifications"], list)
        assert isinstance(data["unread_count"], int)
        
        print(f"Found {len(data['notifications'])} notifications, {data['unread_count']} unread")
    
    def test_mark_notification_read(self, new_test_user):
        """Test marking a notification as read"""
        token = new_test_user["token"]
        
        # First create a notification by registering for free ticket
        event_response = requests.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}",
            headers={"Authorization": f"Bearer {token}"}
        )
        event = event_response.json()
        free_tier = next((t for t in event["ticket_tiers"] if t["price"] == 0), None)
        
        if free_tier:
            requests.post(
                f"{BASE_URL}/api/payments/checkout/session",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "tier_id": free_tier["id"],
                    "event_id": TEST_EVENT_ID,
                    "origin_url": "https://gcn-leaders-1.preview.emergentagent.com"
                }
            )
        
        # Get notifications
        notif_response = requests.get(
            f"{BASE_URL}/api/notifications",
            headers={"Authorization": f"Bearer {token}"}
        )
        notifications = notif_response.json()["notifications"]
        
        if notifications:
            notif_id = notifications[0]["id"]
            
            # Mark as read
            mark_response = requests.post(
                f"{BASE_URL}/api/notifications/{notif_id}/read",
                headers={"Authorization": f"Bearer {token}"}
            )
            assert mark_response.status_code == 200
            
            # Verify it's marked as read
            verify_response = requests.get(
                f"{BASE_URL}/api/notifications",
                headers={"Authorization": f"Bearer {token}"}
            )
            updated_notifs = verify_response.json()["notifications"]
            updated_notif = next((n for n in updated_notifs if n["id"] == notif_id), None)
            
            if updated_notif:
                assert updated_notif["read"] == True
                print(f"Notification {notif_id[:8]}... marked as read")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
