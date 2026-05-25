"""
Migration: 001_solutions_schema_enhancements.py
Version: 1.0.0
Date: 2026-04-15
Description: Add enterprise-grade fields to solutions collection for GCN Platform

Changes:
- Add deleted_at for soft delete support
- Add version tracking for edit history
- Add visibility enum
- Add hub_id and mission_id for linking
- Add is_featured and is_pinned flags
- Add published_at timestamp
- Add improved vote_count, comment_count fields
"""

from core.database import db
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

async def upgrade():
    """Apply migration to add enterprise fields to solutions collection"""
    
    solutions = db.solutions
    
    # Define the new fields with defaults
    new_fields = {
        "deleted_at": None,  # Soft delete support
        "version": 1,  # Edit version tracking
        "visibility": "public",  # public, hub_only, private
        "hub_id": None,  # Optional hub linkage
        "mission_id": None,  # Optional mission linkage
        "is_featured": False,  # Admin feature flag
        "is_pinned": False,  # Pin to top flag
        "published_at": None,  # When solution was published
        "vote_count": 0,  # Aggregate vote count (upvotes - downvotes)
        "comment_count": 0,  # Comments count (migrated from embedded array)
        "bookmark_count": 0,  # Bookmark count
        "share_count": 0,  # Share count
        "reaction_count": 0,  # Total reactions
        "attachments": [],  # Attachments array (JSONB)
        "metadata": {},  # Additional metadata
    }
    
    # Apply to all existing documents (only add missing fields)
    result = await solutions.update_many(
        {"visibility": {"$exists": False}},  # Only update docs missing new fields
        {"$set": new_fields}
    )
    
    logger.info(f"Migration 001: Updated {result.modified_count} solution documents")
    
    # Create indexes for new fields
    await solutions.create_index("deleted_at")
    await solutions.create_index("hub_id")
    await solutions.create_index("mission_id")
    await solutions.create_index("is_featured")
    await solutions.create_index("is_pinned")
    await solutions.create_index("visibility")
    await solutions.create_index("published_at")
    await solutions.create_index([("visibility", 1), ("status", 1), ("created_at", -1)])
    await solutions.create_index([("hub_id", 1), ("status", 1)])
    await solutions.create_index([("is_featured", -1), ("created_at", -1)])
    
    logger.info("Migration 001: Indexes created successfully")
    
    return {
        "status": "completed",
        "documents_updated": result.modified_count,
        "indexes_created": 10
    }


async def downgrade():
    """Rollback migration - remove enterprise fields"""
    
    solutions = db.solutions
    
    fields_to_remove = [
        "deleted_at", "version", "visibility", "hub_id", "mission_id",
        "is_featured", "is_pinned", "published_at", "vote_count",
        "comment_count", "bookmark_count", "share_count", "reaction_count",
        "attachments", "metadata"
    ]
    
    update_obj = {f"$unset": {field: "" for field in fields_to_remove}}
    
    result = await solutions.update_many({}, update_obj)
    
    logger.info(f"Migration 001 rollback: Updated {result.modified_count} documents")
    
    # Drop the new indexes
    index_names_to_drop = [
        "deleted_at", "hub_id", "mission_id", "is_featured",
        "is_pinned", "visibility", "published_at"
    ]
    
    for idx_name in index_names_to_drop:
        try:
            await solutions.drop_index(idx_name)
        except:
            pass
    
    # Drop compound indexes
    try:
        await solutions.drop_index("visibility_1_status_1_created_at_-1")
    except:
        pass
    try:
        await solutions.drop_index("hub_id_1_status_1")
    except:
        pass
    try:
        await solutions.drop_index("is_featured_-1_created_at_-1")
    except:
        pass
    
    logger.info("Migration 001 rollback: Completed")
    
    return {"status": "rolled_back", "documents_updated": result.modified_count}


if __name__ == "__main__":
    import asyncio
    asyncio.run(upgrade())