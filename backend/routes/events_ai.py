"""
Events AI Routes
AI-powered event preparation and follow-up.
"""
from fastapi import APIRouter, HTTPException, Depends

from core.database import get_database
from core.auth import get_current_user

from services.pulse.events_ai_service import event_prep_brief, post_event_followup

router = APIRouter(prefix="/events", tags=["Events AI"])


@router.get("/{event_id}/ai/prep-brief")
async def event_prep_brief_endpoint(
    event_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Generate a personalised prep brief before an event.

    Includes:
    - Top 3 goals for the event
    - People to find with conversation starters
    - Talking points based on current work
    - Questions for speakers
    - Post-event follow-up plan
    """
    result = await event_prep_brief(event_id, current_user["id"])

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result


@router.post("/{event_id}/ai/post-event-followup")
async def post_event_followup_endpoint(
    event_id: str,
    body: dict,
    current_user: dict = Depends(get_current_user),
):
    """
    Generate a post-event follow-up pack.

    Body: {
        "notes": "optional notes from the event"
    }

    Returns:
    - Follow-up message template
    - Feed post draft sharing insights
    - Action items from the event
    - Council room angle for applying learnings
    """
    notes = body.get("notes") if body else None

    result = await post_event_followup(event_id, current_user["id"], notes)
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result