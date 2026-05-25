"""
New features for Event System
This module adds missing functionality identified in the audit report.
"""
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from datetime import datetime, timezone, timedelta
from typing import Optional, List
import uuid
import io
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.units import inch

from core.database import db
from core.auth import get_current_user
from core.realtime_manager import realtime_manager, EventType
from models.schemas import (
    EventSession, EventSessionTemplate, SessionTemplateCreate,
    SessionTemplateResponse, EventUpdate
)
from core.notifications import create_notification

router = APIRouter(tags=["Events - New Features"])

# ============================================================================
# FEATURE 1: Recurring Session Expansion Logic
# ============================================================================

def generate_recurring_session_instances(session: dict, event: dict) -> List[dict]:
    """
    Generate individual session instances from a recurring session template.
    
    Args:
        session: Session dictionary with recurrence fields
        event: Parent event dictionary
        
    Returns:
        List of session instances
    """
    instances = []
    
    if not session.get("is_recurring"):
        return [session]
    
    recurrence_type = session.get("recurrence_type", "daily")
    start_date = datetime.fromisoformat(session["starts_at"].replace('Z', '+00:00'))
    end_date = datetime.fromisoformat(session["ends_at"].replace('Z', '+00:00'))
    duration = end_date - start_date
    
    # Determine end condition
    recurrence_end_date = None
    recurrence_count = session.get("recurrence_count")
    
    if session.get("recurrence_end_date"):
        recurrence_end_date = datetime.fromisoformat(
            session["recurrence_end_date"].replace('Z', '+00:00')
        )
    
    # Generate instances
    current_date = start_date
    instance_count = 0
    max_instances = recurrence_count or 100  # Safety limit
    
    while instance_count < max_instances:
        if recurrence_end_date and current_date > recurrence_end_date:
            break
        
        if current_date != start_date:  # Skip the original session
            # Create new instance
            instance_start = current_date
            instance_end = current_date + duration
            
            instance = session.copy()
            instance["id"] = str(uuid.uuid4())
            instance["starts_at"] = instance_start.isoformat()
            instance["ends_at"] = instance_end.isoformat()
            instance["parent_session_id"] = session.get("id")
            instance["is_recurring"] = False  # Instances are not recurring
            instance["recurrence_type"] = None
            instance["recurrence_end_date"] = None
            instance["recurrence_count"] = None
            
            instances.append(instance)
        
        # Move to next occurrence
        if recurrence_type == "daily":
            current_date += timedelta(days=1)
        elif recurrence_type == "weekly":
            current_date += timedelta(weeks=1)
        elif recurrence_type == "monthly":
            # Add one month (approximate)
            if current_date.month == 12:
                current_date = current_date.replace(year=current_date.year + 1, month=1)
            else:
                current_date = current_date.replace(month=current_date.month + 1)
        else:
            break
        
        instance_count += 1
    
    # Include the original session
    instances.insert(0, session)
    return instances


