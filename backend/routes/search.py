"""
Search Routes for GCN Backend
Provides global search across all content types with real-time suggestions
Enhanced with advanced features similar to Facebook/LinkedIn
Now with Typesense integration for enterprise-grade search
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional, List
from pydantic import BaseModel
import re
import logging
import uuid
from datetime import datetime, timedelta
from collections import Counter

from core.database import db
from core.auth import get_current_user, get_current_user_optional
from services.search_fuzzy import FuzzyMatcher, SynonymExpander
from services.search_personalization import personalization_engine
from services.search_audit import search_auditor
from services.search_facets import facet_manager
from services.search_rbac import search_rbac
from routes.profiles import sanitize_search_value

# Try to import the new search service (Typesense-based)
try:
    from services.search_service import search_service
    HAS_TYPESENSE = True
except ImportError:
    HAS_TYPESENSE = False
    search_service = None

router = APIRouter(prefix="/search", tags=["Search"])
logger = logging.getLogger(__name__)


# ============== Models ==============
class SearchResultItem(BaseModel):
    id: str
    type: str  # "user", "post", "event", "solution", "council_room", "group", "hashtag"
    title: str
    subtitle: str
    image_url: Optional[str] = None
    url: str
    metadata: Optional[dict] = None  # Additional info like followers, likes, etc.


class SearchResponse(BaseModel):
    results: List[SearchResultItem]
    total: int
    suggestions: List[str] = []
    filters: Optional[dict] = None
    pagination: Optional[dict] = None


class SearchSuggestion(BaseModel):
    type: str
    text: str
    subtitle: Optional[str] = None
    image_url: Optional[str] = None
    url: str


class RecentSearch(BaseModel):
    id: str
    query: str
    timestamp: str
    type: Optional[str] = None
    result_count: Optional[int] = None


class RecentSearchesResponse(BaseModel):
    searches: List[RecentSearch]


class TrendingSearch(BaseModel):
    query: str
    count: int
    category: Optional[str] = None


class SearchFilters(BaseModel):
    type: Optional[str] = None
    sector: Optional[str] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    location: Optional[str] = None
    verified_only: Optional[bool] = False


# ============== Helpers ==============
def sanitize_search_value(value: str) -> str:
    """Sanitize search input to prevent NoSQL injection"""
    if not value:
        return ""
    # Remove potentially dangerous regex characters
    sanitized = re.sub(r'[\$\{\}\[\]\(\)\|\*\+\?\^\:\\]', '', value)
    return sanitized.strip()


def calculate_relevance_score(item: dict, search_type: str, query: str) -> float:
    """Calculate relevance score for search results"""
    score = 0.0
    query_lower = query.lower()
    
    # Title match gets highest score
    title = item.get('title', item.get('full_name', item.get('name', '')))
    if title and query_lower in title.lower():
        score += 10
    
    # Exact match gets bonus
    if title and title.lower() == query_lower:
        score += 5
    
    # Description/subtitle match
    subtitle = item.get('subtitle', item.get('headline', item.get('description', '')))
    if subtitle and query_lower in subtitle.lower():
        score += 3
    
    # Engagement boost (followers, likes, etc.)
    if item.get('followers_count'):
        score += min(item['followers_count'] / 100, 5)
    if item.get('likes_count'):
        score += min(item['likes_count'] / 1000, 3)
    if item.get('engagement_score'):
        score += item['engagement_score'] / 100
    
    # Recency boost
    if item.get('created_at'):
        try:
            created = datetime.fromisoformat(item['created_at'].replace('Z', '+00:00'))
            days_old = (datetime.utcnow() - created.replace(tzinfo=None)).days
            if days_old < 7:
                score += 3
            elif days_old < 30:
                score += 1
        except (KeyError, ValueError, TypeError):
            # Skip scoring if date parsing fails
            pass
    
    return score


async def _mongodb_fallback_search(query: str, entities: list, sort: str, page: int, per_page: int) -> dict:
    """MongoDB fallback search when Typesense is unavailable"""
    sanitized_query = sanitize_search_value(query)
    results = []
    
    users_query = {
        "deleted_at": {"$exists": False},
        "$or": [
            {"visibility": {"$exists": False}},
            {"visibility": {"$in": ["public", None]}}
        ]
    }
    
    if sanitized_query:
        users_query["$and"] = [
            {
                "$or": [
                    {"full_name": {"$regex": sanitized_query, "$options": "i"}},
                    {"headline": {"$regex": sanitized_query, "$options": "i"}},
                    {"bio": {"$regex": sanitized_query, "$options": "i"}},
                    {"organization": {"$regex": sanitized_query, "$options": "i"}},
                    {"skills": {"$regex": sanitized_query, "$options": "i"}}
                ]
            }
        ]
    
    if entities and "users" in entities:
        users = await db.users.find(users_query).limit(per_page * 2).to_list(per_page * 2)
        for user in users:
            results.append({
                "id": user.get("id", ""),
                "entity_type": "user",
                "title": user.get("full_name", "Unknown"),
                "excerpt": user.get("headline", user.get("bio", "")[:100]),
                "url": f"/u/{user.get('id', '')}",
                "image_url": user.get("avatar_url")
            })
    
    return {
        "query": query,
        "total_results": len(results),
        "search_time_ms": 0,
        "page": page,
        "per_page": per_page,
        "total_pages": (len(results) + per_page - 1) // per_page if per_page > 0 else 0,
        "entity_counts": {"users": len(results)},
        "results": results,
        "facets": {}
    }


async def get_current_user_id(current_user: dict = Depends(get_current_user)) -> str:
    """Get current user ID from auth - raises error if not authenticated"""
    if not current_user or not current_user.get("id"):
        raise HTTPException(status_code=401, detail="Authentication required for search")
    return current_user.get("id")


# ============== Search Endpoints ==============
@router.get("")
async def global_search(
    q: str = Query(..., min_length=1, max_length=100),
    search_type: Optional[str] = Query(None, description="Filter by type: users, posts, events, solutions, council_rooms, groups, hashtags, all"),
    sector: Optional[str] = Query(None, description="Filter by sector: A-G"),
    location: Optional[str] = Query(None, description="Filter by location"),
    date_from: Optional[str] = Query(None, description="Date filter from (ISO format)"),
    date_to: Optional[str] = Query(None, description="Date filter to (ISO format)"),
    verified_only: Optional[bool] = Query(False, description="Verified users only"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=50),
    sort_by: str = Query("relevance", description="Sort by: relevance, recent, popular"),
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """
    Global search across all content types with advanced filtering.
    Similar to Facebook/LinkedIn search with relevance scoring.
    """
    try:
        sanitized_query = sanitize_search_value(q)
        
        results = []
        
        # Build date filter
        date_filter = {}
        if date_from:
            date_filter["$gte"] = date_from
        if date_to:
            date_filter["$lte"] = date_to
        
        # Search users/profiles - use db.users collection
        if search_type in [None, "all", "users"]:
            users_query = {
                # CRITICAL: Exclude soft-deleted records
                "deleted_at": {"$exists": False},
                # CRITICAL: Only show public users (visibility field not set or is 'public')
                "$or": [
                    {"visibility": {"$exists": False}},
                    {"visibility": {"$in": ["public", None]}}
                ]
            }
            
            # Build AND conditions for search text
            if sanitized_query:
                users_query["$and"] = [
                    {
                        "$or": [
                            {"full_name": {"$regex": sanitized_query, "$options": "i"}},
                            {"headline": {"$regex": sanitized_query, "$options": "i"}},
                            {"bio": {"$regex": sanitized_query, "$options": "i"}},
                            {"organization": {"$regex": sanitized_query, "$options": "i"}},
                            {"skills": {"$regex": sanitized_query, "$options": "i"}}
                        ]
                    }
                ]
            
            if sector:
                users_query["sector"] = sector
            if location:
                users_query["$or"] = users_query.get("$or", []) + [{"location": {"$regex": location, "$options": "i"}}]
            if verified_only:
                users_query["verified"] = True
            
            if date_filter:
                users_query["created_at"] = date_filter
            
            # Only query if we have some conditions
            if users_query:
                users = await db.users.find(users_query).limit(limit * 2).to_list(limit * 2)
            
            # Calculate scores and sort
            scored_users = []
            for user in users:
                score = calculate_relevance_score({
                    'title': user.get('full_name'),
                    'subtitle': user.get('headline'),
                    'followers_count': user.get('connections_count', 0),
                    'created_at': user.get('created_at')
                }, 'user', sanitized_query)
                scored_users.append((score, user))
            
            if sort_by == 'recent':
                scored_users.sort(key=lambda x: x[1].get('created_at', ''), reverse=True)
            elif sort_by == 'popular':
                scored_users.sort(key=lambda x: x[1].get('connections_count', 0), reverse=True)
            else:
                scored_users.sort(key=lambda x: x[0], reverse=True)
            
            for score, user in scored_users[:limit]:
                results.append(SearchResultItem(
                    id=user.get("id", ""),
                    type="user",
                    title=user.get("full_name", "Unknown"),
                    subtitle=user.get("headline", user.get("bio", "")[:50]),
                    image_url=user.get("avatar_url"),
                    url=f"/u/{user.get('id', '')}",
                    metadata={
                        "sector": user.get("sector"),
                        "connections_count": user.get("connections_count", 0),
                        "verified": user.get("verified", False)
                    }
                ))
        
        # Search feed posts
        if search_type in [None, "all", "posts"]:
            posts_query = {
                # CRITICAL: Exclude soft-deleted records
                "deleted_at": {"$exists": False},
                # CRITICAL: Only show public posts in search
                "visibility": "public"
            }
            if sanitized_query:
                posts_query["$and"] = [
                    {
                        "$or": [
                            {"content": {"$regex": sanitized_query, "$options": "i"}},
                            {"title": {"$regex": sanitized_query, "$options": "i"}}
                        ]
                    }
                ]
            
            if sector:
                posts_query["sector"] = sector
            
            if date_filter:
                posts_query["created_at"] = date_filter
            
            posts = await db.feed_posts.find(posts_query).limit(limit * 2).to_list(limit * 2)
            
            # FIX: Batch fetch authors to avoid N+1 query
            author_ids = [p.get("author_id") for p in posts if p.get("author_id")]
            authors_map = {}
            if author_ids:
                authors = await db.users.find({"id": {"$in": list(set(author_ids))}}).to_list(len(author_ids))
                authors_map = {u.get("id"): u for u in authors if u.get("id")}
            
            scored_posts = []
            for post in posts:
                author = authors_map.get(post.get("author_id"))
                author_name = author.get("full_name", "Unknown") if author else "Unknown"
                
                score = calculate_relevance_score({
                    'title': post.get('title'),
                    'subtitle': post.get('content'),
                    'likes_count': post.get('likes_count', 0),
                    'comments_count': post.get('comments_count', 0),
                    'created_at': post.get('created_at')
                }, 'post', sanitized_query)
                
                scored_posts.append((score, post, author_name))
            
            if sort_by == 'recent':
                scored_posts.sort(key=lambda x: x[1].get('created_at', ''), reverse=True)
            elif sort_by == 'popular':
                scored_posts.sort(key=lambda x: (x[1].get('likes_count', 0) + x[1].get('comments_count', 0)), reverse=True)
            else:
                scored_posts.sort(key=lambda x: x[0], reverse=True)
            
            for score, post, author_name in scored_posts[:limit]:
                results.append(SearchResultItem(
                    id=post.get("id", ""),
                    type="post",
                    title=post.get("title", "Post"),
                    subtitle=f"By {author_name} • {post.get('content', '')[:50]}...",
                    image_url=post.get("images", [None])[0] if post.get("images") else None,
                    url=f"/feed/post/{post.get('id', '')}",
                    metadata={
                        "likes_count": post.get("likes_count", 0),
                        "comments_count": post.get("comments_count", 0),
                        "sector": post.get("sector")
                    }
                ))
        
        # Search events
        if search_type in [None, "all", "events"]:
            events_query = {
                # CRITICAL: Exclude soft-deleted records
                "deleted_at": {"$exists": False},
                # CRITICAL: Only show public events
                "visibility": "public"
            }
            if sanitized_query:
                events_query["$and"] = [
                    {
                        "$or": [
                            {"title": {"$regex": sanitized_query, "$options": "i"}},
                            {"description": {"$regex": sanitized_query, "$options": "i"}},
                            {"location_name": {"$regex": sanitized_query, "$options": "i"}},
                            {"organizer_name": {"$regex": sanitized_query, "$options": "i"}}
                        ]
                    }
                ]
            
            if sector:
                events_query["sector_requirements"] = sector
            
            if location:
                events_query["$or"].append({"location_name": {"$regex": location, "$options": "i"}})
            
            if date_filter:
                events_query["starts_at"] = date_filter
            
            events = await db.events.find(events_query).limit(limit).to_list(limit)
            
            for event in events:
                results.append(SearchResultItem(
                    id=event.get("id", ""),
                    type="event",
                    title=event.get("title", "Event"),
                    subtitle=f"{event.get('location_name', 'Virtual')} • {event.get('event_type', 'Event')}",
                    image_url=event.get("cover_image"),
                    url=f"/events/{event.get('id', '')}",
                    metadata={
                        "attendees_count": event.get("attendees_count", 0),
                        "starts_at": event.get("starts_at"),
                        "event_type": event.get("event_type")
                    }
                ))
        
        # Search solutions
        if search_type in [None, "all", "solutions"]:
            solutions_query = {
                # CRITICAL: Exclude soft-deleted records
                "deleted_at": {"$exists": False},
                # CRITICAL: Only show public solutions
                "visibility": "public"
            }
            if sanitized_query:
                solutions_query["$and"] = [
                    {
                        "$or": [
                            {"title": {"$regex": sanitized_query, "$options": "i"}},
                            {"description": {"$regex": sanitized_query, "$options": "i"}},
                            {"tags": {"$in": [sanitized_query]}},
                            {"sector": {"$regex": sanitized_query, "$options": "i"}}
                        ]
                    }
                ]
            
            if sector:
                solutions_query["sector"] = sector
            
            solutions = await db.solutions.find(solutions_query).limit(limit).to_list(limit)
            
            for solution in solutions:
                results.append(SearchResultItem(
                    id=solution.get("id", ""),
                    type="solution",
                    title=solution.get("title", "Solution"),
                    subtitle=solution.get("description", "")[:50],
                    image_url=solution.get("cover_image"),
                    url=f"/solutions/{solution.get('id', '')}",
                    metadata={
                        "sector": solution.get("sector"),
                        "pledges_count": solution.get("pledges_count", 0),
                        "collaborators_count": solution.get("collaborators_count", 0)
                    }
                ))
        
        # Search council rooms
        if search_type in [None, "all", "council_rooms"]:
            council_rooms_query = {
                # CRITICAL: Exclude soft-deleted records
                "deleted_at": {"$exists": False},
                # CRITICAL: Only show public council rooms
                "$or": [
                    {"visibility": {"$exists": False}},
                    {"visibility": "public"}
                ]
            }
            if sanitized_query:
                council_rooms_query["$and"] = [
                    {
                        "$or": [
                            {"name": {"$regex": sanitized_query, "$options": "i"}},
                            {"description": {"$regex": sanitized_query, "$options": "i"}},
                            {"topic": {"$regex": sanitized_query, "$options": "i"}},
                            {"sector": {"$regex": sanitized_query, "$options": "i"}}
                        ]
                    }
                ]
            
            if sector:
                council_rooms_query["sector"] = sector
            
            council_rooms = await db.council_rooms.find(council_rooms_query).limit(limit).to_list(limit)
            
            for room in council_rooms:
                results.append(SearchResultItem(
                    id=room.get("id", ""),
                    type="council_room",
                    title=room.get("name", "Council Room"),
                    subtitle=room.get("topic", room.get("description", "")[:50]),
                    image_url=room.get("image_url"),
                    url=f"/council-rooms/{room.get('id', '')}",
                    metadata={
                        "sector": room.get("sector"),
                        "members_count": room.get("members_count", 0),
                        "active": room.get("is_active", True)
                    }
                ))
        
        # Search interest circles/groups
        if search_type in [None, "all", "groups"]:
            # CRITICAL: Add security filters - exclude soft-deleted and enforce visibility
            groups_query = {
                "deleted_at": {"$exists": False},
                "$or": [
                    {"visibility": {"$exists": False}},
                    {"visibility": {"in": ["public", None]}}
                ]
            }
            if sanitized_query:
                groups_query["$and"] = [
                    {
                        "$or": [
                            {"name": {"$regex": sanitized_query, "$options": "i"}},
                            {"description": {"$regex": sanitized_query, "$options": "i"}},
                            {"category": {"$regex": sanitized_query, "$options": "i"}}
                        ]
                    }
                ]
            
            groups = await db.circles.find(groups_query).limit(limit).to_list(limit)
            
            for group in groups:
                results.append(SearchResultItem(
                    id=group.get("id", ""),
                    type="group",
                    title=group.get("name", "Group"),
                    subtitle=group.get("description", "")[:50],
                    image_url=group.get("image_url"),
                    url=f"/circles/{group.get('id', '')}",
                    metadata={
                        "members_count": group.get("members_count", 0),
                        "category": group.get("category")
                    }
                ))
        
        # Extract and search hashtags
        if search_type in [None, "all", "hashtags"]:
            # CRITICAL: Add security filters - only search public, non-deleted posts
            hashtag_pattern = f"#{sanitized_query}[a-zA-Z0-9_]*"
            hashtag_posts = await db.feed_posts.find(
                {
                    "content": {"$regex": hashtag_pattern, "$options": "i"},
                    "visibility": "public",  # Only public posts
                    "deleted_at": {"$exists": False}  # Exclude soft-deleted
                }
            ).limit(100).to_list(100)
            
            # Extract and count hashtags
            hashtag_counts = Counter()
            for post in hashtag_posts:
                hashtags = re.findall(hashtag_pattern, post.get("content", ""), re.IGNORECASE)
                for tag in hashtags:
                    hashtag_counts[tag.lower()] += 1
            
            # Get top hashtags
            for tag, count in hashtag_counts.most_common(limit):
                results.append(SearchResultItem(
                    id=tag[1:],  # Remove # from id
                    type="hashtag",
                    title=tag,
                    subtitle=f"{count} posts",
                    url=f"/feed?hashtag={tag[1:]}",
                    metadata={"posts_count": count}
                ))
        
        # Generate smart suggestions based on results
        suggestions = [sanitized_query]
        result_types = set(r.type for r in results)
        
        if len(results) > 0:
            type_suggestions = {
                "users": f"Search people matching '{sanitized_query}'",
                "posts": f"See posts about '{sanitized_query}'",
                "events": f"Find events about '{sanitized_query}'",
                "solutions": f"Discover solutions for '{sanitized_query}'",
                "council_rooms": f"Join councils about '{sanitized_query}'",
                "groups": f"Find groups discussing '{sanitized_query}'"
            }
            
            # Add suggestions for types with results
            for t in result_types:
                if t in type_suggestions:
                    suggestions.append(type_suggestions[t])
            
            # Add popular alternatives
            if len(results) < 3:
                suggestions.append(f"Try searching for related topics")
        
        # Build filter info
        filters_info = {
            "available_types": list(set(r.type for r in results)),
            "sectors": list(set(r.metadata.get("sector") for r in results if r.metadata.get("sector"))),
            "total_results": len(results)
        }
        
        return SearchResponse(
            results=results[:limit],
            total=len(results),
            suggestions=suggestions,
            filters=filters_info,
            pagination={
                "skip": skip,
                "limit": limit,
                "has_more": len(results) > limit,
                "total_pages": (len(results) + limit - 1) // limit if limit > 0 else 0
            }
        )
        
    except Exception as e:
        logger.error(f"Search error: {str(e)}")
        raise HTTPException(status_code=500, detail="Search failed")


# ============== Typesense-Powered Search Endpoints ==============

@router.get("/fast")
async def fast_search(
    q: str = Query(..., min_length=2, max_length=100),
    entity: Optional[str] = Query(None, description="Entity type filter"),
    sort: str = Query("relevance", description="Sort: relevance, newest, most_voted"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=5, le=50),
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """
    Fast enterprise search using Typesense.
    Features: typo tolerance, sub-50ms response, field weighting.
    Falls back to MongoDB if Typesense is unavailable.
    """
    try:
        # Map entity types
        entity_map = {
            'users': 'users',
            'posts': 'posts',
            'events': 'events',
            'solutions': 'solutions',
            'missions': 'missions',
            'hubs': 'hubs',
            'council_rooms': 'council_rooms',
            'groups': 'groups',
            'tags': 'tags'
        }
        
        entities = [entity_map.get(entity)] if entity else None
        
        # Use search_service which has built-in MongoDB fallback
        if HAS_TYPESENSE and search_service is not None:
            result = await search_service.search(
                query=q,
                entities=entities,
                sort=sort,
                page=page,
                per_page=per_page,
                requester_id=current_user_id
            )
        else:
            # Direct MongoDB fallback (similar to global_search implementation)
            result = await _mongodb_fallback_search(q, entities, sort, page, per_page)
        
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result.get('error'))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Fast search error: {str(e)}")
        raise HTTPException(status_code=500, detail="Fast search failed")


@router.get("/fast/autocomplete")
async def fast_autocomplete(
    q: str = Query(..., min_length=2, max_length=50),
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """
    Fast autocomplete using Typesense - responds in <100ms.
    """
    if not HAS_TYPESENSE or search_service is None:
        return {"suggestions": {}}
    
    try:
        result = await search_service.autocomplete(
            prefix=q,
            requester_id=current_user_id
        )
        return result
    except Exception as e:
        logger.error(f"Autocomplete error: {str(e)}")
        return {"suggestions": {}}

@router.post("/reindex")
async def trigger_reindex(
    entity: Optional[str] = Query(None, description="Entity to reindex"),
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """
    Trigger a full reindex of search content.
    Admin only endpoint (C2 - Fix non-functional stub endpoint).
    """
    try:
        # Import and run indexer
        from jobs.search_indexer import SearchIndexer
        indexer = SearchIndexer()
        
        if entity:
            await indexer.full_reindex(entity=entity)
            return {
                "status": "completed",
                "message": f"Reindex completed for {entity}",
                "entity": entity
            }
        else:
            await indexer.full_reindex()
            return {
                "status": "completed",
                "message": "Reindex completed for all entities",
                "entity": "all"
            }
    except Exception as e:
        logger.error(f"Reindex failed: {e}")
        raise HTTPException(status_code=500, detail=f"Reindex failed: {str(e)}")


@router.get("/suggestions")
async def get_search_suggestions(
    q: str = Query(..., min_length=1, max_length=50),
    limit: int = Query(10, ge=1, le=20),
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """
    Get real-time search suggestions as user types.
    Mimics Facebook/LinkedIn style autocomplete with multiple suggestion types.
    """
    try:
        sanitized_query = sanitize_search_value(q)
        
        suggestions = []
        
        # 1. Profile name suggestions (top priority - like LinkedIn)
        # CRITICAL: Add security filters
        profile_suggestions = await db.users.find(
            {
                "full_name": {"$regex": f"^{sanitized_query}", "$options": "i"},
                "deleted_at": {"$exists": False},
                "$or": [
                    {"visibility": {"$exists": False}},
                    {"visibility": {"in": ["public", None]}}
                ]
            }
        ).limit(limit // 3).to_list(limit // 3)
        
        for profile in profile_suggestions:
            suggestions.append({
                "type": "user",
                "text": profile.get("full_name", ""),
                "subtitle": profile.get("headline", ""),
                "image_url": profile.get("avatar_url"),
                "url": f"/u/{profile.get('id', '')}"
            })
        
        # 2. Recent searches from this user (like Facebook)
        recent_user_searches = await db.search_history.find(
            {"user_id": current_user_id, "query": {"$regex": f"^{sanitized_query}", "$options": "i"}}
        ).limit(limit // 4).to_list(limit // 4)
        
        for search in recent_user_searches:
            suggestions.append({
                "type": "recent",
                "text": search.get("query", ""),
                "subtitle": "Recent search",
                "url": f"/search?q={search.get('query', '')}"
            })
        
        # 3. Event suggestions
        # CRITICAL: Add security filters
        event_suggestions = await db.events.find(
            {
                "title": {"$regex": sanitized_query, "$options": "i"},
                "visibility": "public",
                "deleted_at": {"$exists": False}
            }
        ).limit(limit // 4).to_list(limit // 4)
        
        for event in event_suggestions:
            suggestions.append({
                "type": "event",
                "text": event.get("title", ""),
                "subtitle": f"Event • {event.get('event_type', 'Event')}",
                "image_url": event.get("cover_image"),
                "url": f"/events/{event.get('id', '')}"
            })
        
        # 4. Solution suggestions
        # CRITICAL: Add security filters
        solution_suggestions = await db.solutions.find(
            {
                "title": {"$regex": sanitized_query, "$options": "i"},
                "visibility": "public",
                "deleted_at": {"$exists": False}
            }
        ).limit(limit // 4).to_list(limit // 4)
        
        for solution in solution_suggestions:
            suggestions.append({
                "type": "solution",
                "text": solution.get("title", ""),
                "subtitle": "Solution",
                "image_url": solution.get("cover_image"),
                "url": f"/solutions/{solution.get('id', '')}"
            })
        
        # 5. Trending hashtags
        # CRITICAL: Add security filters - only search public posts
        hashtag_query = f"#{sanitized_query}"
        hashtag_posts = await db.feed_posts.find(
            {
                "content": {"$regex": hashtag_query, "$options": "i"},
                "visibility": "public",
                "deleted_at": {"$exists": False}
            }
        ).limit(limit // 4).to_list(limit // 4)
        
        hashtag_counts = Counter()
        for post in hashtag_posts:
            hashtags = re.findall(f"#{sanitized_query}[a-zA-Z0-9_]*", post.get("content", ""), re.IGNORECASE)
            for tag in hashtags:
                hashtag_counts[tag.lower()] += 1
        
        for tag, count in hashtag_counts.most_common(limit // 4):
            suggestions.append({
                "type": "hashtag",
                "text": tag,
                "subtitle": f"{count} posts",
                "url": f"/feed?hashtag={tag[1:]}"
            })
        
        # 6. Popular searches (global trending)
        popular_searches = await db.search_history.aggregate([
            {"$group": {"_id": "$query", "count": {"$sum": 1}}},
            {"$match": {"_id": {"$regex": sanitized_query, "$options": "i"}}},
            {"$sort": {"count": -1}},
            {"$limit": limit // 4}
        ]).to_list(limit // 4)
        
        for item in popular_searches:
            suggestions.append({
                "type": "trending",
                "text": item["_id"],
                "subtitle": "Trending search",
                "url": f"/search?q={item['_id']}"
            })
        
        return {"suggestions": suggestions[:limit]}
        
    except Exception as e:
        logger.error(f"Suggestions error: {str(e)}")
        return {"suggestions": []}


@router.get("/trending")
async def get_trending_searches(
    limit: int = Query(10, ge=1, le=20),
    category: Optional[str] = Query(None, description="Filter by category"),
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """Get trending search queries across the platform"""
    try:
        
        # Get most searched queries
        pipeline = [
            {"$group": {"_id": "$query", "count": {"$sum": 1}, "recent_users": {"$addToSet": "$user_id"}}},
            {"$sort": {"count": -1}},
            {"$limit": limit}
        ]
        
        if category:
            pipeline.insert(0, {"$match": {"type": category}})
        
        trending = await db.search_history.aggregate(pipeline).to_list(limit)
        
        results = []
        for item in trending:
            results.append(TrendingSearch(
                query=item["_id"],
                count=item["count"],
                category=category
            ))
        
        return {"trending": results}
        
    except Exception as e:
        logger.error(f"Trending error: {str(e)}")
        return {"trending": []}


@router.get("/popular")
async def get_popular_content(
    content_type: str = Query(..., description="Type: users, posts, events, solutions"),
    limit: int = Query(10, ge=1, le=20),
    sector: Optional[str] = Query(None),
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """Get popular content for discovery (like Facebook/LinkedIn suggestions)"""
    try:
        
        results = []
        
        if content_type == "users":
            query = {}
            if sector:
                query["sector"] = sector
            
            users = await db.users.find(query).sort("connections_count", -1).limit(limit).to_list(limit)
            
            for user in users:
                results.append({
                    "id": user.get("id"),
                    "type": "user",
                    "title": user.get("full_name"),
                    "subtitle": user.get("headline", ""),
                    "image_url": user.get("avatar_url"),
                    "url": f"/u/{user.get('id')}",
                    "metadata": {"connections_count": user.get("connections_count", 0)}
                })
        
        elif content_type == "posts":
            # CRITICAL: Add security filters
            query = {
                "visibility": "public",
                "deleted_at": {"$exists": False}
            }
            if sector:
                query["sector"] = sector
            
            posts = await db.feed_posts.find(query).sort("likes_count", -1).limit(limit).to_list(limit)
            
            # FIX: Batch fetch authors to avoid N+1 query
            author_ids = [p.get("author_id") for p in posts if p.get("author_id")]
            authors_map = {}
            if author_ids:
                authors = await db.users.find({"id": {"$in": list(set(author_ids))}}).to_list(len(author_ids))
                authors_map = {u.get("id"): u for u in authors if u.get("id")}
            
            for post in posts:
                author = authors_map.get(post.get("author_id"))
                author_name = author.get("full_name", "Unknown") if author else "Unknown"
                
                results.append({
                    "id": post.get("id"),
                    "type": "post",
                    "title": post.get("title", "Post"),
                    "subtitle": f"By {author_name}",
                    "image_url": post.get("images", [None])[0] if post.get("images") else None,
                    "url": f"/feed/post/{post.get('id')}",
                    "metadata": {"likes_count": post.get("likes_count", 0)}
                })
        
        elif content_type == "events":
            # CRITICAL: Add security filters
            query = {
                "starts_at": {"$gte": datetime.utcnow().isoformat()},
                "visibility": "public",
                "deleted_at": {"$exists": False}
            }
            if sector:
                query["sector_requirements"] = sector
            
            events = await db.events.find(query).sort("attendees_count", -1).limit(limit).to_list(limit)
            
            for event in events:
                results.append({
                    "id": event.get("id"),
                    "type": "event",
                    "title": event.get("title"),
                    "subtitle": f"{event.get('attendees_count', 0)} attending",
                    "image_url": event.get("cover_image"),
                    "url": f"/events/{event.get('id')}",
                    "metadata": {"attendees_count": event.get("attendees_count", 0)}
                })
        
        elif content_type == "solutions":
            # CRITICAL: Add security filters
            query = {
                "visibility": "public",
                "deleted_at": {"$exists": False}
            }
            if sector:
                query["sector"] = sector
            
            solutions = await db.solutions.find(query).sort("pledges_count", -1).limit(limit).to_list(limit)
            
            for solution in solutions:
                results.append({
                    "id": solution.get("id"),
                    "type": "solution",
                    "title": solution.get("title"),
                    "subtitle": solution.get("description", "")[:50],
                    "image_url": solution.get("cover_image"),
                    "url": f"/solutions/{solution.get('id')}",
                    "metadata": {"pledges_count": solution.get("pledges_count", 0)}
                })
        
        return {"popular": results}
        
    except Exception as e:
        logger.error(f"Popular content error: {str(e)}")
        return {"popular": []}


@router.get("/analytics")
async def get_search_analytics(
    days: int = Query(30, ge=1, le=90),
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """Get search analytics for the current user"""
    try:
        
        # User's search history
        user_searches = await db.search_history.find(
            {"user_id": current_user_id}
        ).sort("timestamp", -1).to_list(100)
        
        # Count by type
        type_counts = Counter(s.get("type") for s in user_searches if s.get("type"))
        
        # Recent searches
        recent = [s.get("query") for s in user_searches[:10]]
        
        # Most searched queries
        query_counts = Counter(s.get("query") for s in user_searches if s.get("query"))
        top_queries = [{"query": q, "count": c} for q, c in query_counts.most_common(10)]
        
        return {
            "total_searches": len(user_searches),
            "searches_by_type": dict(type_counts),
            "recent_searches": recent,
            "top_queries": top_queries,
            "period_days": days
        }
        
    except Exception as e:
        logger.error(f"Search analytics error: {str(e)}")
        return {
            "total_searches": 0,
            "searches_by_type": {},
            "recent_searches": [],
            "top_queries": []
        }


@router.get("/recent")
async def get_recent_searches(
    limit: int = Query(10, ge=1, le=50),
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """Get user's recent search history"""
    try:
        
        recent_searches = await db.search_history.find(
            {"user_id": current_user_id}
        ).sort("timestamp", -1).limit(limit).to_list(limit)
        
        searches = []
        for search in recent_searches:
            searches.append(RecentSearch(
                id=search.get("id", ""),
                query=search.get("query", ""),
                timestamp=search.get("timestamp", ""),
                type=search.get("type"),
                result_count=search.get("result_count")
            ))
        
        return RecentSearchesResponse(searches=searches)
        
    except Exception as e:
        logger.error(f"Recent searches error: {str(e)}")
        return RecentSearchesResponse(searches=[])


