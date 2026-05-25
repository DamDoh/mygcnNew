"""
Session Template endpoints for Event System
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
import uuid
from datetime import datetime, timezone

from core.database import db
from core.auth import get_current_user
from core.realtime_manager import realtime_manager, EventType
from models.schemas import SessionTemplateCreate

router = APIRouter(tags=["Events - Session Templates"])


@router.post("/events/templates", response_model=dict)
async def create_session_template(
    template: SessionTemplateCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a new session template"""
    template_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    template_doc = {
        "id": template_id,
        "name": template.name,
        "description": template.description,
        "title": template.title,
        "starts_at": template.starts_at,
        "ends_at": template.ends_at,
        "location": template.location,
        "speakers": template.speakers,
        "speaker_details": template.speaker_details,
        "session_type": template.session_type,
        "is_break": template.is_break,
        "color_code": template.color_code,
        "prerequisites": template.prerequisites,
        "max_attendees": template.max_attendees,
        "registration_required": template.registration_required,
        "is_recurring": template.is_recurring,
        "recurrence_type": template.recurrence_type,
        "recurrence_end_date": template.recurrence_end_date,
        "recurrence_count": template.recurrence_count,
        "created_by": current_user["id"],
        "created_at": now,
        "updated_at": now
    }
    
    await db.session_templates.insert_one(template_doc)
    
    return template_doc


@router.get("/events/templates", response_model=dict)
async def list_session_templates(
    current_user: Optional[dict] = Depends(get_current_user)
):
    """List all session templates"""
    templates = await db.session_templates.find(
        {}, {"_id": 0}
    ).to_list(100)
    
    return {"templates": templates}


@router.get("/events/templates/{template_id}", response_model=dict)
async def get_session_template(
    template_id: str,
    current_user: Optional[dict] = Depends(get_current_user)
):
    """Get a specific session template"""
    template = await db.session_templates.find_one(
        {"id": template_id}, {"_id": 0}
    )
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    return template


@router.put("/events/templates/{template_id}", response_model=dict)
async def update_session_template(
    template_id: str,
    template_update: SessionTemplateCreate,
    current_user: dict = Depends(get_current_user)
):
    """Update a session template"""
    template = await db.session_templates.find_one(
        {"id": template_id}, {"_id": 0}
    )
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    if template.get("created_by") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized to update this template")
    
    update_data = template_update.dict(exclude_unset=True)
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.session_templates.update_one(
        {"id": template_id},
        {"$set": update_data}
    )
    
    updated = await db.session_templates.find_one(
        {"id": template_id}, {"_id": 0}
    )
    
    return updated


@router.delete("/events/templates/{template_id}")
async def delete_session_template(
    template_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a session template"""
    template = await db.session_templates.find_one(
        {"id": template_id}, {"_id": 0}
    )
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    if template.get("created_by") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized to delete this template")
    
    await db.session_templates.delete_one({"id": template_id})
    
    return {"status": "success", "message": "Template deleted"}


@router.post("/events/{event_id}/schedule/apply-template")
async def apply_session_template(
    event_id: str,
    template_id: str,
    overrides: Optional[dict] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Apply a session template to create a new session in an event.
    
    Args:
        event_id: Target event ID
        template_id: Template to apply
        overrides: Optional dict to override template fields
    """
    from core.database import db
    from routes.events import validate_event_schedule
    from core.realtime_manager import realtime_manager, EventType
    import uuid
    
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    template = await db.session_templates.find_one(
        {"id": template_id}, {"_id": 0}
    )
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Create session from template
    session_data = {
        "id": str(uuid.uuid4()),
        "title": template["title"],
        "description": template.get("description"),
        "starts_at": template["starts_at"],
        "ends_at": template["ends_at"],
        "location": template.get("location"),
        "speakers": template.get("speakers", []),
        "speaker_details": template.get("speaker_details"),
        "session_type": template.get("session_type", "presentation"),
        "is_break": template.get("is_break", False),
        "color_code": template.get("color_code"),
        "prerequisites": template.get("prerequisites", []),
        "max_attendees": template.get("max_attendees"),
        "registration_required": template.get("registration_required", False),
        "is_recurring": template.get("is_recurring", False),
        "recurrence_type": template.get("recurrence_type"),
        "recurrence_end_date": template.get("recurrence_end_date"),
        "recurrence_count": template.get("recurrence_count"),
        "parent_session_id": None
    }
    
    # Apply overrides
    if overrides:
        session_data.update(overrides)
    
    # Validate and add session
    is_valid, error_msg = validate_event_schedule({"sessions": [session_data]})
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    await db.events.update_one(
        {"id": event_id},
        {"$push": {"sessions": session_data}}
    )
    
    # Broadcast addition
    await realtime_manager.broadcast_to_event(
        event_id=event_id,
        event=EventType.EVENT_SESSION_ADDED,
        data={
            "event_id": event_id,
            "session": session_data,
            "template_id": template_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )
    
    return {
        "status": "success",
        "message": "Session created from template",
        "session": session_data,
        "template_id": template_id
    }