@router.post("/events/{event_id}/schedule/sessions/expand-recurring")
async def expand_recurring_sessions(
    event_id: str,
    session_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Expand recurring sessions into individual instances.
    
    If session_id is provided, expands only that session.
    Otherwise, expands all recurring sessions in the event.
    """
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get("organizer_id") != current_user["id"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    sessions = event.get("sessions", [])
    expanded_count = 0
    
    if session_id:
        # Expand specific session
        session = next((s for s in sessions if s.get("id") == session_id), None)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if not session.get("is_recurring"):
            raise HTTPException(status_code=400, detail="Session is not recurring")
        
        instances = generate_recurring_session_instances(session, event)
        
        # Remove original and add instances
        await db.events.update_one(
            {"id": event_id},
            {"$pull": {"sessions": {"id": session_id}}}
        )
        
        for instance in instances:
            await db.events.update_one(
                {"id": event_id},
                {"$push": {"sessions": instance}}
            )
        
        expanded_count = len(instances) - 1  # Exclude original
        
        # Broadcast update
        await realtime_manager.broadcast_to_event(
            event_id=event_id,
            event=EventType.EVENT_SCHEDULE_UPDATED,
            data={
                "event_id": event_id,
                "update_type": "recurring_expanded",
                "session_id": session_id,
                "instances_created": expanded_count,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
    else:
        # Expand all recurring sessions
        all_instances = []
        processed_ids = set()
        
        for session in sessions:
            if session.get("is_recurring") and session.get("id") not in processed_ids:
                instances = generate_recurring_session_instances(session, event)
                all_instances.extend(instances)
                processed_ids.add(session.get("id"))
                expanded_count += len(instances) - 1
        
        # Replace all sessions
        if all_instances:
            await db.events.update_one(
                {"id": event_id},
                {"$set": {"sessions": all_instances}}
            )
            
            # Broadcast update
            await realtime_manager.broadcast_to_event(
                event_id=event_id,
                event=EventType.EVENT_SCHEDULE_UPDATED,
                data={
                    "event_id": event_id,
                    "update_type": "all_recurring_expanded",
                    "instances_created": expanded_count,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
            )
    
    return {
        "status": "success",
        "message": f"Expanded {expanded_count} recurring session(s)",
        "instances_created": expanded_count
    }


# ============================================================================
# FEATURE 2: Session Template CRUD
# ============================================================================

@router.post("/events/templates", response_model=SessionTemplateResponse)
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


@router.get("/events/templates", response_model=List[SessionTemplateResponse])
async def list_session_templates(
    current_user: Optional[dict] = Depends(get_current_user)
):
    """List all session templates"""
    templates = await db.session_templates.find(
        {}, {"_id": 0}
    ).to_list(100)
    
    return templates


@router.get("/events/templates/{template_id}", response_model=SessionTemplateResponse)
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


@router.put("/events/templates/{template_id}", response_model=SessionTemplateResponse)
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
    from routes.events import validate_event_schedule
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


# ============================================================================
# FEATURE 3: PDF Export
# ============================================================================

@router.get("/events/{event_id}/schedule/export.pdf")
async def export_schedule_pdf(
    event_id: str,
    current_user: dict = Depends(get_current_user),
    include_sessions: bool = True,
    include_activities: bool = True,
    include_speakers: bool = True
):
    """Export event schedule as PDF"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check if user has access
    if (event.get("organizer_id") != current_user["id"] and 
        not current_user.get("is_admin") and
        not event.get("schedule_published")):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Create PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    story = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1a1a2e'),
        spaceAfter=30,
        alignment=1  # Center
    )
    story.append(Paragraph(event.get("title", "Event Schedule"), title_style))
    story.append(Spacer(1, 12))
    
    # Event details
    event_info = [
        ["Event Type:", event.get("event_type", "N/A")],
        ["Format:", event.get("format", "N/A")],
        ["Date:", f"{event.get('starts_at', 'N/A')} - {event.get('ends_at', 'N/A')}"],
        ["Location:", event.get("location_name", event.get("virtual_room_url", "N/A"))],
        ["Max Attendees:", str(event.get("max_attendees", "Unlimited"))],
    ]
    
    info_table = Table(event_info, colWidths=[120, 350])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#1a1a2e')),
        ('TEXTCOLOR', (1, 0), (1, -1), colors.black),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 20))
    
    # Agenda
    if include_sessions and event.get("agenda"):
        story.append(Paragraph("Agenda", styles['Heading2']))
        for i, item in enumerate(event.get("agenda", []), 1):
            story.append(Paragraph(f"{i}. {item}", styles['Normal']))
        story.append(Spacer(1, 12))
    
    # Sessions
    if include_sessions and event.get("sessions"):
        story.append(Paragraph("Sessions", styles['Heading2']))
        
        for session in event.get("sessions", []):
            # Session header
            session_title = Paragraph(
                f"<b>{session.get('title', 'Untitled')}</b>",
                styles['Heading3']
            )
            story.append(session_title)
            
            # Session details
            session_info = []
            if session.get("starts_at") and session.get("ends_at"):
                session_info.append(["Time:", f"{session['starts_at']} - {session['ends_at']}"])
            if session.get("location"):
                session_info.append(["Location:", session["location"]])
            if session.get("session_type"):
                session_info.append(["Type:", session["session_type"]])
            if session.get("speakers"):
                session_info.append(["Speakers:", ", ".join(session["speakers"])])
            
            if session_info:
                session_table = Table(session_info, colWidths=[80, 400])
                session_table.setStyle(TableStyle([
                    ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('TEXTCOLOR', (0, 0), (0, -1), colors.grey),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ]))
                story.append(session_table)
            
            if session.get("description"):
                story.append(Paragraph(session["description"], styles['Normal']))
            
            story.append(Spacer(1, 12))
    
    # Activities
    if include_activities and event.get("activities"):
        story.append(Paragraph("Activities", styles['Heading2']))
        
        for activity in event.get("activities", []):
            activity_title = Paragraph(
                f"<b>{activity.get('title', 'Untitled')}</b>",
                styles['Heading3']
            )
            story.append(activity_title)
            
            if activity.get("starts_at") and activity.get("ends_at"):
                story.append(Paragraph(
                    f"<i>{activity['starts_at']} - {activity['ends_at']}</i>",
                    styles['Normal']
                ))
            
            if activity.get("description"):
                story.append(Paragraph(activity["description"], styles['Normal']))
            
            story.append(Spacer(1, 12))
    
    # Build PDF
    doc.build(story)
    buffer.seek(0)
    
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=event-{event_id}-schedule.pdf",
            "Content-Type": "application/pdf"
        }
    )


