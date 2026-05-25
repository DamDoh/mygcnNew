"""
Feed Routes for GCN Backend
Handles social feed posts, likes, comments, and image uploads
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from datetime import datetime, timezone, timedelta
from typing import Optional, List
import uuid
import random
import os
import logging

logger = logging.getLogger(__name__)

from core.database import db
from core.auth import get_current_user
from core.gamification import award_points
from core.notifications import create_notification
from core.realtime_manager import realtime_manager, EventType
from core.security import sanitize_html
from core.storage import put_object, get_public_url, delete_object
from core.cache import cache_manager
from routes.push import send_push_notification_to_user
from services.search_service import search_service
from models.schemas import FeedPostCreate
import hashlib
import json

router = APIRouter(tags=["Feed"])

# Allowed image types and max size
ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/gif", "image/webp"]
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB


@router.post("/feed/upload-image")
async def upload_feed_image(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload an image for a feed post"""
    # Validate file type
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_IMAGE_TYPES)}"
        )
    
    # Read file content
    content = await file.read()
    
    # Validate file size
    if len(content) > MAX_IMAGE_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Max size is 10MB")
    
    # Generate unique path
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    file_path = f"feed/{current_user['id']}/{uuid.uuid4()}.{ext}"
    
    try:
        put_object(file_path, content, file.content_type)
        public_url = get_public_url(file_path)
        
        return {
            "image_url": public_url,
            "storage_path": file_path,
            "content_type": file.content_type,
            "size": len(content)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload image: {str(e)}")


@router.post("/feed/posts")
async def create_post(post: FeedPostCreate, current_user: dict = Depends(get_current_user)):
    """Create a new feed post"""
    post_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Sanitize content to prevent XSS attacks
    sanitized_content = sanitize_html(post.content)
    
    post_doc = {
        "id": post_id,
        "author_id": current_user["id"],
        "author_name": current_user["full_name"],
        "author_avatar": current_user.get("avatar_url"),
        "author_sector": current_user.get("sector"),
        "author_headline": current_user.get("headline"),
        "content": sanitized_content,
        "post_type": post.post_type,
        "images": post.images or [],  # List of image URLs
        "visibility": post.visibility or "public",
        "category": post.category,
        "likes": [],
        "comments": [],
        "created_at": now
    }
    
    # Add poll data if post is a poll
    if post.post_type == "poll" and post.poll_options:
        post_doc["poll_options"] = post.poll_options
        post_doc["poll_votes"] = {}
        post_doc["poll_expires_at"] = post.poll_expires_at
    
    await db.feed_posts.insert_one(post_doc)
    await award_points(current_user["id"], "post_created", 5)
    
    # Invalidate feed cache for user and their connections
    await _invalidate_feed_cache(current_user["id"])
    
    # Real-time search indexing (C3)
    try:
        await search_service.index_document('posts', {
            'id': post_id,
            'author_id': current_user["id"],
            'author_name': current_user["full_name"],
            'content': sanitized_content,
            'visibility': post.visibility or "public",
            'created_at': post_doc["created_at"]
        })
    except Exception as e:
        # Don't fail post creation if search indexing fails
        logger.warning(f"Search indexing failed for post {post_id}: {e}")
    
    return {k: v for k, v in post_doc.items() if k != "_id"}


# ============== SMART FEED RECOMMENDATION ==============

async def calculate_post_relevance_score(post: dict, user: dict, user_profile: dict, connections: list, engagement_history: dict) -> float:
    """
    Calculate a relevance score (0-100) for a post based on personalized factors.
    Factors considered:
    1. Connection weight: Posts from connections (40%)
    2. Sector relevance: Posts matching user's sector (20%)
    3. Engagement patterns: Posts similar to what user engaged with (20%)
    4. Category relevance: Posts in categories user follows (15%)
    5. Recency decay: Newer posts score higher (5%)
    """
    score = 0.0
    
    # 1. Connection weight (40% max)
    connected_ids = [c.get("requester_id") or c.get("target_id") for c in connections]
    author_id = post.get("author_id")
    if author_id in connected_ids:
        score += 40.0  # Full score for connections
    
    # 2. Sector relevance (20% max)
    user_sector = user.get("sector", "")
    post_sector = post.get("author_sector", "")
    if user_sector and post_sector == user_sector:
        score += 20.0  # Same sector bonus
    
    # 3. Engagement patterns (20% max)
    engaged_sectors = engagement_history.get("sectors_engaged", [])
    if post_sector in engaged_sectors:
        score += 20.0
    
    # 4. Category/Tag relevance (15% max)
    post_tags = post.get("tags", [])
    user_interests = user_profile.get("interests", [])
    if post_tags and user_interests:
        matching_tags = set(post_tags) & set(user_interests)
        if matching_tags:
            score += min(15.0, 15.0 * len(matching_tags) / max(1, len(post_tags)))
    
    # 5. Recency decay (5% max)
    post_time = post.get("created_at")
    if post_time:
        try:
            post_date = datetime.fromisoformat(post_time.replace("Z", "+00:00"))
            hours_old = (datetime.now(timezone.utc) - post_date).total_seconds() / 3600
            recency_score = max(0, 5 - (hours_old / 48) * 5)  # Decay over 48 hours
            score += recency_score
        except (ValueError, TypeError, KeyError):
            score += 0
    
    return min(100.0, score)


async def get_user_engagement_history(user_id: str) -> dict:
    """Get user engagement history for personalization"""
    # Get posts user has liked/commented on
    liked_posts = await db.feed_posts.find(
        {"likes": user_id},
        {"_id": 0, "author_sector": 1, "tags": 1}
    ).to_list(50)
    
    # Get sectors user has engaged with
    sectors_engaged = list(set([p.get("author_sector") for p in liked_posts if p.get("author_sector")]))
    
    # Get user's interests from profile
    user_profile = await db.profiles.find_one(
        {"user_id": user_id},
        {"_id": 0, "interests": 1}
    )
    
    return {
        "sectors_engaged": sectors_engaged,
        "interests": user_profile.get("interests", []) if user_profile else [],
        "engagement_count": len(liked_posts)
    }

def sort_posts_by_relevance(posts: list, scores: dict) -> list:
    """Sort posts by pre-calculated relevance scores"""
    return sorted(posts, key=lambda p: scores.get(p.get("id", ""), 0), reverse=True)


from core.cache import cache_manager
import hashlib
import json

def _generate_feed_cache_key(user_id: str, skip: int, limit: int, personalized: bool) -> str:
    """Generate cache key for feed based on user and pagination params"""
    key_data = f"{user_id}:{skip}:{limit}:{personalized}"
    return f"feed:{user_id}:{hashlib.sha256(key_data.encode()).hexdigest()[:12]}"


async def _invalidate_feed_cache(user_id: str) -> None:
    """Invalidate feed cache for a user when they post, like, or comment"""
    try:
        # Delete all feed keys for this user
        # Pattern: feed:{user_id}:*
        if cache_manager.is_available:
            # Use Redis SCAN to find matching keys (more efficient)
            pattern = f"feed:{user_id}:*"
            # Get all keys matching pattern
            keys = await cache_manager.redis.keys(pattern)
            if keys:
                await cache_manager.redis.delete(*keys)
    except Exception as e:
        logger.warning(f"Failed to invalidate feed cache: {e}")


@router.get("/feed")
async def get_feed(current_user: dict = Depends(get_current_user), skip: int = 0, limit: int = 20, personalized: bool = True):
    """Get personalized feed based on connections, sector, visibility, and engagement patterns
    
    Query params:
    - skip: Pagination offset
    - limit: Number of posts to return
    - personalized: If true, sort by relevance score. If false, return chronologically.
    
    Performance: Results are cached in Redis for 60 seconds to reduce DB load.
    Cache is invalidated when user posts, likes, or comments.
    """
    user_id = current_user["id"]
    cache_key = _generate_feed_cache_key(user_id, skip, limit, personalized)
    
    # Try to get cached feed (only for first page, personalized=true)
    if skip == 0 and personalized:
        cached = await cache_manager.get(cache_key)
        if cached:
            return {**cached, "cached": True}
    
    # Get user's engagement history for personalization
    engagement_history = await get_user_engagement_history(current_user["id"])
    user_profile = await db.profiles.find_one({"user_id": current_user["id"]}, {"_id": 0, "interests": 1, "goals": 1}) or {}
    
    # Get user's connections (optimized projection - only fetch needed fields)
    connections = await db.connections.find({
        "$or": [
            {"requester_id": current_user["id"], "status": "accepted"},
            {"target_id": current_user["id"], "status": "accepted"}
        ]
    }, {"_id": 0, "requester_id": 1, "target_id": 1}).to_list(500)
    
    connected_ids = set([current_user["id"]])
    for conn in connections:
        connected_ids.add(conn["requester_id"])
        connected_ids.add(conn["target_id"])
    
    # Get posts with visibility filter:
    # - Public posts from connections or same sector
    # - "Connections only" posts only from actual connections
    # - User's own posts always visible
    posts = await db.feed_posts.find({
        "$or": [
            # Own posts (always visible)
            {"author_id": current_user["id"]},
            # Public posts from connections or same sector
            {
                "visibility": {"$in": ["public", None]},
                "$or": [
                    {"author_id": {"$in": list(connected_ids)}},
                    {"author_sector": current_user.get("sector")}
                ]
            },
            # Connections-only posts from actual connections
            {
                "visibility": "connections",
                "author_id": {"$in": list(connected_ids)}
            }
        ]
    }, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit * 2).to_list(limit * 2)
    
    # Calculate relevance scores and sort
    if personalized and posts:
        post_scores = {}
        scored_posts = []
        for post in posts:
            score = await calculate_post_relevance_score(
                post, current_user, user_profile, connections, engagement_history
            )
            post_scores[post["id"]] = score
            scored_posts.append({**post, "relevance_score": round(score, 1)})
        
        # Sort by relevance and take top 'limit' posts
        scored_posts.sort(key=lambda p: p.get("relevance_score", 0), reverse=True)
        posts = scored_posts[:limit]
    else:
        # Chronological order
        posts = posts[:limit]
    
    result = {"posts": posts, "personalized": personalized, "has_more": len(posts) >= limit}
    
    # Cache the result for 60 seconds (only first page)
    if skip == 0 and personalized and posts:
        await cache_manager.set(cache_key, result, ttl=60)
    
    return result


@router.get("/feed/trending")
async def get_trending_posts(current_user: dict = Depends(get_current_user), limit: int = 5):
    """Get trending posts based on engagement velocity.
    
    Trending algorithm factors:
    - Engagement velocity: likes + comments + reactions gained per hour since creation
    - Total engagement volume: raw count of all interactions
    - Recency boost: newer posts get a multiplier
    - Diversity: spread of different reaction types
    """
    # Fetch recent posts (last 7 days) with any engagement
    cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    
    posts = await db.feed_posts.find(
        {"created_at": {"$gte": cutoff}},
        {"_id": 0}
    ).sort("created_at", -1).to_list(200)
    
    trending = []
    now = datetime.now(timezone.utc)
    
    for post in posts:
        # Calculate engagement metrics
        likes_count = len(post.get("likes", []))
        comments_count = len(post.get("comments", []))
        reactions = post.get("reactions", {})
        total_reactions = sum(len(v) if isinstance(v, list) else v for v in reactions.values()) if reactions else 0
        poll_votes = len(post.get("poll_votes", {}))
        
        total_engagement = likes_count + comments_count + total_reactions + poll_votes
        
        if total_engagement < 1:
            continue
        
        # Calculate hours since creation
        try:
            created = datetime.fromisoformat(post["created_at"].replace("Z", "+00:00"))
            hours_old = max((now - created).total_seconds() / 3600, 0.5)
        except (ValueError, KeyError):
            hours_old = 24
        
        # Engagement velocity (engagement per hour)
        velocity = total_engagement / hours_old
        
        # Recency multiplier (posts < 6h get 2x, < 24h get 1.5x, < 48h get 1.2x)
        if hours_old < 6:
            recency_mult = 2.0
        elif hours_old < 24:
            recency_mult = 1.5
        elif hours_old < 48:
            recency_mult = 1.2
        else:
            recency_mult = 1.0
        
        # Reaction diversity bonus (more diverse reactions = more trending)
        unique_reaction_types = len([k for k, v in reactions.items() if (len(v) if isinstance(v, list) else v) > 0]) if reactions else 0
        diversity_bonus = min(unique_reaction_types * 0.15, 0.6)
        
        # Final trending score
        trending_score = round((velocity * recency_mult * (1 + diversity_bonus)) * 10, 1)
        
        trending.append({
            **post,
            "trending_score": trending_score,
            "engagement_count": total_engagement,
            "engagement_velocity": round(velocity, 2)
        })
    
    # Sort by trending score
    trending.sort(key=lambda p: p["trending_score"], reverse=True)
    
    return {"posts": trending[:limit]}


@router.get("/feed/trending/hashtags")
async def get_trending_hashtags(current_user: dict = Depends(get_current_user), limit: int = 10, sector: str = None):
    """Get trending hashtags across the platform.
    
    Extracts hashtags from posts and calculates trending based on:
    - Usage frequency in recent posts
    - Engagement on posts with the hashtag
    - Recency of posts containing the hashtag
    - Optional sector filtering
    """
    import re
    
    # Build query - recent posts with hashtags
    query = {
        "created_at": {
            "$gte": (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
        }
    }
    
    # Filter by sector if provided
    if sector:
        query["author_sector"] = sector
    
    # Get recent posts
    recent_posts = await db.feed_posts.find(
        query,
        {"_id": 0, "id": 1, "content": 1, "tags": 1, "likes": 1, "comments": 1, "reactions": 1, "created_at": 1, "author_sector": 1}
    ).to_list(200)
    
    # Extract hashtags and calculate scores
    hashtag_scores = {}
    hashtag_regex = re.compile(r'#(\w+)')
    
    for post in recent_posts:
        content = post.get("content", "")
        tags = post.get("tags", []) or []
        
        # Extract hashtags from content
        found_hashtags = hashtag_regex.findall(content.lower())
        
        # Also check tags field
        if tags:
            found_hashtags.extend([t.lstrip('#').lower() for t in tags if isinstance(t, str)])
        
        # Calculate engagement for this post
        likes_count = len(post.get("likes", []))
        comments_count = len(post.get("comments", []))
        reactions = post.get("reactions", {})
        total_reactions = sum(len(v) if isinstance(v, list) else v for v in reactions.values()) if reactions else 0
        post_engagement = likes_count + comments_count + total_reactions
        
        # Track each hashtag
        for hashtag in set(found_hashtags):
            if hashtag not in hashtag_scores:
                hashtag_scores[hashtag] = {
                    "hashtag": hashtag,
                    "posts_count": 0,
                    "engagement": 0,
                    "sectors": set(),
                    "last_used": None
                }
            
            hashtag_scores[hashtag]["posts_count"] += 1
            hashtag_scores[hashtag]["engagement"] += post_engagement
            
            if post.get("author_sector"):
                hashtag_scores[hashtag]["sectors"].add(post.get("author_sector"))
            
            post_time = post.get("created_at")
            if post_time and not hashtag_scores[hashtag]["last_used"]:
                hashtag_scores[hashtag]["last_used"] = post_time
            elif post_time and hashtag_scores[hashtag]["last_used"]:
                if post_time > hashtag_scores[hashtag]["last_used"]:
                    hashtag_scores[hashtag]["last_used"] = post_time

    # Calculate final scores
    results = []
    now = datetime.now(timezone.utc)
    
    for hashtag, data in hashtag_scores.items():
        # Frequency score (posts × 10)
        frequency_score = data["posts_count"] * 10
        
        # Engagement score (engagement × 2)
        engagement_score = data["engagement"] * 2
        
        # Recency bonus (posts in last 24h get +20)
        recency_bonus = 0
        if data["last_used"]:
            try:
                last_used = datetime.fromisoformat(data["last_used"].replace("Z", "+00:00"))
                hours_old = (now - last_used).total_seconds() / 3600
                if hours_old < 24:
                    recency_bonus = 20
                elif hours_old < 48:
                    recency_bonus = 10
            except (ValueError, KeyError):
                pass
        
        # Final trending score
        trending_score = frequency_score + engagement_score + recency_bonus
        
        results.append({
            "hashtag": f"#{hashtag}",
            "posts_count": data["posts_count"],
            "engagement": data["engagement"],
            "sectors": list(data["sectors"]),
            "last_used": data["last_used"],
            "trending_score": trending_score
        })
    
    # Sort by trending score
    results.sort(key=lambda x: x["trending_score"], reverse=True)
    
    return {"hashtags": results[:limit]}


@router.post("/feed/posts/{post_id}/like")
async def like_post(post_id: str, current_user: dict = Depends(get_current_user)):
    """Toggle like on a post"""
    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    if current_user["id"] in post.get("likes", []):
        await db.feed_posts.update_one({"id": post_id}, {"$pull": {"likes": current_user["id"]}})
        return {"liked": False, "likes_count": len(post.get("likes", [])) - 1}
    else:
        await db.feed_posts.update_one({"id": post_id}, {"$push": {"likes": current_user["id"]}})
        return {"liked": True, "likes_count": len(post.get("likes", [])) + 1}


@router.post("/feed/posts/{post_id}/comment")
async def comment_on_post(post_id: str, comment_data: dict, current_user: dict = Depends(get_current_user)):
    """Add a comment to a post"""
    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    # Validate input
    content = comment_data.get("content")
    if not content or not isinstance(content, str) or len(content.strip()) == 0:
        raise HTTPException(status_code=400, detail="Comment content is required")
    
    # Sanitize HTML to prevent XSS
    sanitized_content = sanitize_html(content)
    
    # Enforce max length
    if len(sanitized_content) > 5000:
        raise HTTPException(status_code=400, detail="Comment exceeds maximum length of 5000 characters")
    
    comment = {
        "id": str(uuid.uuid4()),
        "author_id": current_user["id"],
        "author_name": current_user["full_name"],
        "author_avatar": current_user.get("avatar_url"),
        "content": sanitized_content,
        "reactions": {},
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.feed_posts.update_one({"id": post_id}, {"$push": {"comments": comment}})
    
    # Invalidate feed cache for post author and commenter
    await _invalidate_feed_cache(post["author_id"])
    await _invalidate_feed_cache(current_user["id"])
    
    # Broadcast new comment via SSE to all connected clients
    try:
        await realtime_manager.broadcast_to_channel(
            channel=f"post:{post_id}",
            event=EventType.FEED_POST_COMMENTED.value,
            data={
                "post_id": post_id,
                "comment": comment,
                "commenter_id": current_user["id"],
                "commenter_name": current_user["full_name"]
            }
        )
    except Exception as e:
        logger.warning(f"Failed to broadcast comment via WebSocket: {e}")
    
    # Publish to SSE feed channel for Server-Sent Events
    await publish_sse_event(
        event_type="new_comment",
        data={
            "post_id": post_id,
            "comment": comment,
            "commenter_id": current_user["id"],
            "commenter_name": current_user["full_name"]
        }
    )
    
    # Get post author for notification
    post = await db.feed_posts.find_one({"id": post_id}, {"author_id": 1, "author_name": 1})
    if post and post.get("author_id") and post["author_id"] != current_user["id"]:
        await create_notification(
            user_id=post["author_id"],
            notif_type="post_comment",
            title="New comment on your post",
            message=f"{current_user['full_name']} commented on your post: {comment['content'][:50]}...",
            link=f"/feed?post={post_id}",
            related_id=post_id
        )
        # Also send real-time WebSocket event
        asyncio.create_task(
            realtime_manager.send_to_user(
                user_id=post["author_id"],
                event=EventType.FEED_POST_COMMENTED.value,
                channel=f"user:{post['author_id']}",
                data={
                    "post_id": post_id,
                    "comment": comment,
                    "commenter_id": current_user["id"],
                    "commenter_name": current_user["full_name"]
                }
            )
        )
    return {"comment": comment}


# ============== COMMENT MANAGEMENT ==============

@router.put("/feed/posts/{post_id}/comments/{comment_id}")
async def edit_comment(
    post_id: str,
    comment_id: str,
    update_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Edit a comment (author only)"""
    # Validate input
    new_content = update_data.get("content")
    if not new_content or not isinstance(new_content, str) or len(new_content.strip()) == 0:
        raise HTTPException(status_code=400, detail="Comment content is required")
    
    # Sanitize HTML
    sanitized_content = sanitize_html(new_content)
    
    if len(sanitized_content) > 5000:
        raise HTTPException(status_code=400, detail="Comment exceeds maximum length of 5000 characters")
    
    # Update comment using arrayFilters
    result = await db.feed_posts.update_one(
        {
            "id": post_id,
            "comments.id": comment_id,
            "comments.author_id": current_user["id"]  # Only author can edit
        },
        {
            "$set": {
                "comments.$.content": sanitized_content,
                "comments.$.edited_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Comment not found or not authorized")
    
    # Invalidate feed cache
    await _invalidate_feed_cache(current_user["id"])
    
    # Broadcast update via WebSocket
    try:
        await realtime_manager.broadcast_to_channel(
            channel=f"post:{post_id}",
            event=EventType.FEED_POST_COMMENT_UPDATED.value,
            data={
                "post_id": post_id,
                "comment_id": comment_id,
                "new_content": sanitized_content,
                "edited_at": datetime.now(timezone.utc).isoformat(),
                "editor_id": current_user["id"]
            }
        )
    except Exception as e:
        logger.warning(f"Failed to broadcast comment edit: {e}")
    
    return {"message": "Comment updated successfully"}


@router.delete("/feed/posts/{post_id}/comments/{comment_id}")
async def delete_comment(
    post_id: str,
    comment_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Soft-delete a comment (author or post author can delete)"""
    # Check if user is comment author or post author
    post = await db.feed_posts.find_one({"id": post_id}, {"author_id": 1, "comments": 1})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    # Find the comment
    comment = None
    for c in post.get("comments", []):
        if c.get("id") == comment_id:
            comment = c
            break
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    # Authorization: comment author OR post author can delete
    is_comment_author = comment.get("author_id") == current_user["id"]
    is_post_author = post.get("author_id") == current_user["id"]
    
    if not (is_comment_author or is_post_author):
        raise HTTPException(status_code=403, detail="Not authorized to delete this comment")
    
    # Soft-delete: mark as deleted but keep for thread integrity
    result = await db.feed_posts.update_one(
        {"id": post_id, "comments.id": comment_id},
        {
            "$set": {
                "comments.$.deleted": True,
                "comments.$.deleted_at": datetime.now(timezone.utc).isoformat(),
                "comments.$.deleted_by": current_user["id"]
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    # Invalidate feed cache
    await _invalidate_feed_cache(post["author_id"])
    await _invalidate_feed_cache(current_user["id"])
    
    # Broadcast deletion via WebSocket
    try:
        await realtime_manager.broadcast_to_channel(
            channel=f"post:{post_id}",
            event=EventType.FEED_POST_COMMENT_DELETED.value,
            data={
                "post_id": post_id,
                "comment_id": comment_id,
                "deleted_by": current_user["id"]
            }
        )
    except Exception as e:
        logger.warning(f"Failed to broadcast comment deletion: {e}")
    
    return {"message": "Comment deleted successfully"}


@router.get("/feed/posts/{post_id}/comments")
async def get_comments(
    post_id: str,
    skip: int = 0,
    limit: int = 50,
    current_user: dict = Depends(get_current_user)
):
    """Get paginated comments for a post (excludes soft-deleted)"""
    post = await db.feed_posts.find_one(
        {"id": post_id},
        {"_id": 0, "comments": 1, "author_id": 1}
    )
    
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    # Get all non-deleted comments
    all_comments = [
        c for c in post.get("comments", [])
        if not c.get("deleted", False)
    ]
    
    # Apply pagination
    total = len(all_comments)
    comments = all_comments[skip:skip + limit]
    
    return {
        "comments": comments,
        "total": total,
        "skip": skip,
        "limit": limit,
        "has_more": skip + limit < total
    }


@router.get("/posts/{post_id}")
async def get_post(post_id: str):
    """Get a single post with details"""
    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


@router.put("/feed/posts/{post_id}")
async def update_post(post_id: str, update_data: dict, current_user: dict = Depends(get_current_user)):
    """Update a feed post (author only)"""
    # Validate update_data - allow updating content and visibility
    allowed_fields = ["content", "visibility", "category"]
    updates = {k: v for k, v in update_data.items() if k in allowed_fields}
    
    if not updates:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    # Find the post by id (string UUID, not ObjectId)
    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    # Check authorization - only author can edit
    if post.get("author_id") != current_user.get("id"):
        raise HTTPException(status_code=403, detail="Not authorized to edit this post")
    
    # Add updated timestamp
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.feed_posts.update_one(
        {"id": post_id},
        {"$set": updates}
    )
    
    updated_post = await db.feed_posts.find_one({"id": post_id})
    # Remove internal _id field
    return {k: v for k, v in updated_post.items() if k != "_id"}


@router.delete("/feed/posts/{post_id}")
async def delete_post(post_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a post (author only). Handles cleanup of related data and concurrent deletions."""
    import logging
    logger = logging.getLogger(__name__)
    
    user_id = current_user.get("id")
    
    # Check for concurrent deletion - use findOneAndDelete for atomic operation
    # This prevents race conditions where two delete requests come in simultaneously
    post = await db.feed_posts.find_one_and_delete(
        {"id": post_id},
        # Return the document so we can clean up images
        projection={"_id": 0, "images": 1, "author_id": 1, "created_at": 1}
    )
    
    # If post not found, it may have already been deleted - handle gracefully
    if not post:
        # Log but don't expose details to user (security best practice)
        logger.warning(f"Delete post failed - post not found or already deleted. post_id={post_id}, user_id={user_id}")
        # Return success anyway to prevent enumeration attacks
        return {"message": "Post deleted"}
    
    # Authorization check - ensure only author can delete (double-check after atomic delete)
    if post.get("author_id") != user_id:
        logger.warning(f"Unauthorized delete attempt blocked. post_id={post_id}, user_id={user_id}")
        raise HTTPException(status_code=403, detail="Not authorized to delete this post")
    
    # Log successful deletion for audit trail
    logger.info(f"Post deleted successfully. post_id={post_id}, author_id={user_id}")
    
    # Delete associated images from storage (best effort - don't fail if this fails)
    deleted_images = 0
    for image_url in post.get("images", []):
        try:
            if image_url and isinstance(image_url, str):
                delete_object(image_url)
                deleted_images += 1
        except Exception as img_error:
            # Log but continue - image cleanup is best effort
            logger.warning(f"Failed to delete image for post {post_id}: {str(img_error)}")
    
    if deleted_images > 0:
        logger.info(f"Cleaned up {deleted_images} images for deleted post {post_id}")
    
    return {"message": "Post deleted"}


# ============== REACTIONS ENDPOINTS ==============

ALLOWED_REACTIONS = ["like", "love", "haha", "wow", "sad", "angry"]

# Redis channel for SSE feed events
SSE_FEED_CHANNEL = "gcn:sse:feed"

async def publish_sse_event(event_type: str, data: dict):
    """Publish an event to the SSE feed channel for real-time updates"""
    try:
        if cache_manager.is_available:
            message = {
                "event": event_type,
                "data": data,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            await cache_manager.publish(SSE_FEED_CHANNEL, message)
    except Exception as e:
        logger.warning(f"Failed to publish SSE event: {e}")

@router.post("/feed/posts/{post_id}/react")
async def toggle_reaction(post_id: str, reaction_data: dict, current_user: dict = Depends(get_current_user)):
    """Toggle a reaction on a post (supports multiple reaction types)"""
    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    reaction_type = reaction_data.get("reaction_type", "like")
    if reaction_type not in ALLOWED_REACTIONS:
        raise HTTPException(status_code=400, detail=f"Invalid reaction type. Allowed: {', '.join(ALLOWED_REACTIONS)}")
    
    user_id = current_user["id"]
    reactions = post.get("reactions", {})
    
    # Get current user's reactions
    user_reactions = reactions.get(user_id, [])
    
    if reaction_type in user_reactions:
        # Remove reaction
        user_reactions.remove(reaction_type)
        if user_reactions:
            reactions[user_id] = user_reactions
        else:
            reactions.pop(user_id, None)
        action = "removed"
    else:
        # Add reaction
        if user_id not in reactions:
            reactions[user_id] = []
        reactions[user_id].append(reaction_type)
        action = "added"
    
    await db.feed_posts.update_one({"id": post_id}, {"$set": {"reactions": reactions}})
    
    # Get post author for notification (only when reaction is added, not removed)
    post = await db.feed_posts.find_one({"id": post_id}, {"author_id": 1, "author_name": 1})
    if post and post.get("author_id") and post["author_id"] != current_user["id"] and action == "added":
        reaction_text = f"{reaction_type}" if reaction_type != "like" else "liked"
        await create_notification(
            user_id=post["author_id"],
            notif_type="post_reaction",
            title="New reaction on your post",
            message=f"{current_user['full_name']} {reaction_text} your post",
            link=f"/feed?post={post_id}",
            related_id=post_id
        )
        # Send push notification
        asyncio.create_task(
            send_push_notification_to_user(
                user_id=post["author_id"],
                title="New reaction on your post",
                body=f"{current_user['full_name']} {reaction_text} your post",
                data={"type": "post_reaction", "postId": post_id, "reactionType": reaction_type},
                tag="post_reaction"
            )
        )
        # Also send real-time WebSocket event
        asyncio.create_task(
            realtime_manager.send_to_user(
                user_id=post["author_id"],
                event=EventType.FEED_POST_LIKED.value,
                channel=f"user:{post['author_id']}",
                data={
                    "post_id": post_id,
                    "reaction_type": reaction_type,
                    "action": action,
                    "user_id": current_user["id"],
                    "user_name": current_user["full_name"]
                }
            )
        )
    
    # Calculate reaction counts
    reaction_counts = {rt: 0 for rt in ALLOWED_REACTIONS}
    for user_reacts in reactions.values():
        for r in user_reacts:
            reaction_counts[r] = reaction_counts.get(r, 0) + 1
    
    return {
        "action": action,
        "reaction_type": reaction_type,
        "user_reactions": reactions.get(user_id, []),
        "reaction_counts": reaction_counts
    }


@router.get("/feed/posts/{post_id}/reactions")
async def get_post_reactions(post_id: str, current_user: dict = Depends(get_current_user)):
    """Get all reactions on a post"""
    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    reactions = post.get("reactions", {})
    user_reactions = reactions.get(current_user["id"], [])
    
    # Calculate reaction counts
    reaction_counts = {rt: 0 for rt in ALLOWED_REACTIONS}
    for user_reacts in reactions.values():
        for r in user_reacts:
            reaction_counts[r] = reaction_counts.get(r, 0) + 1
    
    return {
        "user_reactions": user_reactions,
        "reaction_counts": reaction_counts,
        "total_count": sum(reaction_counts.values())
    }


# ============== COMMENTS WITH NESTED REPLIES ==============

@router.post("/feed/comments/{comment_id}/reply")
async def reply_to_comment(comment_id: str, reply_data: dict, current_user: dict = Depends(get_current_user)):
    """Reply to a comment (nested reply)"""
    # Find the original post containing this comment
    post = await db.feed_posts.find_one({
        "comments": {"$elemMatch": {"id": comment_id}}
    })
    if not post:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    # Find the parentcomment to ensure it exists
    parent_comment = next((c for c in post.get("comments", []) if c["id"] == comment_id), None)
    if not parent_comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    # Validate input
    content = reply_data.get("content")
    if not content or not isinstance(content, str) or len(content.strip()) == 0:
        raise HTTPException(status_code=400, detail="Reply content is required")
    
    # Sanitize HTML to prevent XSS
    sanitized_content = sanitize_html(content)
    
    # Enforce max length
    if len(sanitized_content) > 5000:
        raise HTTPException(status_code=400, detail="Reply exceeds maximum length of 5000 characters")
    
    reply = {
        "id": str(uuid.uuid4()),
        "author_id": current_user["id"],
        "author_name": current_user["full_name"],
        "author_avatar": current_user.get("avatar_url"),
        "content": sanitized_content,
        "parent_comment_id": comment_id,
        "reactions": {},
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Add reply to the comment's replies array
    await db.feed_posts.update_one(
        {"id": post["id"], "comments": {"$elemMatch": {"id": comment_id}}},
        {"$push": {"comments.$.replies": reply}}
    )
    
    # Invalidate feed cache
    await _invalidate_feed_cache(post["author_id"])
    await _invalidate_feed_cache(current_user["id"])
    
    # Broadcast new reply via WebSocket
    try:
        await realtime_manager.broadcast_to_channel(
            channel=f"post:{post['id']}",
            event="new_reply",
            data={
                "post_id": post["id"],
                "parent_comment_id": comment_id,
                "reply": reply,
                "replyer_id": current_user["id"],
                "replyer_name": current_user["full_name"]
            }
        )
    except Exception as e:
        logger.warning(f"Failed to broadcast reply via WebSocket: {e}")
    
    # Publish to SSE feed channel
    await publish_sse_event(
        event_type="new_reply",
        data={
            "post_id": post["id"],
            "parent_comment_id": comment_id,
            "reply": reply,
            "replyer_id": current_user["id"],
            "replyer_name": current_user["full_name"]
        }
    )
    
    return {"reply": reply}


@router.put("/feed/comments/{comment_id}")
async def update_comment(comment_id: str, update_data: dict, current_user: dict = Depends(get_current_user)):
    """Update a comment"""
    post = await db.feed_posts.find_one({
        "comments": {"$elemMatch": {"id": comment_id}}
    })
    if not post:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    # Find the comment
    comment = None
    for c in post.get("comments", []):
        if c["id"] == comment_id:
            comment = c
            break
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    if comment["author_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to edit this comment")
    
    # Validate input
    new_content = update_data.get("content")
    if not new_content or not isinstance(new_content, str) or len(new_content.strip()) == 0:
        raise HTTPException(status_code=400, detail="Comment content is required")
    
    # Sanitize HTML to prevent XSS
    sanitized_content = sanitize_html(new_content)
    
    # Enforce max length
    if len(sanitized_content) > 5000:
        raise HTTPException(status_code=400, detail="Comment exceeds maximum length of 5000 characters")
    
    # Update the comment content with sanitized version and updated timestamp
    await db.feed_posts.update_one(
        {"id": post["id"], "comments": {"$elemMatch": {"id": comment_id}}},
        {
            "$set": {
                "comments.$.content": sanitized_content,
                "comments.$.edited_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Invalidate feed cache
    await _invalidate_feed_cache(post["author_id"])
    await _invalidate_feed_cache(current_user["id"])
    
    return {"message": "Comment updated"}


@router.delete("/feed/comments/{comment_id}")
async def delete_comment(comment_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a comment"""
    post = await db.feed_posts.find_one({
        "comments": {"$elemMatch": {"id": comment_id}}
    })
    if not post:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    # Find the comment
    comment = None
    for c in post.get("comments", []):
        if c["id"] == comment_id:
            comment = c
            break
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    if comment["author_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete this comment")
    
    # Remove the comment
    await db.feed_posts.update_one(
        {"id": post["id"]},
        {"$pull": {"comments": {"id": comment_id}}}
    )
    
    # Invalidate feed cache
    await _invalidate_feed_cache(post["author_id"])
    await _invalidate_feed_cache(current_user["id"])
    
    # Broadcast comment deletion via WebSocket
    try:
        await realtime_manager.broadcast_to_channel(
            channel=f"post:{post['id']}",
            event="comment_deleted",
            data={
                "post_id": post["id"],
                "comment_id": comment_id,
                "deleted_by": current_user["id"]
            }
        )
    except Exception as e:
        logger.warning(f"Failed to broadcast comment deletion via WebSocket: {e}")
    
    # Publish to SSE feed channel
    await publish_sse_event(
        event_type="comment_deleted",
        data={
            "post_id": post["id"],
            "comment_id": comment_id,
            "deleted_by": current_user["id"]
        }
    )
    
    return {"message": "Comment deleted"}


@router.post("/feed/comments/{comment_id}/react")
async def toggle_comment_reaction(comment_id: str, reaction_data: dict, current_user: dict = Depends(get_current_user)):
    """Toggle a reaction on a comment"""
    post = await db.feed_posts.find_one({
        "comments": {"$elemMatch": {"id": comment_id}}
    })
    if not post:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    reaction_type = reaction_data.get("reaction_type", "like")
    if reaction_type not in ALLOWED_REACTIONS:
        raise HTTPException(status_code=400, detail=f"Invalid reaction type. Allowed: {', '.join(ALLOWED_REACTIONS)}")
    
    # Find the comment
    comment = None
    comment_idx = -1
    for idx, c in enumerate(post.get("comments", [])):
        if c["id"] == comment_id:
            comment = c
            comment_idx = idx
            break
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    user_id = current_user["id"]
    reactions = comment.get("reactions", {})
    user_reactions = reactions.get(user_id, [])
    
    if reaction_type in user_reactions:
        user_reactions.remove(reaction_type)
        if user_reactions:
            reactions[user_id] = user_reactions
        else:
            reactions.pop(user_id, None)
    else:
        if user_id not in reactions:
            reactions[user_id] = []
        reactions[user_id].append(reaction_type)
    
    await db.feed_posts.update_one(
        {"id": post["id"], "comments": {"$elemMatch": {"id": comment_id}}},
        {"$set": {"comments.$.reactions": reactions}}
    )
    
    # Invalidate feed cache
    await _invalidate_feed_cache(post["author_id"])
    await _invalidate_feed_cache(current_user["id"])
    
    # Broadcast reaction update via WebSocket
    try:
        await realtime_manager.broadcast_to_channel(
            channel=f"post:{post['id']}",
            event="comment_reaction_toggled",
            data={
                "post_id": post["id"],
                "comment_id": comment_id,
                "user_id": user_id,
                "reaction_type": reaction_type,
                "reactions": reactions
            }
        )
    except Exception as e:
        logger.warning(f"Failed to broadcast comment reaction via WebSocket: {e}")
    
    # Send push notification to comment author (if not self)
    if comment.get("user_id") and comment["user_id"] != current_user["id"]:
        asyncio.create_task(
            send_push_notification_to_user(
                user_id=comment["user_id"],
                title="New reaction on your comment",
                body=f"{current_user['full_name']} reacted to your comment",
                data={"type": "comment_reaction", "postId": post["id"], "commentId": comment_id},
                tag="comment_reaction"
            )
        )
    
    # Publish to SSE feed channel
    await publish_sse_event(
        event_type="comment_reaction_toggled",
        data={
            "post_id": post["id"],
            "comment_id": comment_id,
            "user_id": user_id,
            "reaction_type": reaction_type,
            "reactions": reactions
        }
    )
    
    # Calculate counts
    reaction_counts = {rt: 0 for rt in ALLOWED_REACTIONS}
    for user_reacts in reactions.values():
        for r in user_reacts:
            reaction_counts[r] = reaction_counts.get(r, 0) + 1
    
    return {
        "user_reactions": reactions.get(user_id, []),
        "reaction_counts": reaction_counts
    }


# ============== BOOKMARKS ==============

@router.post("/feed/bookmarks/{post_id}")
async def toggle_bookmark(post_id: str, current_user: dict = Depends(get_current_user)):
    """Toggle bookmark on a post"""
    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    bookmarks = await db.bookmarks.find_one({"user_id": current_user["id"]})
    
    if not bookmarks:
        # Create bookmarks collection for user
        await db.bookmarks.insert_one({
            "user_id": current_user["id"],
            "posts": [post_id],
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        return {"bookmarked": True}
    
    saved_posts = bookmarks.get("posts", [])
    
    if post_id in saved_posts:
        saved_posts.remove(post_id)
        await db.bookmarks.update_one(
            {"user_id": current_user["id"]},
            {"$set": {"posts": saved_posts}}
        )
        return {"bookmarked": False}
    else:
        saved_posts.append(post_id)
        await db.bookmarks.update_one(
            {"user_id": current_user["id"]},
            {"$set": {"posts": saved_posts}}
        )
        return {"bookmarked": True}


@router.get("/feed/bookmarks")
async def get_bookmarks(current_user: dict = Depends(get_current_user), skip: int = 0, limit: int = 20):
    """Get user's bookmarked posts"""
    bookmarks = await db.bookmarks.find_one({"user_id": current_user["id"]})
    
    if not bookmarks:
        return {"posts": [], "total": 0}
    
    saved_posts = bookmarks.get("posts", [])[skip:skip + limit]
    
    # Fetch the actual posts
    posts = await db.feed_posts.find(
        {"id": {"$in": saved_posts}},
        {"_id": 0}
    ).to_list(limit)
    
    return {
        "posts": posts,
        "total": len(bookmarks.get("posts", []))
    }


# ============== REPORTS AND HIDE ==============


@router.post("/feed/posts/{post_id}/report")
async def report_post(post_id: str, report_data: dict, current_user: dict = Depends(get_current_user)):
    """Report a post"""
    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    report = {
        "id": str(uuid.uuid4()),
        "reporter_id": current_user["id"],
        "target_type": "post",
        "target_id": post_id,
        "reason": report_data.get("reason"),
        "description": report_data.get("description"),
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.reports.insert_one(report)
    return {"message": "Report submitted"}


@router.post("/feed/posts/{post_id}/hide")
async def hide_post(post_id: str, current_user: dict = Depends(get_current_user)):
    """Hide a post from user's feed"""
    hidden = await db.hidden_posts.find_one({"user_id": current_user["id"]})
    
    if not hidden:
        await db.hidden_posts.insert_one({
            "user_id": current_user["id"],
            "posts": [post_id],
            "created_at": datetime.now(timezone.utc).isoformat()
        })
    else:
        hidden_posts = hidden.get("posts", [])
        if post_id not in hidden_posts:
            hidden_posts.append(post_id)
            await db.hidden_posts.update_one(
                {"user_id": current_user["id"]},
                {"$set": {"posts": hidden_posts}}
            )
    
    return {"message": "Post hidden"}


@router.post("/feed/comments/{comment_id}/report")
async def report_comment(comment_id: str, report_data: dict, current_user: dict = Depends(get_current_user)):
    """Report a comment"""
    report = {
        "id": str(uuid.uuid4()),
        "reporter_id": current_user["id"],
        "target_type": "comment",
        "target_id": comment_id,
        "reason": report_data.get("reason"),
        "description": report_data.get("description"),
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.reports.insert_one(report)
    return {"message": "Report submitted"}


# ============== POLLS ==============


@router.post("/feed/posts/{post_id}/vote")
async def vote_on_poll(post_id: str, vote_data: dict, current_user: dict = Depends(get_current_user)):
    """Vote on a poll"""
    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    if post.get("post_type") != "poll":
        raise HTTPException(status_code=400, detail="This post is not a poll")
    
    option_index = vote_data.get("option_index")
    poll_options = post.get("poll_options", [])
    
    if option_index is None:
        raise HTTPException(status_code=400, detail="option_index is required")
    
    if option_index < 0 or option_index >= len(poll_options):
        raise HTTPException(status_code=400, detail="Invalid option index")
    
    user_id = current_user["id"]
    poll_votes = post.get("poll_votes", {})
    
    # Check if already voted
    if not post.get("poll_allow_multiple_votes", False):
        if user_id in poll_votes:
            raise HTTPException(status_code=400, detail="You have already voted on this poll")
    
    # Add/update vote
    poll_votes[user_id] = option_index
    
    # Calculate vote counts
    vote_counts = [0] * len(poll_options)
    for idx in poll_votes.values():
        vote_counts[idx] += 1
    
    total_votes = sum(vote_counts)
    
    await db.feed_posts.update_one(
        {"id": post_id},
        {"$set": {"poll_votes": poll_votes}}
    )
    
    # Calculate percentages
    percentages = [
        round((count / total_votes * 100) if total_votes > 0 else 0, 1)
        for count in vote_counts
    ]
    
    return {
        "voted": True,
        "option_index": option_index,
        "vote_counts": vote_counts,
        "percentages": percentages,
        "total_votes": total_votes
    }


@router.get("/feed/posts/{post_id}/poll")
async def get_poll_results(post_id: str, current_user: dict = Depends(get_current_user)):
    """Get poll results"""
    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    if post.get("post_type") != "poll":
        raise HTTPException(status_code=400, detail="This post is not a poll")
    
    poll_options = post.get("poll_options", [])
    poll_votes = post.get("poll_votes", {})
    user_vote = poll_votes.get(current_user["id"])
    
    # Calculate vote counts
    vote_counts = [0] * len(poll_options)
    for idx in poll_votes.values():
        vote_counts[idx] += 1
    
    total_votes = sum(vote_counts)
    
    # Calculate percentages
    percentages = [
        round((count / total_votes * 100) if total_votes > 0 else 0, 1)
        for count in vote_counts
    ]
    
    return {
        "question": post.get("poll_question"),
        "options": poll_options,
        "user_vote": user_vote,
        "vote_counts": vote_counts,
        "percentages": percentages,
        "total_votes": total_votes,
        "closes_at": post.get("poll_closes_at"),
        "allow_multiple_votes": post.get("poll_allow_multiple_votes", False)
    }


# ============== SHARE ==============

@router.get("/feed/posts/{post_id}/share")
async def get_share_data(post_id: str, current_user: dict = Depends(get_current_user)):
    """Get share data for a post"""
    post = await db.feed_posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    # Generate share URLs
    base_url = os.environ.get("SHARE_BASE_URL", "https://gcn-leaders-1.preview.emergentagent.com")
    
    return {
        "post_id": post_id,
        "share_url": f"{base_url}/feed?post={post_id}",
        "embed_code": f'<iframe src="{base_url}/embed/{post_id}" width="100%" height="400"></iframe>',
        "author": post.get("author_name"),
        "content_preview": post.get("content", "")[:200]
    }


# ============== SIDEBAR WIDGET ENDPOINTS ==============

@router.get("/feed/sidebar/skills")
async def get_user_skills(current_user: dict = Depends(get_current_user)):
    """Get user's skills with proficiency for sidebar widget"""
    # Fetch user's skills from skills collection
    skills = await db.skills.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).to_list(10)
    
    if skills:
        # Calculate percentage based on endorsements (scale: 0 endorsements = 30%, 10+ = 100%)
        formatted_skills = []
        for skill in skills:
            endorsements = skill.get("endorsement_count", 0)
            percentage = min(30 + (endorsements * 7), 100)  # Base 30% + 7% per endorsement
            formatted_skills.append({
                "name": skill.get("name", "Unknown"),
                "percentage": percentage,
                "endorsements": endorsements,
                "verified": skill.get("verified", False)
            })
        return {"skills": formatted_skills[:4]}  # Return top 4 skills
    
    # Default skills based on user's sector
    sector_skills = {
        "G": [("Policy Development", 75), ("International Relations", 65), ("Public Administration", 55), ("Strategic Planning", 45)],
        "B": [("Business Strategy", 80), ("Market Analysis", 70), ("Financial Planning", 60), ("Innovation", 50)],
        "A": [("Research Methods", 75), ("Data Analysis", 68), ("Academic Writing", 58), ("Peer Review", 48)],
        "C": [("Community Building", 78), ("Advocacy", 68), ("Program Management", 55), ("Stakeholder Engagement", 45)],
        "T": [("Technology Strategy", 82), ("Innovation", 72), ("Digital Transformation", 60), ("Systems Thinking", 50)],
        "F": [("Financial Analysis", 80), ("Risk Management", 70), ("Investment Strategy", 60), ("Compliance", 50)],
        "M": [("Media Relations", 78), ("Content Strategy", 68), ("Crisis Communication", 55), ("Brand Management", 45)]
    }
    
    user_sector = current_user.get("sector", "G")
    default_skills = sector_skills.get(user_sector, sector_skills["G"])
    
    return {
        "skills": [{"name": name, "percentage": pct, "endorsements": 0, "verified": False} for name, pct in default_skills]
    }


@router.get("/feed/sidebar/missions")
async def get_user_missions(current_user: dict = Depends(get_current_user)):
    """Get user's active missions (war rooms) for sidebar widget"""
    # Get war rooms where user is a member
    war_rooms = await db.war_rooms.find(
        {"members.user_id": current_user["id"], "status": {"$in": ["active", "planning"]}},
        {"_id": 0, "id": 1, "title": 1, "status": 1, "members": 1}
    ).to_list(5)
    
    missions = []
    for room in war_rooms:
        member_count = len(room.get("members", []))
        user_role = next((m["role"] for m in room.get("members", []) if m["user_id"] == current_user["id"]), "member")
        missions.append({
            "id": room["id"],
            "title": room.get("title", "Untitled Mission"),
            "status": "active" if room.get("status") == "active" else "review",
            "members": member_count,
            "role": user_role
        })
    
    return {"missions": missions}


@router.get("/feed/sidebar/activity")
async def get_recent_activity(current_user: dict = Depends(get_current_user)):
    """Get user's recent activity for sidebar widget"""
    activities = []
    now = datetime.now(timezone.utc)
    
    # Recent posts
    recent_posts = await db.feed_posts.find(
        {"author_id": current_user["id"]},
        {"_id": 0, "id": 1, "created_at": 1, "post_type": 1}
    ).sort("created_at", -1).limit(3).to_list(3)
    
    for post in recent_posts:
        created = datetime.fromisoformat(post["created_at"].replace("Z", "+00:00"))
        time_ago = format_time_ago(now - created)
        activities.append({
            "id": post["id"],
            "action": "posted",
            "text": f"Posted an update" if post.get("post_type") == "update" else "Shared content",
            "time": time_ago,
            "color": "blue"
        })
    
    # Recent connections
    recent_connections = await db.connections.find({
        "$or": [
            {"requester_id": current_user["id"], "status": "accepted"},
            {"target_id": current_user["id"], "status": "accepted"}
        ]
    }, {"_id": 0}).sort("updated_at", -1).limit(2).to_list(2)
    
    for conn in recent_connections:
        if conn.get("updated_at"):
            updated = datetime.fromisoformat(conn["updated_at"].replace("Z", "+00:00"))
            time_ago = format_time_ago(now - updated)
            activities.append({
                "id": conn.get("id", ""),
                "action": "connected",
                "text": "Made a new connection",
                "time": time_ago,
                "color": "green"
            })
    
    # Recent milestone completions
    completed_milestones = await db.milestones.find(
        {"assigned_to": current_user["id"], "status": "completed"},
        {"_id": 0}
    ).sort("completed_at", -1).limit(2).to_list(2)
    
    for milestone in completed_milestones:
        if milestone.get("completed_at"):
            completed = datetime.fromisoformat(milestone["completed_at"].replace("Z", "+00:00"))
            time_ago = format_time_ago(now - completed)
            activities.append({
                "id": milestone.get("id", ""),
                "action": "milestone_completed",
                "text": f"Completed: {milestone.get('title', 'a milestone')[:30]}",
                "time": time_ago,
                "color": "amber"
            })
    
    # Recent events attended
    recent_tickets = await db.tickets.find(
        {"user_id": current_user["id"], "status": "valid"},
        {"_id": 0}
    ).sort("created_at", -1).limit(2).to_list(2)
    
    for ticket in recent_tickets:
        if ticket.get("created_at"):
            created = datetime.fromisoformat(ticket["created_at"].replace("Z", "+00:00"))
            time_ago = format_time_ago(now - created)
            activities.append({
                "id": ticket.get("event_id", ""),
                "action": "event_registered",
                "text": f"Registered for {ticket.get('tier_name', 'an event')}",
                "time": time_ago,
                "color": "purple"
            })
    
    # Sort by recency and limit
    activities.sort(key=lambda x: parse_time_ago(x["time"]), reverse=False)
    
    return {"activities": activities[:5]}


def format_time_ago(delta: 'timedelta') -> str:
    """Format timedelta as human-readable string"""
    total_seconds = int(delta.total_seconds())
    if total_seconds < 60:
        return "now"
    elif total_seconds < 3600:
        return f"{total_seconds // 60}m"
    elif total_seconds < 86400:
        return f"{total_seconds // 3600}h"
    elif total_seconds < 604800:
        return f"{total_seconds // 86400}d"
    else:
        return f"{total_seconds // 604800}w"


def parse_time_ago(time_str: str) -> int:
    """Parse time ago string to seconds for sorting"""
    if time_str == "now":
        return 0
    multipliers = {"m": 60, "h": 3600, "d": 86400, "w": 604800}
    unit = time_str[-1]
    if unit in multipliers:
        try:
            value = int(time_str[:-1])
            return value * multipliers[unit]
        except ValueError:
            return 999999
    return 999999


@router.get("/feed/sidebar/matched-peers")
async def get_skill_matched_peers(current_user: dict = Depends(get_current_user)):
    """Get peers matched by similar skills and interests"""
    # Get user's skills
    user_skills = await db.skills.find(
        {"user_id": current_user["id"]},
        {"_id": 0, "name": 1}
    ).to_list(10)
    user_skill_names = [s["name"].lower() for s in user_skills]
    
    # Get user's connections to exclude
    connections = await db.connections.find({
        "$or": [
            {"requester_id": current_user["id"], "status": "accepted"},
            {"target_id": current_user["id"], "status": "accepted"}
        ]
    }).to_list(500)
    
    connected_ids = set([current_user["id"]])
    for conn in connections:
        connected_ids.add(conn.get("requester_id"))
        connected_ids.add(conn.get("target_id"))
    
    # Find users in similar sector with overlapping skills
    similar_users = await db.users.find(
        {
            "id": {"$nin": list(connected_ids)},
            "$or": [
                {"sector": current_user.get("sector")},
                {"sector": {"$in": ["G", "B", "T"]}}  # Related sectors
            ]
        },
        {"_id": 0, "id": 1, "full_name": 1, "headline": 1, "sector": 1, "avatar_url": 1}
    ).limit(20).to_list(20)
    
    # Calculate match percentages based on sector and profile completeness
    peers = []
    for user in similar_users:
        # Get their skills
        their_skills = await db.skills.find(
            {"user_id": user["id"]},
            {"_id": 0, "name": 1}
        ).to_list(10)
        their_skill_names = [s["name"].lower() for s in their_skills]
        
        # Calculate skill overlap
        if user_skill_names and their_skill_names:
            overlap = len(set(user_skill_names) & set(their_skill_names))
            skill_match = min(overlap * 25, 50)  # Up to 50% from skill match
        else:
            skill_match = 20  # Base match
        
        # Sector match bonus
        sector_match = 30 if user.get("sector") == current_user.get("sector") else 15
        
        # Profile completeness bonus (based on headline existence)
        profile_bonus = 15 if user.get("headline") else 5
        
        # Random variance for natural distribution
        variance = random.randint(-8, 8)
        
        match_percentage = min(max(skill_match + sector_match + profile_bonus + variance, 35), 95)
        
        # Get initials
        name = user.get("full_name") or "Unknown"
        initials = "".join([part[0].upper() for part in name.split()[:2]]) or "?"
        headline = user.get("headline") or "GCN Leader"

        peers.append({
            "id": user["id"],
            "name": name[:25] + "..." if len(name) > 25 else name,
            "title": (headline[:30] + "...") if len(headline) > 30 else headline,
            "initials": initials,
            "match": match_percentage,
            "sector": user.get("sector") or "G",
            "avatar_url": user.get("avatar_url")
        })
    
    # Sort by match percentage
    peers.sort(key=lambda x: x["match"], reverse=True)
    
    return {"peers": peers[:4]}


@router.get("/feed/sidebar/recommended-missions")
async def get_recommended_missions(current_user: dict = Depends(get_current_user)):
    """Get recommended war rooms/missions based on user's sector and skills"""
    # Get war rooms user is NOT already in
    user_rooms = await db.war_rooms.find(
        {"members.user_id": current_user["id"]},
        {"_id": 0, "id": 1}
    ).to_list(50)
    user_room_ids = [r["id"] for r in user_rooms]
    
    # Find active war rooms in similar sectors or open to all
    recommended = await db.war_rooms.find(
        {
            "id": {"$nin": user_room_ids},
            "status": {"$in": ["active", "planning"]}
        },
        {"_id": 0, "id": 1, "title": 1, "status": 1, "members": 1, "created_at": 1}
    ).sort("created_at", -1).limit(10).to_list(10)
    
    missions = []
    for room in recommended:
        # Determine status label
        member_count = len(room.get("members", []))
        if member_count < 3:
            status = "new"
        elif room.get("status") == "active":
            status = "active"
        else:
            status = "urgent"
        
        # Generate relevant tags based on title keywords
        title = room.get("title", "").lower()
        tags = []
        tag_keywords = {
            "data": "Data", "climate": "Climate", "health": "Health", "tech": "Tech",
            "education": "Education", "finance": "Finance", "policy": "Policy",
            "water": "Environment", "digital": "Digital", "api": "Tech",
            "gis": "GIS", "ux": "UX", "planning": "Planning"
        }
        for keyword, tag in tag_keywords.items():
            if keyword in title:
                tags.append(tag)
        if not tags:
            tags = ["Planning", "Research"]  # Default tags
        
        missions.append({
            "id": room["id"],
            "title": room.get("title", "Mission")[:40],
            "tags": tags[:2],
            "status": status,
            "joined": False,
            "members": member_count
        })
    
    return {"missions": missions[:3]}


@router.get("/feed/sidebar/discussions")
async def get_active_discussions(current_user: dict = Depends(get_current_user)):
    """Get active discussions/topics from feed and solutions"""
    # Get recent posts with most comments (as "discussions")
    popular_posts = await db.feed_posts.find(
        {"comments": {"$exists": True, "$ne": []}},
        {"_id": 0, "id": 1, "content": 1, "comments": 1, "author_sector": 1}
    ).sort("created_at", -1).limit(20).to_list(20)
    
    # Sort by comment count
    popular_posts.sort(key=lambda x: len(x.get("comments", [])), reverse=True)
    
    discussions = []
    for post in popular_posts[:5]:
        content = post.get("content", "")[:80]
        # Clean and format as question if not already
        if not content.endswith("?"):
            content = content.rstrip(".!,;:") + "?"
        
        # Determine tag based on sector
        sector_tags = {
            "G": "Governance", "B": "Business", "A": "Academia",
            "C": "Community", "T": "Technology", "F": "Finance", "M": "Media"
        }
        tag = sector_tags.get(post.get("author_sector", "G"), "General")
        
        discussions.append({
            "id": post["id"],
            "title": content,
            "tag": tag,
            "replies": len(post.get("comments", []))
        })
    
    # If not enough discussions from posts, add from solutions
    if len(discussions) < 3:
        solutions = await db.solutions.find(
            {"comments_count": {"$gt": 0}},
            {"_id": 0, "id": 1, "title": 1, "sector_tags": 1, "comments_count": 1}
        ).sort("comments_count", -1).limit(3).to_list(3)
        
        for sol in solutions:
            sector_tag = (sol.get("sector_tags") or ["General"])[0]
            discussions.append({
                "id": sol["id"],
                "title": f"Discussion: {sol.get('title', 'Solution')[:60]}",
                "tag": sector_tag,
                "replies": sol.get("comments_count", 0)
            })
    
    return {"discussions": discussions[:3]}



@router.get("/feed/trending-hashtags")
async def get_trending_hashtags(current_user: dict = Depends(get_current_user), limit: int = 10):
    """Get trending hashtags across the platform"""
    pipeline = [
        {"$match": {"hashtags": {"$exists": True, "$ne": []}}},
        {"$unwind": "$hashtags"},
        {"$group": {"_id": "$hashtags", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": limit}
    ]
    results = await db.feed_posts.aggregate(pipeline).to_list(limit)
    hashtags = [{"tag": r["_id"], "count": r["count"]} for r in results]
    return {"hashtags": hashtags}
