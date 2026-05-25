"""
Test QR Code Ticket System for GCN Events
Tests:
- QR code data generation for ticket holders
- QR code verification and check-in for organizers
- Authorization checks
"""
import pytest
import requests
import os
from conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, BASE_URL

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

# Test credentials from environment variables
ORGANIZER_EMAIL = os.environ.get('TEST_USER_EMAIL', 'alexandra.chen@gcnleader.com')
ORGANIZER_PASSWORD = TEST_USER_PASSWORD
ATTENDEE_EMAIL = os.environ.get('TEST_USER2_EMAIL', 'john.doe@gcnleader.com')
ATTENDEE_PASSWORD = os.environ.get('TEST_USER2_PASSWORD', 'GCNDemo123!')
TEST_EVENT_ID = os.environ.get('TEST_EVENT_ID', '46e9e758-460d-4775-ade6-eb66fe38a444')
TEST_TICKET_ID = os.environ.get('TEST_TICKET_ID', '093915a0-cbb4-4090-b7b4-82d53e9610e4')


class TestQRCodeTicketSystem:
    """QR Code Ticket System Tests"""
    
    @pytest.fixture(scope="class")
    def organizer_token(self):
        """Get organizer auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ORGANIZER_EMAIL,
            "password": ORGANIZER_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("token")
        pytest.skip(f"Organizer login failed: {response.status_code} - {response.text}")
    
    @pytest.fixture(scope="class")
    def attendee_token(self):
        """Get attendee auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ATTENDEE_EMAIL,
            "password": ATTENDEE_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("token")
        pytest.skip(f"Attendee login failed: {response.status_code} - {response.text}")
    
    @pytest.fixture(scope="class")
    def attendee_user_id(self, attendee_token):
        """Get attendee user ID"""
        response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {attendee_token}"
        })
        if response.status_code == 200:
            return response.json().get("id")
        return None
    
    @pytest.fixture(scope="class")
    def attendee_ticket(self, attendee_token):
        """Get attendee's ticket for the test event"""
        response = requests.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/my-ticket",
            headers={"Authorization": f"Bearer {attendee_token}"}
        )
        if response.status_code == 200:
            return response.json().get("ticket")
        return None
    
    # ============== QR Data Endpoint Tests ==============
    
    def test_get_qr_data_success(self, attendee_token, attendee_ticket):
        """Test GET /api/tickets/{ticket_id}/qr-data returns QR data for ticket holder"""
        if not attendee_ticket:
            pytest.skip("Attendee has no ticket for this event")
        
        ticket_id = attendee_ticket.get("id")
        response = requests.get(
            f"{BASE_URL}/api/tickets/{ticket_id}/qr-data",
            headers={"Authorization": f"Bearer {attendee_token}"}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Verify response structure
        assert "qr_data" in data, "Response should contain qr_data"
        assert "ticket_id" in data, "Response should contain ticket_id"
        assert "event_id" in data, "Response should contain event_id"
        
        # Verify QR data format: gcn-ticket:{event_id}:{ticket_id}:{signature}
        qr_data = data["qr_data"]
        assert qr_data.startswith("gcn-ticket:"), f"QR data should start with 'gcn-ticket:', got: {qr_data}"
        
        parts = qr_data.replace("gcn-ticket:", "").split(":")
        assert len(parts) == 3, f"QR data should have 3 parts after prefix, got: {parts}"
        
        qr_event_id, qr_ticket_id, signature = parts
        assert qr_event_id == TEST_EVENT_ID, "Event ID in QR should match"
        assert qr_ticket_id == ticket_id, "Ticket ID in QR should match"
        assert len(signature) == 16, "Signature should be 16 characters"
        
        print(f"QR Data generated successfully: {qr_data[:50]}...")
    
    def test_get_qr_data_unauthorized(self):
        """Test GET /api/tickets/{ticket_id}/qr-data requires authentication"""
        response = requests.get(f"{BASE_URL}/api/tickets/{TEST_TICKET_ID}/qr-data")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    
    def test_get_qr_data_wrong_user(self, organizer_token, attendee_ticket):
        """Test GET /api/tickets/{ticket_id}/qr-data rejects non-owner"""
        if not attendee_ticket:
            pytest.skip("Attendee has no ticket for this event")
        
        ticket_id = attendee_ticket.get("id")
        response = requests.get(
            f"{BASE_URL}/api/tickets/{ticket_id}/qr-data",
            headers={"Authorization": f"Bearer {organizer_token}"}
        )
        
        # Organizer should not be able to get QR data for someone else's ticket
        assert response.status_code == 403, f"Expected 403, got {response.status_code}: {response.text}"
    
    def test_get_qr_data_invalid_ticket(self, attendee_token):
        """Test GET /api/tickets/{ticket_id}/qr-data returns 404 for invalid ticket"""
        response = requests.get(
            f"{BASE_URL}/api/tickets/invalid-ticket-id/qr-data",
            headers={"Authorization": f"Bearer {attendee_token}"}
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
    
    # ============== QR Code Image Endpoint Tests ==============
    
    def test_get_qr_code_image(self, attendee_token, attendee_ticket):
        """Test GET /api/tickets/{ticket_id}/qr-code returns PNG image"""
        if not attendee_ticket:
            pytest.skip("Attendee has no ticket for this event")
        
        ticket_id = attendee_ticket.get("id")
        response = requests.get(
            f"{BASE_URL}/api/tickets/{ticket_id}/qr-code",
            headers={"Authorization": f"Bearer {attendee_token}"}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        assert response.headers.get("Content-Type") == "image/png", "Should return PNG image"
        assert len(response.content) > 0, "Image content should not be empty"
        
        print(f"QR Code image generated: {len(response.content)} bytes")
    
    # ============== QR Verification Endpoint Tests ==============
    
    def test_qr_verify_success(self, organizer_token, attendee_token, attendee_ticket):
        """Test POST /api/events/{event_id}/qr-verify verifies valid QR code"""
        if not attendee_ticket:
            pytest.skip("Attendee has no ticket for this event")
        
        ticket_id = attendee_ticket.get("id")
        
        # First get the QR data
        qr_response = requests.get(
            f"{BASE_URL}/api/tickets/{ticket_id}/qr-data",
            headers={"Authorization": f"Bearer {attendee_token}"}
        )
        assert qr_response.status_code == 200
        qr_data = qr_response.json()["qr_data"]
        
        # Verify QR code as organizer (without auto check-in to preserve state)
        verify_response = requests.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/qr-verify",
            headers={"Authorization": f"Bearer {organizer_token}"},
            json={"qr_code": qr_data, "auto_checkin": False}
        )
        
        assert verify_response.status_code == 200, f"Expected 200, got {verify_response.status_code}: {verify_response.text}"
        
        data = verify_response.json()
        assert data.get("valid") == True, "QR code should be valid"
        assert "ticket" in data, "Response should contain ticket info"
        
        ticket_info = data["ticket"]
        assert "holder_name" in ticket_info, "Ticket info should have holder_name"
        assert "tier_name" in ticket_info, "Ticket info should have tier_name"
        
        print(f"QR Verification successful for: {ticket_info.get('holder_name')}")
    
    def test_qr_verify_with_auto_checkin(self, organizer_token, attendee_token, attendee_ticket):
        """Test POST /api/events/{event_id}/qr-verify with auto_checkin=true"""
        if not attendee_ticket:
            pytest.skip("Attendee has no ticket for this event")
        
        ticket_id = attendee_ticket.get("id")
        
        # Get QR data
        qr_response = requests.get(
            f"{BASE_URL}/api/tickets/{ticket_id}/qr-data",
            headers={"Authorization": f"Bearer {attendee_token}"}
        )
        qr_data = qr_response.json()["qr_data"]
        
        # Verify with auto check-in
        verify_response = requests.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/qr-verify",
            headers={"Authorization": f"Bearer {organizer_token}"},
            json={"qr_code": qr_data, "auto_checkin": True}
        )
        
        assert verify_response.status_code == 200
        data = verify_response.json()
        
        # Should either check in or report already checked in
        assert data.get("valid") == True, "QR code should be valid"
        assert data.get("checked_in") == True or data.get("already_checked_in") == True, \
            "Should either check in or report already checked in"
        
        if data.get("checked_in"):
            print(f"Auto check-in successful at: {data.get('checked_in_at')}")
        else:
            print(f"Already checked in at: {data.get('checked_in_at')}")
    
    def test_qr_verify_invalid_format(self, organizer_token):
        """Test POST /api/events/{event_id}/qr-verify rejects invalid QR format"""
        response = requests.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/qr-verify",
            headers={"Authorization": f"Bearer {organizer_token}"},
            json={"qr_code": "invalid-qr-code", "auto_checkin": False}
        )
        
        assert response.status_code == 200  # Returns 200 with valid=false
        data = response.json()
        assert data.get("valid") == False, "Invalid QR should return valid=false"
        assert "error" in data, "Should contain error message"
        assert data.get("error_type") == "invalid_format", f"Error type should be invalid_format, got: {data.get('error_type')}"
    
    def test_qr_verify_wrong_event(self, organizer_token, attendee_token, attendee_ticket):
        """Test POST /api/events/{event_id}/qr-verify rejects QR for different event"""
        if not attendee_ticket:
            pytest.skip("Attendee has no ticket for this event")
        
        ticket_id = attendee_ticket.get("id")
        
        # Get QR data
        qr_response = requests.get(
            f"{BASE_URL}/api/tickets/{ticket_id}/qr-data",
            headers={"Authorization": f"Bearer {attendee_token}"}
        )
        qr_data = qr_response.json()["qr_data"]
        
        # Try to verify against a different event
        response = requests.post(
            f"{BASE_URL}/api/events/different-event-id/qr-verify",
            headers={"Authorization": f"Bearer {organizer_token}"},
            json={"qr_code": qr_data, "auto_checkin": False}
        )
        
        # Should return 404 for non-existent event or 200 with wrong_event error
        if response.status_code == 200:
            data = response.json()
            assert data.get("valid") == False
            assert data.get("error_type") == "wrong_event"
        else:
            assert response.status_code == 404
    
    def test_qr_verify_tampered_signature(self, organizer_token, attendee_token, attendee_ticket):
        """Test POST /api/events/{event_id}/qr-verify rejects tampered QR code"""
        if not attendee_ticket:
            pytest.skip("Attendee has no ticket for this event")
        
        ticket_id = attendee_ticket.get("id")
        
        # Get QR data
        qr_response = requests.get(
            f"{BASE_URL}/api/tickets/{ticket_id}/qr-data",
            headers={"Authorization": f"Bearer {attendee_token}"}
        )
        qr_data = qr_response.json()["qr_data"]
        
        # Tamper with the signature
        tampered_qr = qr_data[:-4] + "XXXX"
        
        response = requests.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/qr-verify",
            headers={"Authorization": f"Bearer {organizer_token}"},
            json={"qr_code": tampered_qr, "auto_checkin": False}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data.get("valid") == False, "Tampered QR should be invalid"
        assert data.get("error_type") == "invalid_signature", f"Error type should be invalid_signature, got: {data.get('error_type')}"
    
    def test_qr_verify_unauthorized(self):
        """Test POST /api/events/{event_id}/qr-verify requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/qr-verify",
            json={"qr_code": "gcn-ticket:test:test:test", "auto_checkin": False}
        )
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    
    def test_qr_verify_non_organizer(self, attendee_token, attendee_ticket):
        """Test POST /api/events/{event_id}/qr-verify rejects non-organizer"""
        if not attendee_ticket:
            pytest.skip("Attendee has no ticket for this event")
        
        ticket_id = attendee_ticket.get("id")
        
        # Get QR data
        qr_response = requests.get(
            f"{BASE_URL}/api/tickets/{ticket_id}/qr-data",
            headers={"Authorization": f"Bearer {attendee_token}"}
        )
        qr_data = qr_response.json()["qr_data"]
        
        # Try to verify as non-organizer
        response = requests.post(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/qr-verify",
            headers={"Authorization": f"Bearer {attendee_token}"},
            json={"qr_code": qr_data, "auto_checkin": False}
        )
        
        assert response.status_code == 403, f"Expected 403, got {response.status_code}: {response.text}"
    
    # ============== Attendee Stats Tests ==============
    
    def test_attendee_stats_includes_checkin_data(self, organizer_token):
        """Test GET /api/events/{event_id}/attendees/stats includes check-in stats"""
        response = requests.get(
            f"{BASE_URL}/api/events/{TEST_EVENT_ID}/attendees/stats",
            headers={"Authorization": f"Bearer {organizer_token}"}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "summary" in data, "Response should contain summary"
        
        summary = data["summary"]
        assert "total_registered" in summary, "Summary should have total_registered"
        assert "checked_in" in summary, "Summary should have checked_in"
        assert "check_in_rate" in summary, "Summary should have check_in_rate"
        assert "total_revenue" in summary, "Summary should have total_revenue"
        
        print(f"Stats: {summary['total_registered']} registered, {summary['checked_in']} checked in ({summary['check_in_rate']}%)")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