# ============================================================================
# FEATURE 4: Enhanced Attendee Management
# ============================================================================

@router.get("/events/{event_id}/attendees/advanced-search")
async def advanced_attendee_search(
    event_id: str,
    search: Optional[str] = None,
    status: Optional[str] = None,
    tier: Optional[str] = None,
    sector: Optional[str] = None,
    checked_in: Optional[bool] = None,
    min_registration_date: Optional[str] = None,
    max_registration_date: Optional[str] = None,
    sort_by: Optional[str] = "registration_date",
    sort_order: Optional[str] = "desc",
    skip: int = 0,
    limit: int = 100,
    current_user: dict = Depends(get_current_user)
):
    """Advanced attendee search with multiple filters"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Build query
    query = {"event_id": event_id, "status": "valid"}
    
    if status:
        query["status"] = status
    if tier:
        query["tier_name"] = tier
    if sector:
        query["user_sector"] = sector
    if checked_in is not None:
        query["checked_in"] = checked_in
    
    # Date range filter
    if min_registration_date or max_registration_date:
        query["purchased_at"] = {}
        if min_registration_date:
            query["purchased_at"]["$gte"] = min_registration_date
        if max_registration_date:
            query["purchased_at"]["$lte"] = max_registration_date
    
    # Text search
    if search:
        query["$or"] = [
            {"user_name": {"$regex": search, "$options": "i"}},
            {"user_email": {"$regex": search, "$options": "i"}},
            {"tier_name": {"$regex": search, "$options": "i"}}
        ]
    
    # Sort
    sort_field = "purchased_at"
    if sort_by == "name":
        sort_field = "user_name"
    elif sort_by == "tier":
        sort_field = "tier_name"
    elif sort_by == "check_in":
        sort_field = "checked_in"
    
    sort_order_value = -1 if sort_order == "desc" else 1
    
    # Execute query
    attendees = await db.tickets.find(
        query, {"_id": 0}
    ).sort(sort_field, sort_order_value).skip(skip).limit(limit).to_list(limit)
    
    total = await db.tickets.count_documents(query)
    
    return {
        "attendees": attendees,
        "total": total,
        "skip": skip,
        "limit": limit,
        "filters": {
            "search": search,
            "status": status,
            "tier": tier,
            "sector": sector,
            "checked_in": checked_in
        }
    }


@router.post("/events/{event_id}/attendees/bulk-action")
async def bulk_attendee_action(
    event_id: str,
    action: str,  # "check_in", "undo_check_in", "cancel", "notify"
    attendee_ids: List[str],
    message: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Perform bulk action on attendees"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    results = {"success": 0, "failed": 0, "errors": []}
    now = datetime.now(timezone.utc).isoformat()
    
    for attendee_id in attendee_ids:
        try:
            if action == "check_in":
                await db.tickets.update_one(
                    {"id": attendee_id, "event_id": event_id},
                    {"$set": {
                        "checked_in": True,
                        "checked_in_at": now,
                        "checked_in_by": current_user["id"]
                    }}
                )
                results["success"] += 1
                
            elif action == "undo_check_in":
                await db.tickets.update_one(
                    {"id": attendee_id, "event_id": event_id},
                    {"$set": {"checked_in": False}}
                )
                results["success"] += 1
                
            elif action == "cancel":
                await db.tickets.update_one(
                    {"id": attendee_id, "event_id": event_id},
                    {"$set": {"status": "cancelled"}}
                )
                results["success"] += 1
                
            elif action == "notify" and message:
                # Create notification for attendee
                ticket = await db.tickets.find_one({"id": attendee_id})
                if ticket and ticket.get("user_id"):
                    await create_notification(
                        user_id=ticket["user_id"],
                        notification_type="bulk_message",
                        title="Event Update",
                        message=message,
                        data={"event_id": event_id}
                    )
                results["success"] += 1
                
        except Exception as e:
            results["failed"] += 1
            results["errors"].append({"id": attendee_id, "error": str(e)})
    
    return results


# ============================================================================
# FEATURE 5: Enhanced Capacity Enforcement
# ============================================================================

@router.post("/events/{event_id}/capacity/check")
async def check_capacity(
    event_id: str,
    attendees_count: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    """Check if event has capacity for additional attendees"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    current_count = event.get("attendees_count", 0)
    max_capacity = event.get("max_attendees")
    
    if attendees_count is None:
        attendees_count = 1
    
    has_capacity = (
        max_capacity is None or 
        current_count + attendees_count <= max_capacity
    )
    
    available = 0 if max_capacity is None else max(0, max_capacity - current_count)
    
    return {
        "has_capacity": has_capacity,
        "current_count": current_count,
        "max_capacity": max_capacity,
        "available_spots": available,
        "requested": attendees_count,
        "would_exceed": not has_capacity
    }


