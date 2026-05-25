"""
Feed AI Routes
AI-powered feed composition and content assistance.
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from datetime import datetime
from typing import Optional

from core.database import get_database
from core.auth import get_current_user

from services.pulse.feed_ai_service import compose_post, draft_reply, get_what_to_post

router = APIRouter(prefix="/feed", tags=["Feed AI"])


@router.post("/ai/compose")
async def compose_post_endpoint(
    body: dict,
    current_user: dict = Depends(get_current_user),
):
    """
    Draft a feed post tailored to the user's sector, voice, and current activity.

    Body: {
        "topic": "optional topic",
        "type": "insight|challenge|update|question|celebration"
    }

    If no topic given, AI suggests what to post about.
    All drafts marked for review before posting.
    """
    topic = body.get("topic")
    post_type = body.get("type", "insight")

    if post_type not in ["insight", "challenge", "update", "question", "celebration"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid post type. Choose from: insight, challenge, update, question, celebration"
        )

    result = await compose_post(current_user["id"], topic, post_type)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.post("/ai/reply-assistant")
async def draft_reply_endpoint(
    body: dict,
    current_user: dict = Depends(get_current_user),
):
    """
    Draft a reply to a feed post that adds value.

    Body: {
        "post_id": "required",
        "angle": "support|challenge|question|expertise|experience"
    }
    """
    post_id = body.get("post_id")
    angle = body.get("angle", "support")

    if not post_id:
        raise HTTPException(status_code=400, detail="post_id is required")

    valid_angles = ["support", "challenge", "question", "expertise", "experience"]
    if angle not in valid_angles:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid angle. Choose from: {', '.join(valid_angles)}"
        )

    result = await draft_reply(current_user["id"], post_id, angle)
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@router.get("/ai/what-to-post")
async def what_to_post_endpoint(
    current_user: dict = Depends(get_current_user),
):
    """
    AI suggests what the user should post about based on their activity,
    sector trends, and engagement patterns.
    """
    result = await get_what_to_post(current_user["id"])
    return result