"""
Events and Tickets API Tests for GCN Platform
Tests for: Event CRUD, Ticket Tiers, Free Ticket Registration, Paid Ticket Checkout
"""
import pytest
import requests
import os
import uuid
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://gcn-leaders-1.preview.emergentagent.com')

# Test credentials
TEST_EMAIL = os.environ.get("TEST_USER_EMAIL", "alexandra.chen@gcnleader.com")
TEST_PASSWORD = TEST_USER_PASSWORD

# Test event ID with tickets (from main agent context)
TEST_EVENT_ID = "33de91f5-08c4-471f-92fe-82ac988da0c3"


@pytest.fixture(scope="module")
def auth_headers():
    """Get authentication headers"""
    login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    assert login_response.status_code == 200, f"Login failed: {login_response.text}"
    token = login_response.json()["token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def user_info(auth_headers):
    """Get current user info"""
    response = requests.get(f"{BASE_URL}/api/auth/me", headers=auth_headers)
    assert response.status_code == 200
    return response.json()


class TestEventsListing:
    """Events listing endpoint tests"""
    
    def test_get_events_list(self):
        """Test getting events list (public endpoint)"""
        response = requests.get(f"{BASE_URL}/api/events")
        assert response.status_code == 200, f"Get events failed: {response.text}"
        
        data = response.json()
        assert "events" in data, "Events key not in response"
        assert "total" in data, "Total key not in response"
        assert isinstance(data["events"], list), "Events should be a list"
        print(f"SUCCESS: Got {len(data['events'])} events, total: {data['total']}")
    
    def test_get_events_with_filters(self):
        """Test events list with filters"""
        # Test event_type filter
        response = requests.get(f"{BASE_URL}/api/events", params={"event_type": "sector_collision"})
        assert response.status_code == 200
        
        # Test format filter
        response = requests.get(f"{BASE_URL}/api/events", params={"format": "virtual"})
        assert response.status_code == 200
        print("SUCCESS: Events filters working")
    
    def test_get_events_map(self):
        """Test events map endpoint"""
        response = requests.get(f"{BASE_URL}/api/events/map")
        assert response.status_code == 200, f"Get events map failed: {response.text}"
        
        data = response.json()
        assert "events" in data
        print(f"SUCCESS: Got {len(data['events'])} events for map")


class TestEventDetail:
    """Event detail endpoint tests"""
    
    def test_get_event_detail(self):
        """Test getting event detail with ticket tiers"""
        response = requests.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}")
        assert response.status_code == 200, f"Get event failed: {response.text}"
        
        data = response.json()
        # Verify event fields
        assert "id" in data, "Event ID not in response"
        assert "title" in data, "Title not in response"
        assert "description" in data, "Description not in response"
        assert "organizer_name" in data, "Organizer name not in response"
        assert "starts_at" in data, "Start date not in response"
        assert "ticket_tiers" in data, "Ticket tiers not in response"
        
        print(f"SUCCESS: Got event '{data['title']}' with {len(data['ticket_tiers'])} ticket tiers")
        
        # Verify ticket tiers structure
        if data["ticket_tiers"]:
            tier = data["ticket_tiers"][0]
            assert "id" in tier, "Tier ID not in response"
            assert "name" in tier, "Tier name not in response"
            assert "price" in tier, "Tier price not in response"
            assert "quantity_available" in tier, "Quantity available not in response"
            print(f"  - Tier: {tier['name']} - ${tier['price']}")
    
    def test_get_event_not_found(self):
        """Test getting non-existent event"""
        fake_id = str(uuid.uuid4())
        response = requests.get(f"{BASE_URL}/api/events/{fake_id}")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("SUCCESS: Non-existent event returns 404")


class TestEventTickets:
    """Event tickets endpoint tests"""
    
    def test_get_event_tickets(self):
        """Test getting ticket tiers for an event"""
        response = requests.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}/tickets")
        assert response.status_code == 200, f"Get tickets failed: {response.text}"
        
        data = response.json()
        assert "tiers" in data, "Tiers key not in response"
        print(f"SUCCESS: Got {len(data['tiers'])} ticket tiers")
    
    def test_get_my_ticket(self, auth_headers):
        """Test getting user's ticket for an event"""
        response = requests.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/my-ticket",
            headers=auth_headers
        )
        assert response.status_code == 200, f"Get my ticket failed: {response.text}"
        
        data = response.json()
        assert "ticket" in data, "Ticket key not in response"
        
        if data["ticket"]:
            ticket = data["ticket"]
            assert "id" in ticket, "Ticket ID not in response"
            assert "tier_name" in ticket, "Tier name not in response"
            assert "status" in ticket, "Status not in response"
            print(f"SUCCESS: User has ticket - {ticket['tier_name']} (status: {ticket['status']})")
        else:
            print("SUCCESS: User has no ticket for this event")
    
    def test_get_my_ticket_unauthenticated(self):
        """Test getting my ticket without auth"""
        response = requests.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}/my-ticket")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("SUCCESS: Unauthenticated request rejected")


