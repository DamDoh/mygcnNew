"""
Profile Routes for GCN Backend
Handles user profile management, search, and image uploads
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Response, Query, Header
from fastapi.responses import StreamingResponse
from typing import Optional
from datetime import datetime, timezone
import io
import re

from core.database import db
from core.auth import get_current_user
from core.storage import (
    upload_profile_image, 
    upload_cover_image, 
    get_object,
    validate_image,
    init_storage
)
from models.schemas import ProfileUpdate, ReminderPreferencesUpdate

router = APIRouter(prefix="/profiles", tags=["Profiles"])

# Security: Input validation helpers - NoSQL injection prevention

def sanitize_search_value(value: str) -> str:
    """Sanitize search input to prevent NoSQL injection via regex operators
    
    Removes characters like $, {, }, [, ] that MongoDB uses for operators.
    This prevents attacks like {$ne: null} being passed in JSON.
    """
    if not value:
        return value
    # Remove MongoDB operator characters
    return re.sub(r'[\$\{\}\[\]]', '', value)


def is_valid_user_id(user_id: str) -> bool:
    """Validate UUID format to prevent path traversal attacks
    
    Only allows properly formatted UUIDs, preventing directory traversal.
    """
    if not user_id:
        return False
    uuid_pattern = '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    return bool(re.match(uuid_pattern, user_id, re.IGNORECASE))


@router.get("/{user_id}")
async def get_profile(user_id: str):
    """Get a user's public profile"""
    # Security: Validate user_id format before query
    if not is_valid_user_id(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID format")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/{user_id}/public")
async def get_public_profile(user_id: str):
    """Get a user's public profile with enriched data"""
    # Security: Validate user_id format before query
    if not is_valid_user_id(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID format")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Count solutions
    solutions_count = await db.solutions.count_documents({"contributors": user_id})
    
    # Count events attended
    events_attended = await db.tickets.count_documents({"user_id": user_id, "status": "valid"})
    
    # Enrich user data
    user['solutions_count'] = solutions_count
    user['events_attended'] = events_attended
    
    return user


@router.patch("/{user_id}")
async def update_profile(user_id: str, update_data: ProfileUpdate, current_user: dict = Depends(get_current_user)):
    """Update own profile
    
    Security: Only allows users to update their own profile.
    The ProfileUpdate schema explicitly excludes privileged fields.
    """
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    if update_dict:
        await db.users.update_one({"id": user_id}, {"$set": update_dict})
        
        # Recalculate profile completeness
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        completeness = 30  # Base
        if user.get('headline'):
            completeness += 10
        if user.get('bio'):
            completeness += 15
        if user.get('avatar_url'):
            completeness += 15
        if user.get('linkedin_url'):
            completeness += 10
        if user.get('website_url'):
            completeness += 10
        if user.get('country'):
            completeness += 5
        if user.get('city'):
            completeness += 5
        
        await db.users.update_one({"id": user_id}, {"$set": {"profile_completeness": min(completeness, 100)}})
    
    return await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})


@router.get("/{user_id}/reminder-preferences")
async def get_reminder_preferences(user_id: str, current_user: dict = Depends(get_current_user)):
    """Get user's event reminder preferences
    
    Returns reminder preference settings for the authenticated user.
    """
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Return reminder preferences with defaults
    return {
        "event_reminders_enabled": user.get("event_reminders_enabled", True),
        "reminder_24h_enabled": user.get("reminder_24h_enabled", True),
        "reminder_1h_enabled": user.get("reminder_1h_enabled", True),
        "reminder_email_enabled": user.get("reminder_email_enabled", True),
        "reminder_push_enabled": user.get("reminder_push_enabled", True),
    }


@router.patch("/{user_id}/reminder-preferences")
async def update_reminder_preferences(
    user_id: str, 
    preferences: ReminderPreferencesUpdate, 
    current_user: dict = Depends(get_current_user)
):
    """Update user's event reminder preferences
    
    Allows users to customize when and how they receive event reminders.
    """
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_dict = {k: v for k, v in preferences.model_dump().items() if v is not None}
    if update_dict:
        await db.users.update_one({"id": user_id}, {"$set": update_dict})
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    return {
        "event_reminders_enabled": user.get("event_reminders_enabled", True),
        "reminder_24h_enabled": user.get("reminder_24h_enabled", True),
        "reminder_1h_enabled": user.get("reminder_1h_enabled", True),
        "reminder_email_enabled": user.get("reminder_email_enabled", True),
        "reminder_push_enabled": user.get("reminder_push_enabled", True),
    }


