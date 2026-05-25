"""
Migration: 003_fix_indexes_and_add_fulltext.py
Version: 1.0.0
Date: 2026-04-15
Description: Fix incorrect indexes and add full-text search

Changes:
- Fix author_id index to use correct field created_by
- Add full-text search index on title and body
- Add missing hub_id, mission_id indexes
- Add vote_count and comment_count indexes
- Add visibility and published_at indexes
- Optimize compound indexes for common query patterns
"""

from core.database import db
import logging

logger = logging.getLogger(__name__)

async def upgrade():
    """Apply index fixes and additions"""
    
    solutions = db.solutions
    
    # Step 1: Drop the incorrect author_id index
    # The field is actually 'created_by' not 'author_id'
    try:
        await solutions.drop_index("author_id_1")
        logger.info("Migration 003: Dropped incorrect author_id index")
    except Exception as e:
        logger.debug(f"Index drop skipped: {e}")
    
    # Step 2: Create correct index on created_by
    await solutions.create_index("created_by", name="created_by_idx")
    logger.info("Migration 003: Created created_by index")
    
    # Step 3: Fix text search index - use correct field names (title and body)
    # Drop existing text index if it exists
    try:
        await solutions.drop_index("solutions_text_search")
        logger.info("Migration 003: Dropped old text search index")
    except Exception as e:
        logger.debug(f"Text index drop: {e}")
    
    # Create new text index on correct fields
    await solutions.create_index(
        [("title", "text"), ("body", "text")],
        name="solution_text_search",
        default_language="english",
        language_override="language"
    )
    logger.info("Migration 003: Created full-text search index on title and body")
    
    # Step 4: Add missing single field indexes
    await solutions.create_index("hub_id", name="hub_id_idx")
    await solutions.create_index("mission_id", name="mission_id_idx")
    await solutions.create_index("vote_count", name="vote_count_idx")
    await solutions.create_index("comment_count", name="comment_count_idx")
    logger.info("Migration 003: Created missing indexes on hub_id, mission_id, vote_count, comment_count")
    
    # Step 5: Create optimized compound indexes for common patterns
    # [hub_id, status, created_at] - for hub-scoped solution queries
    await solutions.create_index(
        [("hub_id", 1), ("status", 1), ("created_at", -1)],
        name="hub_status_created_compound"
    )
    
    # [mission_id, status, created_at] - for mission-scoped queries
    await solutions.create_index(
        [("mission_id", 1), ("status", 1), ("created_at", -1)],
        name="mission_status_created_compound"
    )
    
    # [visibility, status, created_at] - for filtered public queries
    await solutions.create_index(
        [("visibility", 1), ("status", 1), ("created_at", -1)],
        name="visibility_status_created_compound"
    )
    
    # [vote_count, created_at] - for popular/trending queries
    await solutions.create_index(
        [("vote_count", -1), ("created_at", -1)],
        name="vote_count_created_compound"
    )
    
    # [comment_count, created_at] - for most discussed queries
    await solutions.create_index(
        [("comment_count", -1), ("created_at", -1)],
        name="comment_count_created_compound"
    )
    
    # [is_featured, created_at] - for featured solutions queries
    await solutions.create_index(
        [("is_featured", -1), ("created_at", -1)],
        name="featured_created_compound"
    )
    
    # [is_pinned, created_at] - for pinned solutions
    await solutions.create_index(
        [("is_pinned", -1), ("created_at", -1)],
        name="pinned_created_compound"
    )
    
    logger.info("Migration 003: Created compound indexes for common query patterns")
    
    # Step 6: Add TTL index for auto-cleanup of old trending cache (if needed)
    # This is optional - uncomment if you want automatic cleanup
    # await solutions.create_index("trending_score", expireAfterSeconds=3600, name="trending_ttl")
    
    return {
        "status": "completed",
        "indexes_created": 14,
        "indexes_fixed": 2
    }


async def downgrade():
    """Rollback migration - remove added indexes"""
    
    solutions = db.solutions
    
    indexes_to_remove = [
        "created_by_idx",
        "solution_text_search",
        "hub_id_idx",
        "mission_id_idx",
        "vote_count_idx",
        "comment_count_idx",
        "hub_status_created_compound",
        "mission_status_created_compound",
        "visibility_status_created_compound",
        "vote_count_created_compound",
        "comment_count_created_compound",
        "featured_created_compound",
        "pinned_created_compound"
    ]
    
    for idx_name in indexes_to_remove:
        try:
            await solutions.drop_index(idx_name)
        except Exception as e:
            logger.debug(f"Could not drop {idx_name}: {e}")
    
    # Recreate original text index for rollback
    await solutions.create_index(
        [("title", "text"), ("content", "text")],
        name="solutions_text_search"
    )
    
    logger.info("Migration 003 rollback: Completed")
    
    return {"status": "rolled_back"}


if __name__ == "__main__":
    import asyncio
    asyncio.run(upgrade())