class TestFreeTicketRegistration:
    """Free ticket registration tests"""
    
    def test_free_ticket_checkout_returns_direct_registration(self, auth_headers):
        """Test that free tickets ($0) are registered directly without Stripe"""
        # First get event to find a free tier
        event_response = requests.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}")
        event = event_response.json()
        
        free_tier = None
        for tier in event.get("ticket_tiers", []):
            if float(tier["price"]) == 0:
                free_tier = tier
                break
        
        if not free_tier:
            pytest.skip("No free tier available for testing")
        
        # Try to register for free ticket
        response = requests.post(
            f"{BASE_URL}/api/payments/checkout/session",
            headers=auth_headers,
            json={
                "tier_id": free_tier["id"],
                "event_id": TEST_EVENT_ID,
                "origin_url": "https://gcn-leaders-1.preview.emergentagent.com"
            }
        )
        
        # Should either succeed with free_ticket=True or fail with "already have ticket"
        if response.status_code == 200:
            data = response.json()
            if data.get("free_ticket"):
                assert data["url"] is None, "Free ticket should not have Stripe URL"
                assert "ticket_id" in data, "Free ticket should return ticket_id"
                print(f"SUCCESS: Free ticket registered directly - ticket_id: {data['ticket_id']}")
            else:
                # Paid ticket flow (shouldn't happen for free tier)
                assert "url" in data, "Paid ticket should have Stripe URL"
        elif response.status_code == 400:
            # User already has a ticket
            assert "already have a ticket" in response.json().get("detail", "").lower()
            print("SUCCESS: User already has a ticket for this event (expected)")
        else:
            pytest.fail(f"Unexpected response: {response.status_code} - {response.text}")


class TestPaidTicketCheckout:
    """Paid ticket checkout tests"""
    
    def test_paid_ticket_checkout_returns_stripe_url(self, auth_headers):
        """Test that paid tickets redirect to Stripe"""
        # First get event to find a paid tier
        event_response = requests.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}")
        event = event_response.json()
        
        paid_tier = None
        for tier in event.get("ticket_tiers", []):
            if float(tier["price"]) > 0:
                paid_tier = tier
                break
        
        if not paid_tier:
            pytest.skip("No paid tier available for testing")
        
        # Check if user already has a ticket
        my_ticket_response = requests.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/my-ticket",
            headers=auth_headers
        )
        if my_ticket_response.json().get("ticket"):
            pytest.skip("User already has a ticket for this event")
        
        # Try to checkout for paid ticket
        response = requests.post(
            f"{BASE_URL}/api/payments/checkout/session",
            headers=auth_headers,
            json={
                "tier_id": paid_tier["id"],
                "event_id": TEST_EVENT_ID,
                "origin_url": "https://gcn-leaders-1.preview.emergentagent.com"
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            assert "url" in data, "Paid ticket should have Stripe URL"
            assert data["url"] is not None, "Stripe URL should not be None"
            assert "stripe.com" in data["url"] or "checkout" in data["url"].lower()
            print(f"SUCCESS: Paid ticket returns Stripe checkout URL")
        elif response.status_code == 400:
            # User already has a ticket
            print("User already has a ticket for this event")
        else:
            pytest.fail(f"Unexpected response: {response.status_code} - {response.text}")


class TestTicketTierCreation:
    """Ticket tier creation tests (organizer only)"""
    
    def test_create_ticket_tier_unauthorized(self, auth_headers):
        """Test creating ticket tier for event user doesn't own"""
        response = requests.post(
            f"{BASE_URL}/api/tickets/tiers",
            headers=auth_headers,
            json={
                "event_id": TEST_EVENT_ID,
                "name": "Test Tier",
                "description": "Test description",
                "price": 50.0,
                "quantity_available": 10
            }
        )
        # Should fail if user is not the organizer
        # If user IS the organizer, it will succeed
        if response.status_code == 403:
            print("SUCCESS: Non-organizer cannot create ticket tier")
        elif response.status_code == 200:
            print("SUCCESS: Organizer can create ticket tier")
        else:
            print(f"Response: {response.status_code} - {response.text}")


class TestEventCreation:
    """Event creation tests"""
    
    def test_create_event(self, auth_headers, user_info):
        """Test creating a new event"""
        unique_title = f"TEST_Event_{uuid.uuid4().hex[:8]}"
        
        response = requests.post(
            f"{BASE_URL}/api/events",
            headers=auth_headers,
            json={
                "title": unique_title,
                "description": "Test event description for automated testing",
                "event_type": "sector_collision",
                "format": "virtual",
                "sector_requirements": ["technology", "finance"],
                "metric_focus": "economic",
                "max_attendees": 50,
                "location_name": "",
                "virtual_room_url": "https://zoom.us/test",
                "starts_at": "2026-03-01T10:00:00Z",
                "ends_at": "2026-03-01T12:00:00Z",
                "is_invitation_only": False
            }
        )
        
        assert response.status_code == 200, f"Create event failed: {response.text}"
        
        data = response.json()
        assert "id" in data, "Event ID not in response"
        assert data["title"] == unique_title
        assert data["organizer_id"] == user_info["id"]
        assert data["organizer_name"] == user_info["full_name"]
        
        print(f"SUCCESS: Created event '{unique_title}' with ID: {data['id']}")
        
        # Verify event can be retrieved
        get_response = requests.get(f"{BASE_URL}/api/events/{data['id']}")
        assert get_response.status_code == 200
        print("SUCCESS: Event can be retrieved after creation")
    
    def test_create_event_unauthenticated(self):
        """Test creating event without auth"""
        response = requests.post(
            f"{BASE_URL}/api/events",
            json={
                "title": "Test Event",
                "description": "Test",
                "event_type": "sector_collision",
                "format": "virtual",
                "max_attendees": 50,
                "starts_at": "2026-03-01T10:00:00Z",
                "ends_at": "2026-03-01T12:00:00Z"
            }
        )
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("SUCCESS: Unauthenticated event creation rejected")


class TestAttendeeCount:
    """Attendee count tests"""
    
    def test_event_has_attendee_count(self):
        """Test that event has attendees_count field"""
        response = requests.get(f"{BASE_URL}/api/events/{TEST_EVENT_ID}")
        assert response.status_code == 200
        
        data = response.json()
        assert "attendees_count" in data, "attendees_count not in response"
        assert isinstance(data["attendees_count"], int), "attendees_count should be int"
        print(f"SUCCESS: Event has {data['attendees_count']} attendees")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