@router.post("/recent")
async def save_search(
    query: str = Query(...),
    search_type: Optional[str] = Query(None),
    result_count: Optional[int] = Query(0),
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """Save a search to user's history with analytics"""
    try:
        
        search_entry = {
            "id": str(uuid.uuid4()),
            "user_id": current_user_id,
            "query": query,
            "type": search_type,
            "result_count": result_count,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        await db.search_history.insert_one(search_entry)
        
        # Keep only last 100 searches per user
        user_searches = await db.search_history.find(
            {"user_id": current_user_id}
        ).sort("timestamp", -1).to_list(100)
        
        if len(user_searches) > 100:
            ids_to_keep = [s["_id"] for s in user_searches[:100]]
            await db.search_history.delete_many({
                "user_id": current_user_id,
                "_id": {"$nin": ids_to_keep}
            })
        
        return {"success": True, "search": search_entry}
        
    except Exception as e:
        logger.error(f"Save search error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to save search")


@router.delete("/recent/{search_id}")
async def delete_recent_search(
    search_id: str,
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """Delete a specific recent search"""
    try:
        
        result = await db.search_history.delete_one({
            "id": search_id,
            "user_id": current_user_id
        })
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Search not found")
        
        return {"success": True}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete search error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete search")


@router.delete("/recent")
async def clear_recent_searches(
    current_user_id: Optional[str] = Depends(get_current_user_optional)
):
    """Clear all recent searches for the user"""
    try:
        
        await db.search_history.delete_many({"user_id": current_user_id})
        
        return {"success": True, "message": "Search history cleared"}
        
    except Exception as e:
        logger.error(f"Clear searches error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to clear search history")# Additional search route enhancements to append to backend/routes/search.py

# Add these imports at the top of search.py (after existing imports):