# Region mapping for search - maps regions to countries
REGION_COUNTRIES_MAP = {
    'south-america': ['BR', 'AR', 'CL', 'CO', 'PE', 'VE', 'BO', 'PY', 'EC', 'GY', 'SR', 'FK'],
    'north-america': ['US', 'CA', 'MX', 'GT', 'BZ', 'HN', 'SV', 'NI', 'CR', 'PA'],
    'europe': ['GB', 'DE', 'FR', 'IT', 'ES', 'NL', 'BE', 'SE', 'NO', 'CH', 'AT', 'IE', 'PL', 'PT', 'DK', 'FI', 'GR', 'CZ', 'HU', 'RO', 'SK', 'BG', 'HR', 'SI', 'EE', 'LV', 'LT', 'CY', 'MT', 'LU', 'IS', 'LI'],
    'south-asia': ['IN', 'PK', 'BD', 'NP', 'LK', 'BT', 'MV', 'AF'],
    'southeast-asia': ['ID', 'TH', 'VN', 'MY', 'PH', 'SG', 'MM', 'KH', 'LA', 'BN'],
    'east-asia': ['CN', 'JP', 'KR', 'TW', 'HK', 'MO'],
    'africa': ['ZA', 'NG', 'EG', 'GH', 'KE', 'MA', 'ET', 'TZ', 'DZ', 'TN', 'UG', 'ZM', 'ZW', 'RW', 'BW', 'MZ'],
    'oceania': ['AU', 'NZ', 'FJ', 'PG', 'WS', 'TO', 'VU', 'NR'],
    'middle-east': ['AE', 'SA', 'IL', 'TR', 'IR', 'IQ', 'JO', 'LB', 'KW', 'QA', 'BH', 'OM', 'YE', 'SY']
}

# Valid search regions
VALID_REGIONS = list(REGION_COUNTRIES_MAP.keys())


@router.get("")
async def search_profiles(
    sector: Optional[str] = None,
    country: Optional[str] = None,
    region: Optional[str] = None,
    q: Optional[str] = None,
    skip: int = 0,
    limit: int = 20
):
    """Search for user profiles
    
    Security: Sanitizes search input to prevent NoSQL injection
    """
    query = {}
    
    # Security: Validate sector format
    if sector:
        if not re.match(r'^[A-G]$', sector, re.IGNORECASE):
            raise HTTPException(status_code=400, detail="Invalid sector format")
        query["sector"] = sector.upper()
    
    # Region filtering - takes precedence over country if both provided
    if region:
        region_normalized = region.lower().replace(" ", "-")
        if region_normalized not in VALID_REGIONS:
            raise HTTPException(status_code=400, detail="Invalid region. Valid regions: " + ", ".join(VALID_REGIONS))
        # Get countries for the region and filter by any of them
        region_countries = REGION_COUNTRIES_MAP[region_normalized]
        query["country"] = {"$in": region_countries}
    # Country filtering (only applied if region not specified)
    elif country:
        sanitized_country = sanitize_search_value(country)
        if sanitized_country != country:
            # Input was modified - log potential injection attempt
            import logging
            logging.warning(f"Potential NoSQL injection attempt detected: {country}")
            raise HTTPException(status_code=400, detail="Invalid search input")
        query["country"] = {"$regex": country, "$options": "i"}
    
    # Security: Sanitize text search
    if q:
        sanitized_q = sanitize_search_value(q)
        if sanitized_q != q:
            import logging
            logging.warning(f"Potential NoSQL injection attempt in search: {q}")
            raise HTTPException(status_code=400, detail="Invalid search input")
        query["$or"] = [
            {"full_name": {"$regex": q, "$options": "i"}},
            {"headline": {"$regex": q, "$options": "i"}},
            {"bio": {"$regex": q, "$options": "i"}}
        ]
    
    users = await db.users.find(query, {"_id": 0, "password_hash": 0}).skip(skip).limit(limit).to_list(limit)
    total = await db.users.count_documents(query)
    
    return {"users": users, "total": total}


