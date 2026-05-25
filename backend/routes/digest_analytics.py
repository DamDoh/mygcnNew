"""
Digest Analytics - Track email opens, clicks, and engagement
"""
from fastapi import APIRouter, HTTPException, Depends, Response, Request
from fastapi.responses import RedirectResponse
from datetime import datetime, timezone, timedelta
from typing import Optional
import uuid
import base64

from core.database import db
from core.auth import get_current_user

router = APIRouter(tags=["Digest Analytics"])

# Transparent 1x1 pixel GIF for tracking opens
TRACKING_PIXEL = base64.b64decode(
    "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
)


@router.get("/digest/track/open/{tracking_id}")
async def track_email_open(tracking_id: str):
    """Track when a digest email is opened (via tracking pixel)"""
    try:
        # Find and update the digest log
        result = await db.digest_logs.update_one(
            {"tracking_id": tracking_id},
            {
                "$set": {"opened_at": datetime.now(timezone.utc).isoformat()},
                "$inc": {"open_count": 1}
            }
        )
        
        if result.matched_count == 0:
            # Create a new tracking entry if not found
            await db.digest_logs.insert_one({
                "tracking_id": tracking_id,
                "opened_at": datetime.now(timezone.utc).isoformat(),
                "open_count": 1,
                "created_at": datetime.now(timezone.utc).isoformat()
            })
    except Exception as e:
        logger.error(f"Failed to track open: {e}")
    
    # Return transparent pixel
    return Response(
        content=TRACKING_PIXEL,
        media_type="image/gif",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )


@router.get("/digest/track/click/{tracking_id}/{link_type}")
async def track_link_click(tracking_id: str, link_type: str, redirect: Optional[str] = None):
    """Track when a link in the digest is clicked"""
    try:
        # Update click tracking
        await db.digest_logs.update_one(
            {"tracking_id": tracking_id},
            {
                "$push": {
                    "clicks": {
                        "link_type": link_type,
                        "clicked_at": datetime.now(timezone.utc).isoformat()
                    }
                },
                "$inc": {"click_count": 1}
            },
            upsert=True
        )
    except Exception as e:
        logger.error(f"Failed to track click: {e}")
    
    # Redirect to destination
    if redirect:
        try:
            dest = base64.urlsafe_b64decode(redirect).decode('utf-8')
            return RedirectResponse(url=dest, status_code=302)
        except Exception:
            pass
    
    # Default redirect to home
    return RedirectResponse(url="https://gcn-leaders-1.preview.emergentagent.com", status_code=302)


async def create_digest_tracking(
    room_id: str,
    user_id: str,
    user_email: str,
    digest_type: str = "weekly"
) -> dict:
    """Create a new tracking entry for a digest email"""
    tracking_id = str(uuid.uuid4())
    
    tracking_data = {
        "id": tracking_id,
        "tracking_id": tracking_id,
        "room_id": room_id,
        "user_id": user_id,
        "user_email": user_email,
        "digest_type": digest_type,
        "sent_at": datetime.now(timezone.utc).isoformat(),
        "opened_at": None,
        "open_count": 0,
        "click_count": 0,
        "clicks": [],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.digest_logs.insert_one(tracking_data)
    
    return {
        "tracking_id": tracking_id,
        "pixel_url": f"/api/digest/track/open/{tracking_id}",
        "click_url_base": f"/api/digest/track/click/{tracking_id}"
    }


def get_tracked_link(tracking_id: str, link_type: str, destination: str) -> str:
    """Generate a tracked link URL"""
    encoded_dest = base64.urlsafe_b64encode(destination.encode()).decode()
    return f"/api/digest/track/click/{tracking_id}/{link_type}?redirect={encoded_dest}"


@router.get("/council-rooms/{room_id}/digest/analytics")
async def get_digest_analytics(
    room_id: str,
    days: int = 30,
    current_user: dict = Depends(get_current_user)
):
    """Get digest email analytics for a council room (leaders only)"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check if leader
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders can view analytics")
    
    # Get analytics data
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    
    logs = await db.digest_logs.find({
        "room_id": room_id,
        "sent_at": {"$gte": cutoff.isoformat()}
    }, {"_id": 0}).to_list(1000)
    
    # Calculate metrics
    total_sent = len(logs)
    total_opened = len([log for log in logs if log.get("opened_at")])
    total_clicks = sum(log.get("click_count", 0) for log in logs)
    
    open_rate = (total_opened / total_sent * 100) if total_sent > 0 else 0
    click_rate = (total_clicks / total_sent * 100) if total_sent > 0 else 0
    
    # Click breakdown
    click_types = {}
    for log in logs:
        for click in log.get("clicks", []):
            link_type = click.get("link_type", "unknown")
            click_types[link_type] = click_types.get(link_type, 0) + 1
    
    # Daily breakdown
    daily_data = {}
    for log in logs:
        date = log.get("sent_at", "")[:10]
        if date not in daily_data:
            daily_data[date] = {"sent": 0, "opened": 0, "clicked": 0}
        daily_data[date]["sent"] += 1
        if log.get("opened_at"):
            daily_data[date]["opened"] += 1
        if log.get("click_count", 0) > 0:
            daily_data[date]["clicked"] += 1
    
    return {
        "period_days": days,
        "summary": {
            "total_sent": total_sent,
            "total_opened": total_opened,
            "total_clicks": total_clicks,
            "open_rate": round(open_rate, 1),
            "click_rate": round(click_rate, 1)
        },
        "click_breakdown": click_types,
        "daily_stats": [
            {"date": k, **v} for k, v in sorted(daily_data.items())
        ],
        "recent_logs": logs[:20]
    }


@router.get("/council-rooms/{room_id}/digest/analytics/summary")
async def get_digest_analytics_summary(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get quick summary of digest analytics"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get last 7 days
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    
    logs = await db.digest_logs.find({
        "room_id": room_id,
        "sent_at": {"$gte": cutoff.isoformat()}
    }, {"_id": 0}).to_list(100)
    
    total_sent = len(logs)
    total_opened = len([log for log in logs if log.get("opened_at")])
    
    return {
        "last_7_days": {
            "sent": total_sent,
            "opened": total_opened,
            "open_rate": round((total_opened / total_sent * 100) if total_sent > 0 else 0, 1)
        }
    }
