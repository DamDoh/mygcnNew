"""
Test suite for GCN Authentication
Tests for login, registration, token management, and security
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient


# Mock database for testing
class MockDB:
    def __init__(self):
        self.users = []
        self.sessions = {}
    
    async def find_one(self, query, projection=None):
        for user in self.users:
            if query.get("email") and user.get("email") == query["email"]:
                return user
            if query.get("id") and user.get("id") == query["id"]:
                return user
        return None
    
    async def insert_one(self, doc):
        self.users.append(doc)
        return Mock(modified_count=1)
    
    async def update_one(self, query, update):
        for user in self.users:
            if query.get("id") and user.get("id") == query["id"]:
                if "$set" in update:
                    user.update(update["$set"])
                if "$inc" in update:
                    for key, val in update["$inc"].items():
                        user[key] = user.get(key, 0) + val
                return Mock(modified_count=1)
        return Mock(modified_count=0)


@pytest.fixture
def mock_db():
    return MockDB()


class TestPasswordHashing:
    """Test password hashing and verification"""
    
    def test_hash_password_returns_string(self):
        from core.auth import hash_password
        result = hash_password("testpassword123")
        assert isinstance(result, str)
        assert result != "testpassword123"
    
    def test_verify_password_correct(self):
        from core.auth import hash_password, verify_password
        hashed = hash_password("mypassword")
        assert verify_password("mypassword", hashed) is True
    
    def test_verify_password_wrong(self):
        from core.auth import hash_password, verify_password
        hashed = hash_password("mypassword")
        assert verify_password("wrongpassword", hashed) is False


class TestJWTTokens:
    """Test JWT token creation and validation"""
    
    def test_create_token_returns_string(self):
        from core.auth import create_token
        result = create_token("test-user-123")
        assert isinstance(result, str)
    
    def test_token_contains_user_id(self):
        import jwt
        from core.auth import create_token, JWT_SECRET, JWT_ALGORITHM
        token = create_token("user-456")
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        assert payload["user_id"] == "user-456"
    
    def test_token_has_expiry(self):
        import jwt
        from core.auth import create_token, JWT_SECRET, JWT_ALGORITHM
        token = create_token("user-789")
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        assert "exp" in payload


class TestBruteForceProtection:
    """Test rate limiting on login"""
    
    @pytest.mark.asyncio
    async def test_login_rate_limit_rejected(self):
        from core.cache import CacheManager
        cache = CacheManager()
        cache._initialized = True
        cache._client = Mock()
        
        # Simulate rate limit exceeded
        cache._client.get = AsyncMock(return_value="10")
        
        from core.cache import CacheKeys
        cache_keys = CacheKeys()
        
        is_allowed, _ = await cache.check_rate_limit(
            "rate_limit:login:test@test.com:ip", 
            5,  # max 5 attempts
            300  # 5 min window
        )
        
        assert is_allowed is False


class TestTokenBlacklist:
    """Test token revocation on logout"""
    
    @pytest.mark.asyncio
    async def test_blacklist_stores_token(self):
        from core.cache import CacheManager
        cache = CacheManager()
        cache._initialized = True
        cache._client = Mock()
        cache._client.setex = AsyncMock(return_value=True)
        
        from core.cache import CacheKeys
        cache_keys = CacheKeys()
        
        result = await cache_keys.blacklist_token("test-token-123", ttl=86400)
        
        assert result is True


class TestGamification:
    """Test points and tier system"""
    
    @pytest.mark.asyncio
    async def test_award_points_increments(self, mock_db):
        from core.gamification import award_points
        
        # Setup mock user
        mock_db.users.append({
            "id": "user-123",
            "impact_points": 0,
            "trust_score": 0,
            "membership_tier": "bronze",
            "badges": ["newcomer"]
        })
        
        with patch('core.gamification.db', mock_db):
            await award_points("user-123", "registration", 50)
        
        user = next((u for u in mock_db.users if u["id"] == "user-123"), None)
        assert user["impact_points"] == 50
    
    @pytest.mark.asyncio
    async def test_tier_upgrade_on_threshold(self):
        from core.auth import get_trust_tier
        
        assert get_trust_tier(0) == "bronze"
        assert get_trust_tier(100) == "silver"
        assert get_trust_tier(300) == "gold"
        assert get_trust_tier(500) == "council"


class TestSecurityHeaders:
    """Test security middleware"""
    
    def test_security_headers_present(self):
        from core.middleware import SecurityHeadersMiddleware
        
        # Test that middleware adds required headers
        middleware = SecurityHeadersMiddleware(Mock())
        
        # Create mock response
        mock_response = Mock()
        mock_response.headers = {}
        
        # Run dispatch
        async def mock_call_next(request):
            return mock_response
        
        asyncio.run(middleware.dispatch(Mock(), mock_call_next))
        
        assert "X-Content-Type-Options" in mock_response.headers
        assert mock_response.headers["X-Content-Type-Options"] == "nosniff"


class TestInputValidation:
    """Test input sanitization"""
    
    def test_sanitize_input_removes_operators(self):
        from core.security import sanitize_input
        
        # Test MongoDB operator injection
        result = sanitize_input("$where: {something}")
        assert "$where" not in result
    
    def test_validate_user_id_format(self):
        from core.security import validate_user_id
        
        # Valid UUID
        assert validate_user_id("550e8400-e29b-41d4-a716-446655440000") is True
        
        # Invalid
        assert validate_user_id("") is False
        assert validate_user_id("'; DROP TABLE users;--") is False
    
    def test_validate_sector(self):
        from core.security import validate_sector
        
        assert validate_sector("A") is True
        assert validate_sector("G") is True
        assert validate_sector("X") is False
        assert validate_sector("") is False


# Run all tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])