@router.get("/{user_id}/impact-dashboard")
async def get_impact_dashboard(user_id: str):
    """Get user's impact dashboard with metrics"""
    if not is_valid_user_id(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID format")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get solutions by this user
    solutions = await db.solutions.find({"created_by": user_id}, {"_id": 0}).to_list(100)
    
    # Get events attended
    tickets = await db.event_tickets.find({"holder_id": user_id, "status": "used"}, {"_id": 0}).to_list(100)
    
    # Get milestones completed
    milestones = await db.milestones.find({"assigned_to": user_id, "status": "completed"}, {"_id": 0}).to_list(100)
    
    # Calculate impact metrics
    impact_metrics = {
        "solutions_authored": len(solutions),
        "events_attended": len(tickets),
        "milestones_completed": len(milestones),
        "trust_score": user.get("trust_score", 0),
        "impact_points": user.get("impact_points", 0),
        "connections": user.get("connections_count", 0),
        "badges": user.get("badges", [])
    }
    
    # Get points history
    points_history = await db.impact_points_log.find(
        {"profile_id": user_id}, 
        {"_id": 0}
    ).sort("earned_at", -1).limit(20).to_list(20)
    
    return {
        "user": {k: v for k, v in user.items() if k != "password_hash"},
        "impact_metrics": impact_metrics,
        "points_history": points_history
    }


# ============== IMAGE UPLOAD ENDPOINTS ==============

@router.post("/{user_id}/avatar")
async def upload_avatar(
    user_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload profile avatar image"""
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Validate file
    content = await file.read()
    is_valid, error = validate_image(file.content_type, len(content))
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)
    
    try:
        # Upload to storage
        storage_path = upload_profile_image(
            user_id=user_id,
            file_data=content,
            filename=file.filename,
            content_type=file.content_type
        )
        
        # Update user profile with new avatar path
        await db.users.update_one(
            {"id": user_id},
            {
                "$set": {
                    "avatar_storage_path": storage_path,
                    "avatar_updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        
        # Return the URL to access the image
        return {
            "message": "Avatar uploaded successfully",
            "storage_path": storage_path,
            "url": f"/api/profiles/{user_id}/avatar"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.post("/{user_id}/cover")
async def upload_cover(
    user_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload profile cover/banner image"""
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Validate file
    content = await file.read()
    is_valid, error = validate_image(file.content_type, len(content))
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)
    
    try:
        # Upload to storage
        storage_path = upload_cover_image(
            user_id=user_id,
            file_data=content,
            filename=file.filename,
            content_type=file.content_type
        )
        
        # Update user profile with new cover path
        await db.users.update_one(
            {"id": user_id},
            {
                "$set": {
                    "cover_storage_path": storage_path,
                    "cover_updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        
        return {
            "message": "Cover image uploaded successfully",
            "storage_path": storage_path,
            "url": f"/api/profiles/{user_id}/cover"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.get("/{user_id}/avatar")
async def get_avatar(
    user_id: str,
    auth: Optional[str] = Query(None)
):
    """Get user's avatar image"""
    if not is_valid_user_id(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID format")
    
    user = await db.users.find_one({"id": user_id}, {"avatar_storage_path": 1})
    
    if not user or not user.get("avatar_storage_path"):
        raise HTTPException(status_code=404, detail="Avatar not found")
    
    try:
        content, content_type = get_object(user["avatar_storage_path"])
        return Response(
            content=content,
            media_type=content_type,
            headers={"Cache-Control": "public, max-age=86400"}  # Cache for 24 hours
        )
    except Exception:
        raise HTTPException(status_code=404, detail="Avatar not found")


@router.get("/{user_id}/cover")
async def get_cover(
    user_id: str,
    auth: Optional[str] = Query(None)
):
    """Get user's cover/banner image"""
    if not is_valid_user_id(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID format")
    
    user = await db.users.find_one({"id": user_id}, {"cover_storage_path": 1})
    
    if not user or not user.get("cover_storage_path"):
        raise HTTPException(status_code=404, detail="Cover image not found")
    
    try:
        content, content_type = get_object(user["cover_storage_path"])
        return Response(
            content=content,
            media_type=content_type,
            headers={"Cache-Control": "public, max-age=86400"}
        )
    except Exception:
        raise HTTPException(status_code=404, detail="Cover image not found")


# ============== PROFILE ANALYTICS ==============

@router.post("/{user_id}/view")
async def record_profile_view(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Record a profile view (called when visiting someone's profile)"""
    # Validate user_id
    if not is_valid_user_id(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID format")
    
    # Don't record self-views
    if current_user["id"] == user_id:
        return {"recorded": False, "reason": "self_view"}
    
    # Check if profile exists
    profile_exists = await db.users.find_one({"id": user_id})
    if not profile_exists:
        raise HTTPException(status_code=404, detail="User not found")
    
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()
    
    # Check if already viewed today (to avoid spam)
    existing_view = await db.profile_views.find_one({
        "profile_id": user_id,
        "viewer_id": current_user["id"],
        "date": today
    })
    
    if existing_view:
        # Update timestamp but don't create new record
        await db.profile_views.update_one(
            {"_id": existing_view["_id"]},
            {"$set": {"last_viewed_at": now.isoformat()}}
        )
        return {"recorded": True, "updated": True}
    
    # Create new view record
    import uuid
    view_doc = {
        "id": str(uuid.uuid4()),
        "profile_id": user_id,
        "viewer_id": current_user["id"],
        "date": today,
        "viewed_at": now.isoformat(),
        "last_viewed_at": now.isoformat()
    }
    await db.profile_views.insert_one(view_doc)
    
    # Update profile's total view count
    await db.users.update_one(
        {"id": user_id},
        {"$inc": {"profile_views_count": 1}}
    )
    
    return {"recorded": True, "updated": False}


@router.get("/{user_id}/analytics")
async def get_profile_analytics(
    user_id: str,
    days: int = 30,
    current_user: dict = Depends(get_current_user)
):
    """Get profile analytics (owner only)"""
    if not is_valid_user_id(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID format")
    
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to view analytics")
    
    from datetime import timedelta
    now = datetime.now(timezone.utc)
    start_date = (now - timedelta(days=days)).date().isoformat()
    
    # Get view stats
    views_pipeline = [
        {
            "$match": {
                "profile_id": user_id,
                "date": {"$gte": start_date}
            }
        },
        {
            "$group": {
                "_id": "$date",
                "count": {"$sum": 1},
                "unique_viewers": {"$addToSet": "$viewer_id"}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    views_by_day = await db.profile_views.aggregate(views_pipeline).to_list(100)
    
    # Calculate totals
    total_views = sum(v["count"] for v in views_by_day)
    unique_viewers_set = set()
    for v in views_by_day:
        unique_viewers_set.update(v["unique_viewers"])
    unique_viewers_count = len(unique_viewers_set)
    
    # Get recent viewers (last 10)
    recent_views = await db.profile_views.find(
        {"profile_id": user_id},
        {"_id": 0}
    ).sort("viewed_at", -1).limit(10).to_list(10)
    
    # Enrich with viewer info
    recent_viewers = []
    seen_viewers = set()
    for view in recent_views:
        if view["viewer_id"] not in seen_viewers:
            viewer = await db.users.find_one(
                {"id": view["viewer_id"]},
                {"_id": 0, "id": 1, "full_name": 1, "headline": 1, "avatar_url": 1, 
                 "avatar_storage_path": 1, "sector": 1, "organization": 1}
            )
            if viewer:
                viewer["viewed_at"] = view["viewed_at"]
                recent_viewers.append(viewer)
                seen_viewers.add(view["viewer_id"])
    
    # Get recommendation stats
    rec_stats = {
        "total_received": await db.recommendations.count_documents({
            "recipient_id": user_id, "status": "written"
        }),
        "total_requested": await db.recommendations.count_documents({
            "recipient_id": user_id
        }),
        "pending_to_write": await db.recommendations.count_documents({
            "recommender_id": user_id, "status": "pending"
        }),
        "given": await db.recommendations.count_documents({
            "recommender_id": user_id, "status": "written"
        })
    }
    
    # Calculate request success rate
    if rec_stats["total_requested"] > 0:
        rec_stats["success_rate"] = round(
            (rec_stats["total_received"] / rec_stats["total_requested"]) * 100
        )
    else:
        rec_stats["success_rate"] = 0
    
    # Get engagement metrics
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    
    connections_count = await db.connections.count_documents({
        "$or": [
            {"requester_id": user_id, "status": "accepted"},
            {"recipient_id": user_id, "status": "accepted"}
        ]
    })
    
    solutions_count = await db.solutions.count_documents({"contributors": user_id})
    events_attended = await db.tickets.count_documents({"user_id": user_id, "status": "valid"})
    
    skills_count = await db.skills.count_documents({"user_id": user_id})
    total_endorsements = 0
    skills = await db.skills.find({"user_id": user_id}, {"endorsement_count": 1}).to_list(100)
    for skill in skills:
        total_endorsements += skill.get("endorsement_count", 0)
    
    engagement = {
        "profile_completeness": user.get("profile_completeness", 0),
        "trust_score": user.get("trust_score", 0),
        "impact_points": user.get("impact_points", 0),
        "connections_count": connections_count,
        "solutions_count": solutions_count,
        "events_attended": events_attended,
        "skills_count": skills_count,
        "total_endorsements": total_endorsements
    }
    
    # Format views by day for chart
    views_chart_data = [
        {"date": v["_id"], "views": v["count"], "unique": len(v["unique_viewers"])}
        for v in views_by_day
    ]
    
    return {
        "period_days": days,
        "views": {
            "total": total_views,
            "unique_viewers": unique_viewers_count,
            "by_day": views_chart_data
        },
        "recent_viewers": recent_viewers,
        "recommendations": rec_stats,
        "engagement": engagement
    }
