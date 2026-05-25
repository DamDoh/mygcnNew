"""
Migration: Add 2FA fields to users collection
Adds two-factor authentication support to GCN platform
"""
import asyncio
from datetime import datetime, timezone
from core.database import db
from core.logging import audit_logger

async def run():
    """Add 2FA fields to existing users collection"""
    
    # Check if migration already applied
    migration_collection = db.migrations
    existing = await migration_collection.find_one({"name": "004_add_2fa_fields"})
    if existing:
        print("Migration 004_add_2fa_fields already applied")
        return
    
    print("Applying migration 004_add_2fa_fields...")
    
    # Add 2FA fields to all existing users (default: disabled)
    result = await db.users.update_many(
        {},  # All users
        {
            "$set": {
                "two_factor_enabled": False,
                "two_factor_secret": None,
                "two_factor_setup_at": None,
                "two_factor_last_used_at": None,
                "two_factor_method": None,
                "backup_codes_generated": False
            }
        }
    )
    
    print(f"Updated {result.modified_count} users with 2FA fields")
    
    # Create index on two_factor_enabled for efficient queries
    try:
        await db.users.create_index("two_factor_enabled")
        print("Created index on two_factor_enabled")
    except Exception as e:
        print(f"Index creation note: {e}")
    
    # Create backup codes collection
    try:
        # Check if collection exists
        collections = await db.list_collection_names()
        if "two_factor_backup_codes" not in collections:
            await db.create_collection("two_factor_backup_codes")
            print("Created two_factor_backup_codes collection")
        
        # Create indexes for backup codes
        await db.two_factor_backup_codes.create_index([("user_id", 1), ("used", 1)])
        await db.two_factor_backup_codes.create_index("expires_at")
        print("Created indexes on two_factor_backup_codes")
    except Exception as e:
        print(f"Backup codes collection setup: {e}")
    
    # Record migration as applied
    await migration_collection.insert_one({
        "name": "004_add_2fa_fields",
        "applied_at": datetime.now(timezone.utc).isoformat(),
        "description": "Add two-factor authentication fields to users"
    })
    
    audit_logger.info(
        "migration_applied",
        migration="004_add_2fa_fields",
        users_updated=result.modified_count
    )
    
    print("Migration 004_add_2fa_fields completed successfully")

if __name__ == "__main__":
    asyncio.run(run())
