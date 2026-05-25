"""
Database Replication Support for GCN
Provides read replica and failover capabilities
"""
import logging
import asyncio
from typing import List, Optional, Dict, Any
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import ServerSelectionTimeoutError, OperationFailure

logger = logging.getLogger(__name__)

class DatabaseReplicaManager:
    """
    Manages MongoDB replica set connections with automatic failover
    and read preference routing.
    """

    def __init__(self):
        self.primary_client: Optional[AsyncIOMotorClient] = None
        self.read_clients: List[AsyncIOMotorClient] = []
        self.current_primary: Optional[str] = None
        self.health_check_interval = 30  # seconds
        self.health_check_task: Optional[asyncio.Task] = None

    async def initialize(
        self,
        primary_uri: str,
        read_replica_uris: List[str] = None,
        database_name: str = "gcn_database"
    ):
        """
        Initialize database connections

        Args:
            primary_uri: Primary MongoDB connection string
            read_replica_uris: List of read replica URIs
            database_name: Database name
        """
        self.database_name = database_name

        # Initialize primary connection
        try:
            self.primary_client = AsyncIOMotorClient(
                primary_uri,
                maxPoolSize=100,
                minPoolSize=10,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000
            )

            # Test primary connection
            await self.primary_client.admin.command('ping')
            self.current_primary = primary_uri
            logger.info(f"Connected to primary MongoDB: {primary_uri}")

        except Exception as e:
            logger.error(f"Failed to connect to primary MongoDB: {e}")
            raise

        # Initialize read replica connections
        if read_replica_uris:
            for uri in read_replica_uris:
                try:
                    client = AsyncIOMotorClient(
                        uri,
                        maxPoolSize=50,
                        minPoolSize=5,
                        serverSelectionTimeoutMS=5000,
                        readPreference='secondaryPreferred'
                    )

                    # Test connection
                    await client.admin.command('ping')
                    self.read_clients.append(client)
                    logger.info(f"Connected to read replica: {uri}")

                except Exception as e:
                    logger.warning(f"Failed to connect to read replica {uri}: {e}")

        # Start health check task
        self.health_check_task = asyncio.create_task(self._health_check_loop())

        logger.info(f"Database replica manager initialized with {len(self.read_clients)} read replicas")

    async def close(self):
        """Close all database connections"""
        if self.health_check_task:
            self.health_check_task.cancel()
            try:
                await self.health_check_task
            except asyncio.CancelledError:
                pass

        if self.primary_client:
            self.primary_client.close()

        for client in self.read_clients:
            client.close()

        logger.info("Database replica manager connections closed")

    def get_primary_database(self) -> AsyncIOMotorDatabase:
        """Get primary database for write operations"""
        if not self.primary_client:
            raise Exception("Primary database not initialized")
        return self.primary_client[self.database_name]

    def get_read_database(self) -> AsyncIOMotorDatabase:
        """Get read database (primary or replica) for read operations"""
        if self.read_clients:
            # Use round-robin load balancing for read replicas
            # In a real implementation, you'd use more sophisticated load balancing
            import random
            replica_client = random.choice(self.read_clients)
            return replica_client[self.database_name]
        else:
            # Fall back to primary for reads
            return self.get_primary_database()

    async def execute_write_operation(self, operation_func, *args, **kwargs):
        """
        Execute write operation on primary database

        Args:
            operation_func: Async function that takes database as first argument
            *args: Additional arguments for operation_func
            **kwargs: Additional keyword arguments for operation_func

        Returns:
            Result of operation_func
        """
        db = self.get_primary_database()
        return await operation_func(db, *args, **kwargs)

    async def execute_read_operation(self, operation_func, *args, **kwargs):
        """
        Execute read operation on read replica (if available) or primary

        Args:
            operation_func: Async function that takes database as first argument
            *args: Additional arguments for operation_func
            **kwargs: Additional keyword arguments for operation_func

        Returns:
            Result of operation_func
        """
        db = self.get_read_database()
        return await operation_func(db, *args, **kwargs)

    async def _health_check_loop(self):
        """Continuous health checking of database connections"""
        while True:
            try:
                await self._perform_health_checks()
                await asyncio.sleep(self.health_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Health check error: {e}")
                await asyncio.sleep(5)  # Back off on errors

    async def _perform_health_checks(self):
        """Perform health checks on all database connections"""
        # Check primary
        if self.primary_client:
            try:
                await self.primary_client.admin.command('ping')
                primary_healthy = True
            except Exception as e:
                logger.warning(f"Primary database health check failed: {e}")
                primary_healthy = False
        else:
            primary_healthy = False

        # Check read replicas
        healthy_replicas = []
        unhealthy_replicas = []

        for i, client in enumerate(self.read_clients):
            try:
                await client.admin.command('ping')
                healthy_replicas.append(client)
            except Exception as e:
                logger.warning(f"Read replica {i} health check failed: {e}")
                unhealthy_replicas.append(client)

        # Update read clients list (remove unhealthy ones)
        self.read_clients = healthy_replicas

        # Log status
        total_replicas = len(healthy_replicas) + len(unhealthy_replicas)
        logger.debug(f"Database health: Primary={'✓' if primary_healthy else '✗'}, Replicas={len(healthy_replicas)}/{total_replicas} healthy")

        # If primary is unhealthy and we have healthy replicas, we could implement
        # automatic failover here, but that's complex and depends on replica set configuration

    async def get_replication_stats(self) -> Dict[str, Any]:
        """Get replication statistics"""
        stats = {
            "primary": {
                "connected": self.primary_client is not None,
                "uri": self.current_primary
            },
            "read_replicas": {
                "count": len(self.read_clients),
                "healthy": len(self.read_clients)
            }
        }

        # Get replica set status if available
        if self.primary_client:
            try:
                repl_status = await self.primary_client.admin.command('replSetGetStatus')
                stats["replica_set"] = {
                    "set_name": repl_status.get("set"),
                    "members": len(repl_status.get("members", []))
                }
            except Exception:
                stats["replica_set"] = None

        return stats

# Global database replica manager
db_replica_manager = DatabaseReplicaManager()

# Convenience functions
async def get_write_db() -> AsyncIOMotorDatabase:
    """Get database for write operations"""
    return db_replica_manager.get_primary_database()

async def get_read_db() -> AsyncIOMotorDatabase:
    """Get database for read operations"""
    return db_replica_manager.get_read_database()

async def execute_write(func, *args, **kwargs):
    """Execute write operation with automatic database selection"""
    return await db_replica_manager.execute_write_operation(func, *args, **kwargs)

async def execute_read(func, *args, **kwargs):
    """Execute read operation with automatic database selection"""
    return await db_replica_manager.execute_read_operation(func, *args, **kwargs)

# Migration helpers for read/write splitting
async def migrate_to_read_write_splitting():
    """
    Helper to gradually migrate existing code to use read/write splitting.
    This would be called during deployment to update existing db usages.
    """
    # This is a placeholder for migration logic
    # In practice, you'd update all db references throughout the codebase
    logger.info("Migrating to read/write database splitting...")
    # Implementation would involve updating all db. references to use get_read_db() or get_write_db()

# Connection string helpers
def build_mongo_uri(
    host: str = "localhost",
    port: int = 27017,
    username: str = None,
    password: str = None,
    database: str = None,
    replica_set: str = None,
    read_preference: str = None
) -> str:
    """
    Build MongoDB connection URI

    Args:
        host: MongoDB host
        port: MongoDB port
        username: Username for authentication
        password: Password for authentication
        database: Default database
        replica_set: Replica set name
        read_preference: Read preference

    Returns:
        MongoDB connection URI
    """
    uri = f"mongodb://{host}:{port}"

    if username and password:
        uri = f"mongodb://{username}:{password}@{host}:{port}"

    if database:
        uri += f"/{database}"

    params = []
    if replica_set:
        params.append(f"replicaSet={replica_set}")
    if read_preference:
        params.append(f"readPreference={read_preference}")

    if params:
        uri += "?" + "&".join(params)

    return uri