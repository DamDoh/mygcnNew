"""
Database configuration and connection management for GCN Backend
"""
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pathlib import Path
from dotenv import load_dotenv
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / '.env')

# Type aliases for better type hints
MongoClient = AsyncIOMotorClient
MongoDatabase = AsyncIOMotorDatabase

# MongoDB connection with optimized pooling and retry settings
mongo_url = os.environ['MONGO_URL']

# Connection pool configuration
# maxPoolSize: Maximum number of connections in the pool
# minPoolSize: Minimum number of connections to maintain
# serverSelectionTimeoutMS: How long to wait for server selection
# connectTimeoutMS: How long to wait for connection to complete
# socketTimeoutMS: How long to wait for socket operations
# retryWrites: Automatically retry failed write operations
# retryReads: Automatically retry failed read operations
client = AsyncIOMotorClient(
    mongo_url,
    maxPoolSize=100,
    minPoolSize=10,
    serverSelectionTimeoutMS=5000,
    connectTimeoutMS=10000,
    socketTimeoutMS=45000,
    retryWrites=True,
    retryReads=True,
    w='majority'  # Write concern for durability
)
db = client[os.environ['DB_NAME']]

# Verify connection on startup
async def verify_connection():
    """Verify database connection is active"""
    try:
        await db.command('ping')
        logger.info("MongoDB connection verified successfully")
        return True
    except Exception as e:
        logger.error(f"MongoDB connection verification failed: {e}")
        return False

async def get_database() -> AsyncIOMotorDatabase:
    """Get the database instance"""
    return db

# JWT Config - Enforce minimum secret length
JWT_SECRET = os.environ.get('JWT_SECRET')
if not JWT_SECRET:
    raise ValueError("JWT_SECRET environment variable is required")
if len(JWT_SECRET) < 32:
    raise ValueError("JWT_SECRET must be at least 32 characters for secure HS256")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 2  # 2 hour access tokens (better UX with security)

# Sector definitions
SECTORS = {
    'A': {'name': 'Arts & Entertainment', 'color': '#6B4C9A', 'shortName': 'Arts'},
    'B': {'name': 'Business & Commerce', 'color': '#2A4B7C', 'shortName': 'Business'},
    'C': {'name': 'Church & Spirituality', 'color': '#B8860B', 'shortName': 'Church'},
    'D': {'name': 'Doctors & Healthcare', 'color': '#2E8B57', 'shortName': 'Healthcare'},
    'E': {'name': 'Education & Academia', 'color': '#B05B3B', 'shortName': 'Education'},
    'F': {'name': 'Family & Social Services', 'color': '#9F5F80', 'shortName': 'Family'},
    'G': {'name': 'Government & Politics', 'color': '#4A5568', 'shortName': 'Government'},
}

# Trust tier thresholds
TRUST_TIERS = {
    'bronze': {'min': 0, 'max': 99},
    'silver': {'min': 100, 'max': 299},
    'gold': {'min': 300, 'max': 499},
    'council': {'min': 500, 'max': float('inf')}
}

# Metric categories for solutions
METRICS = ['spiritual', 'political', 'intellectual', 'economic', 'social']