@router.post("/events/{event_id}/capacity/reserve")
async def reserve_capacity(
    event_id: str,
    count: int = 1,
    reservation_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Reserve capacity for an event (for group registrations)"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    current_count = event.get("attendees_count", 0)
    max_capacity = event.get("max_attendees")
    
    if max_capacity is not None and current_count + count > max_capacity:
        raise HTTPException(
            status_code=400,
            detail=f"Not enough capacity. Available: {max_capacity - current_count}, Requested: {count}"
        )
    
    # Create reservation
    reservation_id = reservation_id or str(uuid.uuid4())
    reservation = {
        "id": reservation_id,
        "event_id": event_id,
        "count": count,
        "reserved_by": current_user["id"],
        "reserved_at": datetime.now(timezone.utc).isoformat(),
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        "status": "reserved"
    }
    
    await db.capacity_reservations.insert_one(reservation)
    
    return reservation


# ============================================================================
# FEATURE 6: Enhanced Analytics
# ============================================================================

@router.get("/events/{event_id}/analytics/comprehensive")
async def comprehensive_analytics(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get comprehensive analytics for an event"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get all tickets
    tickets = await db.tickets.find({"event_id": event_id}).to_list(1000)
    
    # Basic stats
    total_tickets = len(tickets)
    valid_tickets = sum(1 for t in tickets if t.get("status") == "valid")
    cancelled_tickets = sum(1 for t in tickets if t.get("status") == "cancelled")
    checked_in = sum(1 for t in tickets if t.get("checked_in"))
    
    # Revenue
    total_revenue = sum(t.get("purchase_price", 0) for t in tickets if t.get("status") == "valid")
    
    # Tier breakdown
    tier_breakdown = {}
    for ticket in tickets:
        tier = ticket.get("tier_name", "Unknown")
        if tier not in tier_breakdown:
            tier_breakdown[tier] = {"count": 0, "revenue": 0, "checked_in": 0}
        tier_breakdown[tier]["count"] += 1
        tier_breakdown[tier]["revenue"] += ticket.get("purchase_price", 0)
        if ticket.get("checked_in"):
            tier_breakdown[tier]["checked_in"] += 1
    
    # Sector breakdown
    sector_breakdown = {}
    for ticket in tickets:
        user = await db.users.find_one({"id": ticket.get("user_id")}, {"_id": 0, "sector": 1})
        sector = user.get("sector", "Unknown") if user else "Unknown"
        sector_breakdown[sector] = sector_breakdown.get(sector, 0) + 1
    
    # Registration timeline
    timeline = {}
    for ticket in tickets:
        date = ticket.get("purchased_at", ticket.get("created_at", ""))[:10]
        if date:
            timeline[date] = timeline.get(date, 0) + 1
    
    # Session popularity
    sessions = event.get("sessions", [])
    session_popularity = []
    for session in sessions:
        bookmarks = await db.schedule_bookmarks.count_documents({
            "event_id": event_id,
            "session_id": session.get("id")
        })
        session_popularity.append({
            "id": session.get("id"),
            "title": session.get("title"),
            "bookmarks": bookmarks
        })
    
    session_popularity.sort(key=lambda x: x["bookmarks"], reverse=True)
    
    # Engagement score
    engagement_score = 0
    if total_tickets > 0:
        engagement_score += (valid_tickets / total_tickets) * 25  # 25 points for valid tickets
        engagement_score += (checked_in / max(total_tickets, 1)) * 25  # 25 points for check-ins
        engagement_score += min(len(session_popularity) / max(len(sessions), 1) * 25, 25)  # 25 points for session engagement
        engagement_score += min(total_revenue / 1000 * 25, 25) if total_revenue > 0 else 0  # 25 points for revenue
    
    return {
        "event_id": event_id,
        "event_title": event.get("title"),
        "summary": {
            "total_tickets": total_tickets,
            "valid_tickets": valid_tickets,
            "cancelled_tickets": cancelled_tickets,
            "checked_in": checked_in,
            "check_in_rate": round((checked_in / max(total_tickets, 1)) * 100, 1),
            "total_revenue": total_revenue,
            "capacity": event.get("max_attendees"),
            "capacity_filled": round((total_tickets / max(event.get("max_attendees", 1), 1)) * 100, 1),
            "engagement_score": round(engagement_score, 1)
        },
        "tier_breakdown": tier_breakdown,
        "sector_breakdown": sector_breakdown,
        "registration_timeline": timeline,
        "session_popularity": session_popularity[:10],  # Top 10
        "generated_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/events/{event_id}/analytics/realtime")
async def realtime_analytics(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get real-time analytics for an event"""
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if not is_authorized_host(current_user["id"], event) and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get current stats
    tickets = await db.tickets.find({"event_id": event_id, "status": "valid"}).to_list(1000)
    
    # Recent registrations (last hour)
    one_hour_ago = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    recent_registrations = await db.tickets.count_documents({
        "event_id": event_id,
        "status": "valid",
        "purchased_at": {"$gte": one_hour_ago}
    })
    
    # Check-ins in last hour
    recent_checkins = await db.tickets.count_documents({
        "event_id": event_id,
        "checked_in": True,
        "checked_in_at": {"$gte": one_hour_ago}
    })
    
    # Current waitlist size
    waitlist_size = await db.waitlist.count_documents({"event_id": event_id})
    
    return {
        "event_id": event_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "current_attendees": len(tickets),
        "recent_registrations": recent_registrations,
        "recent_checkins": recent_checkins,
        "waitlist_size": waitlist_size,
        "capacity": event.get("max_attendees"),
        "available_spots": event.get("max_attendees") - len(tickets) if event.get("max_attendees") else None
    }