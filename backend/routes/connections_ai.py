"""
Connections AI Routes
AI-powered relationship management and networking assistance.
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from datetime import datetime

from core.database import get_database
from core.auth import get_current_user

from services.pulse.connections_ai_service import draft_connection_request, network_intelligence, draft_message_to_connection

router = APIRouter(prefix="/connections", tags=["Connections AI"])


@router.post("/ai/draft-request")
async def draft_connection_request_endpoint(
    body: dict,
    current_user: dict = Depends(get_current_user),
):
    """
    Draft a personalised connection request.

    Body: {
        "target_user_id": "required",
        "context": "optional context for the connection"
    }

    AI analyses both profiles to find genuine common ground.
    """
    target_id = body.get("target_user_id")
    context = body.get("context")

    if not target_id:
        raise HTTPException(status_code=400, detail="target_user_id is required")

    if target_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot connect with yourself")

    result = await draft_connection_request(current_user["id"], target_id, context)
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@router.post("/ai/draft-message")
async def draft_message_endpoint(
    body: dict,
    current_user: dict = Depends(get_current_user),
):
    """
    Draft a message to an existing connection.

    Body: {
        "target_user_id": "required",
        "context": "optional context/purpose"
    }
    """
    target_id = body.get("target_user_id")
    context = body.get("context")

    if not target_id:
        raise HTTPException(status_code=400, detail="target_user_id is required")

    result = await draft_message_to_connection(current_user["id"], target_id, context)
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@router.get("/ai/network-intelligence")
async def network_intelligence_endpoint(
    challenge: str = Query(..., description="Challenge or goal to get help with", min_length=3, max_length=1000),
    current_user: dict = Depends(get_current_user),
):
    """
    Given a challenge the user is facing, find the 5 best people in their
    network who can help — right now.

    Returns ranked matches with:
    - Why they're relevant
    - Draft message asking for help
    - Best approach strategy
    """
    if not challenge or len(challenge.strip()) < 3:
        raise HTTPException(status_code=400, detail="Challenge description must be at least 3 characters")

    result = await network_intelligence(current_user["id"], challenge.strip())
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to generate network intelligence"))
    
    return result