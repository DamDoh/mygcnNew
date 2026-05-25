"""
Shared test configuration for GCN backend tests.
All test credentials and settings should be loaded from environment variables.
"""
import os
import pytest
import requests

# API Configuration
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001').rstrip('/')

# Test User Credentials (from environment with fallbacks for development)
TEST_USER_EMAIL = os.environ.get('TEST_USER_EMAIL', 'leader1@gcn-council.org')
TEST_USER_PASSWORD = os.environ.get('TEST_USER_PASSWORD', 'GCNDemo123!')

# Admin credentials
TEST_ADMIN_EMAIL = os.environ.get('TEST_ADMIN_EMAIL', TEST_USER_EMAIL)
TEST_ADMIN_PASSWORD = os.environ.get('TEST_ADMIN_PASSWORD', TEST_USER_PASSWORD)

# Secondary test user for multi-user tests
TEST_USER2_EMAIL = os.environ.get('TEST_USER2_EMAIL', 'test2@gcnleader.com')
TEST_USER2_PASSWORD = os.environ.get('TEST_USER2_PASSWORD', 'TestPass123!')

# Test room/resource IDs
TEST_COUNCIL_ROOM_ID = os.environ.get('TEST_COUNCIL_ROOM_ID', '269f76c2-9cb9-4410-a2b2-ab7f9dee1c4f')
TEST_EVENT_ID = os.environ.get('TEST_EVENT_ID', '')

# Timeouts
TEST_TIMEOUT = int(os.environ.get('TEST_TIMEOUT', '30'))


@pytest.fixture
def client():
    """HTTP client fixture for API testing"""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s
