"""
GCN Microservices Configuration
Centralized configuration management for all services
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class ServiceConfig(BaseSettings):
    """Base configuration for all GCN services"""
    
    # Service Identity
    SERVICE_NAME: str = "gcn-api"
    SERVICE_VERSION: str = "2.1.0"
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")
    
    # MongoDB Configuration
    MONGO_URL: str = Field(..., env="MONGO_URL")
    DB_NAME: str = Field(default="gcn_db", env="DB_NAME")
    MONGO_MAX_POOL_SIZE: int = Field(default=100, env="MONGO_MAX_POOL_SIZE")
    MONGO_MIN_POOL_SIZE: int = Field(default=10, env="MONGO_MIN_POOL_SIZE")
    
    # Redis Configuration
    REDIS_URL: str = Field(default="redis://localhost:6379", env="REDIS_URL")
    REDIS_MAX_CONNECTIONS: int = Field(default=50, env="REDIS_MAX_CONNECTIONS")
    REDIS_CACHE_TTL: int = Field(default=300, env="REDIS_CACHE_TTL")  # 5 minutes default
    
    # JWT Configuration
    JWT_SECRET: str = Field(..., env="JWT_SECRET")  # Required - no default for security
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = Field(default=24, env="JWT_EXPIRATION_HOURS")
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = Field(default=100, env="RATE_LIMIT_REQUESTS")
    RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, env="RATE_LIMIT_WINDOW_SECONDS")
    
    # WebSocket Configuration
    WS_HEARTBEAT_INTERVAL: int = Field(default=30, env="WS_HEARTBEAT_INTERVAL")
    WS_MAX_CONNECTIONS_PER_USER: int = Field(default=5, env="WS_MAX_CONNECTIONS_PER_USER")
    
    # Service URLs (for microservices communication)
    AUTH_SERVICE_URL: Optional[str] = Field(default=None, env="AUTH_SERVICE_URL")
    USER_SERVICE_URL: Optional[str] = Field(default=None, env="USER_SERVICE_URL")
    CHAT_SERVICE_URL: Optional[str] = Field(default=None, env="CHAT_SERVICE_URL")
    NOTIFICATION_SERVICE_URL: Optional[str] = Field(default=None, env="NOTIFICATION_SERVICE_URL")
    
    # Feature Flags
    ENABLE_CACHING: bool = Field(default=True, env="ENABLE_CACHING")
    ENABLE_RATE_LIMITING: bool = Field(default=True, env="ENABLE_RATE_LIMITING")
    ENABLE_METRICS: bool = Field(default=True, env="ENABLE_METRICS")
    ENABLE_DISTRIBUTED_WEBSOCKET: bool = Field(default=True, env="ENABLE_DISTRIBUTED_WEBSOCKET")
    
    # Security - Admin IP Allowlist
    ADMIN_IP_ALLOWLIST: Optional[str] = Field(default=None, env="ADMIN_IP_ALLOWLIST")  # Comma-separated IPs
    
    # Upload Configuration
    MAX_IMAGE_SIZE: int = Field(default=10 * 1024 * 1024, env="MAX_IMAGE_SIZE")  # 10MB
    MAX_DOCUMENT_SIZE: int = Field(default=25 * 1024 * 1024, env="MAX_DOCUMENT_SIZE")  # 25MB
    ALLOWED_IMAGE_TYPES: list = Field(default=["image/jpeg", "image/png", "image/gif", "image/webp"])
    ALLOWED_DOCUMENT_TYPES: list = Field(default=["application/pdf"])
    
    # Pagination Defaults
    DEFAULT_PAGE_SIZE: int = Field(default=20, env="DEFAULT_PAGE_SIZE")
    MAX_PAGE_SIZE: int = Field(default=100, env="MAX_PAGE_SIZE")
    
    # Session Configuration
    SESSION_TIMEOUT_HOURS: int = Field(default=24, env="SESSION_TIMEOUT_HOURS")
    REFRESH_TOKEN_EXPIRY_DAYS: int = Field(default=30, env="REFRESH_TOKEN_EXPIRY_DAYS")
    TOKEN_BLACKLIST_TTL: int = Field(default=86400, env="TOKEN_BLACKLIST_TTL")  # 24 hours
    
    # Cache TTL Configuration (in seconds)
    CACHE_TRENDING_TTL: int = Field(default=900, env="CACHE_TRENDING_TTL")  # 15 minutes
    CACHE_FEED_TTL: int = Field(default=300, env="CACHE_FEED_TTL")  # 5 minutes
    CACHE_USER_TTL: int = Field(default=600, env="CACHE_USER_TTL")  # 10 minutes
    CACHE_SEARCH_TTL: int = Field(default=180, env="CACHE_SEARCH_TTL")  # 3 minutes
    
    # Search - Typesense
    TYPESENSE_HOST: str = Field(default="localhost", env="TYPESENSE_HOST")
    TYPESENSE_PORT: str = Field(default="8108", env="TYPESENSE_PORT")
    TYPESENSE_PROTOCOL: str = Field(default="http", env="TYPESENSE_PROTOCOL")
    TYPESENSE_API_KEY: str = Field(default="gcn_typesense_key_2024", env="TYPESENSE_API_KEY")
    
    # 2FA Configuration
    TWO_FA_SETUP_EXPIRY_SECONDS: int = Field(default=900, env="TWO_FA_SETUP_EXPIRY_SECONDS")  # 15 minutes
    TWO_FA_FAILED_ATTEMPTS_LIMIT: int = Field(default=5, env="TWO_FA_FAILED_ATTEMPTS_LIMIT")
    TWO_FA_FAILED_LOCKOUT_SECONDS: int = Field(default=900, env="TWO_FA_FAILED_LOCKOUT_SECONDS")  # 15 minutes
    
    # AI Service Limits
    MAX_AI_INPUT_LENGTH: int = Field(default=2000, env="MAX_AI_INPUT_LENGTH")
    MAX_DAILY_AI_REQUESTS: int = Field(default=50, env="MAX_DAILY_AI_REQUESTS")
    MAX_MONTHLY_AI_SPEND_CENTS: int = Field(default=500, env="MAX_MONTHLY_AI_SPEND_CENTS")  # $5
    
    # Input Validation
    MIN_PASSWORD_LENGTH: int = Field(default=8, env="MIN_PASSWORD_LENGTH")
    MAX_PASSWORD_LENGTH: int = Field(default=128, env="MAX_PASSWORD_LENGTH")
    MAX_EMAIL_LENGTH: int = Field(default=254, env="MAX_EMAIL_LENGTH")
    MAX_NAME_LENGTH: int = Field(default=100, env="MAX_NAME_LENGTH")
    MAX_BIO_LENGTH: int = Field(default=500, env="MAX_BIO_LENGTH")
    MAX_POST_LENGTH: int = Field(default=5000, env="MAX_POST_LENGTH")
    MAX_COMMENT_LENGTH: int = Field(default=2000, env="MAX_COMMENT_LENGTH")
    MAX_SEARCH_QUERY_LENGTH: int = Field(default=200, env="MAX_SEARCH_QUERY_LENGTH")
    
    # Rate Limiting Auth
    AUTH_RATE_LIMIT_ATTEMPTS: int = Field(default=5, env="AUTH_RATE_LIMIT_ATTEMPTS")
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, env="AUTH_RATE_LIMIT_WINDOW_SECONDS")
    
    # CORS Configuration
    CORS_ORIGINS: str = Field(default="", env="CORS_ORIGINS")  # Comma-separated list
    CORS_ALLOW_CREDENTIALS: bool = Field(default=True, env="CORS_ALLOW_CREDENTIALS")
    
    # Frontend URL for redirects
    FRONTEND_URL: str = Field(default="https://gcn-leaders-1.preview.emergentagent.com", env="FRONTEND_URL")

    # Stripe Configuration
    STRIPE_SECRET_KEY: str = Field(default="", env="STRIPE_SECRET_KEY")
    STRIPE_WEBHOOK_SECRET: str = Field(default="", env="STRIPE_WEBHOOK_SECRET")

    # Email Configuration
    RESEND_API_KEY: str = Field(default="", env="RESEND_API_KEY")

    # AWS S3 Configuration
    AWS_ACCESS_KEY_ID: str = Field(default="", env="AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY: str = Field(default="", env="AWS_SECRET_ACCESS_KEY")
    AWS_S3_BUCKET: str = Field(default="gcn-uploads", env="AWS_S3_BUCKET")

    # AI Configuration
    OPENAI_API_KEY: str = Field(default="", env="OPENAI_API_KEY")
    GOOGLE_AI_API_KEY: str = Field(default="", env="GOOGLE_AI_API_KEY")

    # Google OAuth Configuration
    GOOGLE_OAUTH_CLIENT_ID: str = Field(default="", env="GOOGLE_OAUTH_CLIENT_ID")
    GOOGLE_OAUTH_CLIENT_SECRET: str = Field(default="", env="GOOGLE_OAUTH_CLIENT_SECRET")
    GOOGLE_OAUTH_REDIRECT_URI: str = Field(default="", env="GOOGLE_OAUTH_REDIRECT_URI")
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"  # Allow extra fields from .env


class ServiceRegistry:
    """Service discovery registry (simplified for single-node)"""
    
    def __init__(self):
        self.services = {}
    
    def register(self, name: str, url: str, health_endpoint: str = "/health"):
        self.services[name] = {
            "url": url,
            "health": health_endpoint,
            "status": "unknown"
        }
    
    def get_service(self, name: str) -> Optional[dict]:
        return self.services.get(name)
    
    def get_all_services(self) -> dict:
        return self.services


# Export singleton instance for easy import
settings = ServiceConfig()

@lru_cache()
def get_config() -> ServiceConfig:
    """Get cached configuration instance"""
    return ServiceConfig()


# Global service registry
service_registry = ServiceRegistry()
