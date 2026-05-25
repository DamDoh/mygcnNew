"""
Additional enhancements for Event System
Provides validation, conflict detection, and preview features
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
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT

from core.database import db
from core.auth import get_current_user
from core.realtime_manager import realtime_manager, EventType
from models.schemas import EventSession, SessionTemplateCreate, SessionTemplateResponse

router = APIRouter(tags=["Events - Enhancements"])


# ============================================================================
# FEATURE: Session Conflict Detection
# ============================================================================

@router.get("/events/{event_id}/schedule/conflicts")
async def detect_session_conflicts(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Detect scheduling conflicts in an event.
    Identifies overlapping sessions and double-booked resources.
    """
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    sessions = event.get("sessions", [])
    conflicts = []
    
    # Check for overlapping sessions
    for i in range(len(sessions)):
        for j in range(i + 1, len(sessions)):
            s1 = sessions[i]
            s2 = sessions[j]
            
            s1_start = datetime.fromisoformat(s1["starts_at"].replace('Z', '+00:00'))
            s1_end = datetime.fromisoformat(s1["ends_at"].replace('Z', '+00:00'))
            s2_start = datetime.fromisoformat(s2["starts_at"].replace('Z', '+00:00'))
            s2_end = datetime.fromisoformat(s2["ends_at"].replace('Z', '+00:00'))
            
            # Check if sessions overlap
            if s1_start < s2_end and s2_start < s1_end:
                # Check if they share location or speakers
                shared_location = s1.get("location") == s2.get("location") and s1.get("location")
                shared_speakers = set(s1.get("speakers", [])) & set(s2.get("speakers", []))
                
                if shared_location or shared_speakers:
                    conflicts.append({
                        "type": "overlap",
                        "severity": "high" if shared_speakers else "medium",
                        "session_1": {
                            "id": s1["id"],
                            "title": s1["title"],
                            "starts_at": s1["starts_at"],
                            "ends_at": s1["ends_at"],
                            "location": s1.get("location"),
                            "speakers": s1.get("speakers", [])
                        },
                        "session_2": {
                            "id": s2["id"],
                            "title": s2["title"],
                            "starts_at": s2["starts_at"],
                            "ends_at": s2["ends_at"],
                            "location": s2.get("location"),
                            "speakers": s2.get("speakers", [])
                        },
                        "conflict_details": {
                            "shared_location": shared_location,
                            "shared_speakers": list(shared_speakers)
                        }
                    })
    
    # Check for speaker double-booking across all sessions
    speaker_schedule = {}
    for session in sessions:
        for speaker_id in session.get("speakers", []):
            if speaker_id not in speaker_schedule:
                speaker_schedule[speaker_id] = []
            speaker_schedule[speaker_id].append(session)
    
    for speaker_id, speaker_sessions in speaker_schedule.items():
        if len(speaker_sessions) > 1:
            # Check for overlaps
            for i in range(len(speaker_sessions)):
                for j in range(i + 1, len(speaker_sessions)):
                    s1 = speaker_sessions[i]
                    s2 = speaker_sessions[j]
                    
                    s1_start = datetime.fromisoformat(s1["starts_at"].replace('Z', '+00:00'))
                    s1_end = datetime.fromisoformat(s1["ends_at"].replace('Z', '+00:00'))
                    s2_start = datetime.fromisoformat(s2["starts_at"].replace('Z', '+00:00'))
                    s2_end = datetime.fromisoformat(s2["ends_at"].replace('Z', '+00:00'))
                    
                    if s1_start < s2_end and s2_start < s1_end:
                        # Check if not already reported
                        already_reported = any(
                            c["session_1"]["id"] in [s1["id"], s2["id"]] and
                            c["session_2"]["id"] in [s1["id"], s2["id"]]
                            for c in conflicts
                        )
                        if not already_reported:
                            conflicts.append({
                                "type": "speaker_double_booking",
                                "severity": "high",
                                "speaker_id": speaker_id,
                                "session_1": {
                                    "id": s1["id"],
                                    "title": s1["title"],
                                    "starts_at": s1["starts_at"],
                                    "ends_at": s1["ends_at"]
                                },
                                "session_2": {
                                    "id": s2["id"],
                                    "title": s2["title"],
                                    "starts_at": s2["starts_at"],
                                    "ends_at": s2["ends_at"]
                                }
                            })
    
    # Check for location conflicts
    location_schedule = {}
    for session in sessions:
        location = session.get("location")
        if location:
            if location not in location_schedule:
                location_schedule[location] = []
            location_schedule[location].append(session)
    
    for location, location_sessions in location_schedule.items():
        if len(location_sessions) > 1:
            for i in range(len(location_sessions)):
                for j in range(i + 1, len(location_sessions)):
                    s1 = location_sessions[i]
                    s2 = location_sessions[j]
                    
                    s1_start = datetime.fromisoformat(s1["starts_at"].replace('Z', '+00:00'))
                    s1_end = datetime.fromisoformat(s1["ends_at"].replace('Z', '+00:00'))
                    s2_start = datetime.fromisoformat(s2["starts_at"].replace('Z', '+00:00'))
                    s2_end = datetime.fromisoformat(s2["ends_at"].replace('Z', '+00:00'))
                    
                    if s1_start < s2_end and s2_start < s1_end:
                        already_reported = any(
                            c["session_1"]["id"] in [s1["id"], s2["id"]] and
                            c["session_2"]["id"] in [s1["id"], s2["id"]] and
                            c.get("conflict_details", {}).get("shared_location")
                            for c in conflicts
                        )
                        if not already_reported:
                            conflicts.append({
                                "type": "location_conflict",
                                "severity": "high",
                                "location": location,
                                "session_1": {
                                    "id": s1["id"],
                                    "title": s1["title"],
                                    "starts_at": s1["starts_at"],
                                    "ends_at": s1["ends_at"]
                                },
                                "session_2": {
                                    "id": s2["id"],
                                    "title": s2["title"],
                                    "starts_at": s2["starts_at"],
                                    "ends_at": s2["ends_at"]
                                }
                            })
    
    return {
        "event_id": event_id,
        "total_sessions": len(sessions),
        "total_conflicts": len(conflicts),
        "conflicts_by_severity": {
            "high": len([c for c in conflicts if c["severity"] == "high"]),
            "medium": len([c for c in conflicts if c["severity"] == "medium"]),
            "low": len([c for c in conflicts if c["severity"] == "low"])
        },
        "conflicts": conflicts
    }


# ============================================================================
# FEATURE: Template Validation
# ============================================================================

@router.post("/events/templates/validate")
async def validate_session_template(
    template: SessionTemplateCreate,
    current_user: dict = Depends(get_current_user)
):
    """
    Validate a session template without creating it.
    Returns validation results and suggestions.
    """
    errors = []
    warnings = []
    suggestions = []
    
    # Validate required fields
    if not template.title:
        errors.append({"field": "title", "message": "Title is required"})
    elif len(template.title) < 3:
        errors.append({"field": "title", "message": "Title must be at least 3 characters"})
    elif len(template.title) > 200:
        errors.append({"field": "title", "message": "Title must be less than 200 characters"})
    
    # Validate dates
    try:
        starts_at = datetime.fromisoformat(template.starts_at.replace('Z', '+00:00'))
        ends_at = datetime.fromisoformat(template.ends_at.replace('Z', '+00:00'))
        
        if ends_at <= starts_at:
            errors.append({
                "field": "ends_at",
                "message": "End time must be after start time"
            })
        
        duration = ends_at - starts_at
        if duration > timedelta(hours=24):
            warnings.append({
                "field": "duration",
                "message": "Session duration exceeds 24 hours"
            })
        elif duration < timedelta(minutes=15):
            warnings.append({
                "field": "duration",
                "message": "Session duration is less than 15 minutes"
            })
    except ValueError:
        errors.append({
            "field": "dates",
            "message": "Invalid date format. Use ISO 8601 format (e.g., 2026-04-28T10:00:00Z)"
        })
    
    # Validate recurrence
    if template.is_recurring:
        if not template.recurrence_type:
            errors.append({
                "field": "recurrence_type",
                "message": "Recurrence type is required for recurring sessions"
            })
        elif template.recurrence_type not in ["daily", "weekly", "monthly"]:
            errors.append({
                "field": "recurrence_type",
                "message": "Recurrence type must be 'daily', 'weekly', or 'monthly'"
            })
        
        if template.recurrence_count and template.recurrence_count > 365:
            errors.append({
                "field": "recurrence_count",
                "message": "Recurrence count cannot exceed 365"
            })
        
        if template.recurrence_end_date:
            try:
                recurrence_end = datetime.fromisoformat(
                    template.recurrence_end_date.replace('Z', '+00:00')
                )
                if 'starts_at' in locals() and recurrence_end <= starts_at:
                    errors.append({
                        "field": "recurrence_end_date",
                        "message": "Recurrence end date must be after start date"
                    })
            except ValueError:
                errors.append({
                    "field": "recurrence_end_date",
                    "message": "Invalid date format"
                })
    
    # Validate capacity
    if template.max_attendees is not None:
        if template.max_attendees < 1:
            errors.append({
                "field": "max_attendees",
                "message": "Max attendees must be at least 1"
            })
        elif template.max_attendees > 10000:
            warnings.append({
                "field": "max_attendees",
                "message": "Very large capacity may impact performance"
            })
    
    # Validate speakers
    if template.speakers and len(template.speakers) > 10:
        warnings.append({
            "field": "speakers",
            "message": "Large number of speakers may be difficult to manage"
        })
    
    # Generate suggestions
    if not template.description:
        suggestions.append("Consider adding a description for better context")
    
    if not template.location:
        suggestions.append("Consider specifying a location (or virtual link)")
    
    if template.max_attendees is None:
        suggestions.append("Consider setting a max attendee limit")
    
    if template.session_type == "presentation" and not template.speakers:
        suggestions.append("Consider adding speakers for presentation sessions")
    
    if template.color_code is None:
        suggestions.append("Consider adding a color code for visual distinction")
    
    is_valid = len(errors) == 0
    
    return {
        "is_valid": is_valid,
        "errors": errors,
        "warnings": warnings,
        "suggestions": suggestions,
        "template_summary": {
            "title": template.title,
            "session_type": template.session_type,
            "duration_minutes": None if 'duration' not in locals() else int(duration.total_seconds() / 60),
            "is_recurring": template.is_recurring,
            "recurrence_type": template.recurrence_type if template.is_recurring else None,
            "max_attendees": template.max_attendees
        }
    }


# ============================================================================
# FEATURE: Enhanced PDF Export
# ============================================================================

@router.get("/events/{event_id}/schedule/export/detailed.pdf")
async def export_detailed_schedule_pdf(
    event_id: str,
    current_user: dict = Depends(get_current_user),
    include_sessions: bool = True,
    include_activities: bool = True,
    include_speakers: bool = True,
    include_conflicts: bool = True,
    branding: bool = True
):
    """
    Export detailed event schedule as PDF with enhanced formatting.
    Includes conflict warnings, speaker details, and professional styling.
    """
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
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=letter,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=72
    )
    story = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1a1a2e'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    subtitle_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#16213e'),
        spaceAfter=12,
        spaceBefore=12,
        fontName='Helvetica-Bold'
    )
    
    warning_style = ParagraphStyle(
        'Warning',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.red,
        spaceAfter=6,
        spaceBefore=6
    )
    
    # Title
    story.append(Paragraph(event.get("title", "Event Schedule"), title_style))
    
    # Event details
    if event.get("description"):
        story.append(Paragraph(event.get("description"), styles['Normal']))
        story.append(Spacer(1, 12))
    
    # Date and time
    starts_at = event.get("starts_at", "")
    ends_at = event.get("ends_at", "")
    if starts_at and ends_at:
        try:
            start_dt = datetime.fromisoformat(starts_at.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(ends_at.replace('Z', '+00:00'))
            date_str = f"{start_dt.strftime('%B %d, %Y')} | {start_dt.strftime('%I:%M %p')} - {end_dt.strftime('%I:%M %p')}"
            story.append(Paragraph(date_str, styles['Normal']))
            story.append(Spacer(1, 20))
        except:
            pass
    
    # Divider
    story.append(Spacer(1, 20))
    
    # Conflict warnings (if requested)
    if include_conflicts:
        sessions = event.get("sessions", [])
        conflicts_found = False
        conflict_warnings = []
        
        for i in range(len(sessions)):
            for j in range(i + 1, len(sessions)):
                s1 = sessions[i]
                s2 = sessions[j]
                
                try:
                    s1_start = datetime.fromisoformat(s1["starts_at"].replace('Z', '+00:00'))
                    s1_end = datetime.fromisoformat(s1["ends_at"].replace('Z', '+00:00'))
                    s2_start = datetime.fromisoformat(s2["starts_at"].replace('Z', '+00:00'))
                    s2_end = datetime.fromisoformat(s2["ends_at"].replace('Z', '+00:00'))
                    
                    if s1_start < s2_end and s2_start < s1_end:
                        shared_speakers = set(s1.get("speakers", [])) & set(s2.get("speakers", []))
                        if shared_speakers:
                            conflicts_found = True
                            conflict_warnings.append(
                                f"⚠ {s1['title']} and {s2['title']} have overlapping times with shared speakers"
                            )
                except:
                    pass
        
        if conflicts_found:
            story.append(Paragraph("<b>⚠ Schedule Conflicts Detected</b>", warning_style))
            for warning in conflict_warnings:
                story.append(Paragraph(warning, warning_style))
            story.append(Spacer(1, 15))
    
    # Sessions table
    if include_sessions and event.get("sessions"):
        story.append(Paragraph("📅 Sessions", subtitle_style))
        
        session_data = [["Time", "Session", "Type", "Location", "Speakers"]]
        
        sorted_sessions = sorted(
            event.get("sessions", []),
            key=lambda x: x.get("starts_at", "")
        )
        
        for session in sorted_sessions:
            try:
                start_dt = datetime.fromisoformat(session["starts_at"].replace('Z', '+00:00'))
                end_dt = datetime.fromisoformat(session["ends_at"].replace('Z', '+00:00'))
                time_str = f"{start_dt.strftime('%I:%M %p')} - {end_dt.strftime('%I:%M %p')}"
            except:
                time_str = "TBD"
            
            speakers_str = ", ".join(session.get("speakers", [])) or "TBD"
            
            session_data.append([
                time_str,
                session.get("title", "Untitled"),
                session.get("session_type", "N/A"),
                session.get("location", "TBD"),
                speakers_str[:50] + "..." if len(speakers_str) > 50 else speakers_str
            ])
        
        session_table = Table(session_data, colWidths=[1.2*inch, 2.5*inch, 1*inch, 1.2*inch, 1.5*inch])
        session_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#16213e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
        ]))
        
        story.append(session_table)
        story.append(Spacer(1, 20))
    
    # Activities
    if include_activities and event.get("activities"):
        story.append(Paragraph("🎯 Activities", subtitle_style))
        
        for activity in event.get("activities", []):
            story.append(Paragraph(f"• {activity.get('title', 'Untitled')}", styles['Normal']))
            if activity.get("description"):
                story.append(Paragraph(activity.get("description"), styles['Italic']))
            story.append(Spacer(1, 6))
        
        story.append(Spacer(1, 15))
    
    # Speaker details
    if include_speakers:
        all_speakers = {}
        for session in event.get("sessions", []):
            for speaker_detail in session.get("speaker_details", []):
                if isinstance(speaker_detail, dict):
                    uid = speaker_detail.get("user_id")
                    if uid and uid not in all_speakers:
                        all_speakers[uid] = speaker_detail
        
        if all_speakers:
            story.append(Paragraph("👥 Featured Speakers", subtitle_style))
            
            for uid, speaker in all_speakers.items():
                story.append(Paragraph(f"<b>{speaker.get('name', 'Unknown')}</b>", styles['Heading4']))
                if speaker.get('title'):
                    story.append(Paragraph(speaker.get('title'), styles['Italic']))
                if speaker.get('bio'):
                    story.append(Paragraph(speaker.get('bio')[:200] + "...", styles['Normal']))
                story.append(Spacer(1, 10))
    
    # Footer
    story.append(Spacer(1, 30))
    story.append(Paragraph("<hr/>", styles['Normal']))
    story.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}", styles['Italic']))
    
    # Build PDF
    doc.build(story)
    
    buffer.seek(0)
    
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=event-{event_id}-detailed-schedule.pdf",
        }
    )


# ============================================================================
# FEATURE: Template Preview
# ============================================================================

@router.post("/events/templates/preview")
async def preview_session_template(
    template: SessionTemplateCreate,
    current_user: dict = Depends(get_current_user)
):
    """
    Preview how a template will look when applied.
    Returns a rendered session object without saving.
    """
    now = datetime.now(timezone.utc).isoformat()
    
    preview_session = {
        "id": "preview-session",
        "title": template.title,
        "description": template.description,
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
        "created_at": now,
        "updated_at": now,
        "_preview": True
    }
    
    # Calculate duration
    try:
        start_dt = datetime.fromisoformat(template.starts_at.replace('Z', '+00:00'))
        end_dt = datetime.fromisoformat(template.ends_at.replace('Z', '+00:00'))
        duration = end_dt - start_dt
        preview_session["duration_minutes"] = int(duration.total_seconds() / 60)
    except:
        preview_session["duration_minutes"] = None
    
    # Generate recurrence preview
    if template.is_recurring and template.recurrence_count:
        preview_session["recurrence_preview"] = f"Will create {template.recurrence_count} session(s)"
    elif template.is_recurring and template.recurrence_end_date:
        preview_session["recurrence_preview"] = f"Will repeat until {template.recurrence_end_date}"
    
    return {
        "status": "success",
        "preview": preview_session,
        "warnings": []  # Could add validation warnings here
    }


# ============================================================================
# FEATURE: Bulk Schedule Validation
# ============================================================================

@router.post("/events/{event_id}/schedule/validate")
async def validate_event_schedule(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Validate an entire event schedule.
    Checks for conflicts, missing information, and best practices.
    """
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    issues = []
    warnings = []
    
    sessions = event.get("sessions", [])
    
    # Check for missing critical information
    for session in sessions:
        if not session.get("title"):
            issues.append({
                "type": "missing_info",
                "severity": "high",
                "session_id": session.get("id"),
                "message": "Session is missing a title"
            })
        
        if not session.get("location"):
            warnings.append({
                "type": "missing_info",
                "severity": "low",
                "session_id": session.get("id"),
                "message": "Session is missing location information"
            })
        
        if not session.get("speakers"):
            warnings.append({
                "type": "missing_info",
                "severity": "low",
                "session_id": session.get("id"),
                "message": "Session has no speakers assigned"
            })
    
    # Check for conflicts (reuse conflict detection logic)
    for i in range(len(sessions)):
        for j in range(i + 1, len(sessions)):
            s1 = sessions[i]
            s2 = sessions[j]
            
            try:
                s1_start = datetime.fromisoformat(s1["starts_at"].replace('Z', '+00:00'))
                s1_end = datetime.fromisoformat(s1["ends_at"].replace('Z', '+00:00'))
                s2_start = datetime.fromisoformat(s2["starts_at"].replace('Z', '+00:00'))
                s2_end = datetime.fromisoformat(s2["ends_at"].replace('Z', '+00:00'))
                
                if s1_start < s2_end and s2_start < s1_end:
                    shared_speakers = set(s1.get("speakers", [])) & set(s2.get("speakers", []))
                    if shared_speakers:
                        issues.append({
                            "type": "conflict",
                            "severity": "high",
                            "session_ids": [s1["id"], s2["id"]],
                            "message": f"Speaker conflict: {s1['title']} and {s2['title']} share speakers"
                        })
            except:
                pass
    
    # Check schedule gaps
    if len(sessions) > 1:
        sorted_sessions = sorted(sessions, key=lambda x: x.get("starts_at", ""))
        for i in range(len(sorted_sessions) - 1):
            try:
                current_end = datetime.fromisoformat(
                    sorted_sessions[i]["ends_at"].replace('Z', '+00:00')
                )
                next_start = datetime.fromisoformat(
                    sorted_sessions[i + 1]["starts_at"].replace('Z', '+00:00')
                )
                gap = (next_start - current_end).total_seconds() / 60
                
                if gap > 120:  # Gap > 2 hours
                    warnings.append({
                        "type": "schedule_gap",
                        "severity": "medium",
                        "message": f"Large gap ({int(gap)} minutes) between sessions"
                    })
            except:
                pass
    
    # Calculate statistics
    total_sessions = len(sessions)
    sessions_with_speakers = len([s for s in sessions if s.get("speakers")])
    sessions_with_location = len([s for s in sessions if s.get("location")])
    
    return {
        "event_id": event_id,
        "total_sessions": total_sessions,
        "validation_summary": {
            "issues_count": len(issues),
            "warnings_count": len(warnings),
            "high_severity": len([i for i in issues if i["severity"] == "high"]),
            "medium_severity": len([i for i in issues if i["severity"] == "medium"]),
            "low_severity": len([i for i in issues if i["severity"] == "low"])
        },
        "issues": issues,
        "warnings": warnings,
        "statistics": {
            "sessions_with_speakers": sessions_with_speakers,
            "sessions_with_location": sessions_with_location,
            "speaker_coverage": f"{(sessions_with_speakers / total_sessions * 100):.1f}%" if total_sessions > 0 else "0%",
            "location_coverage": f"{(sessions_with_location / total_sessions * 100):.1f}%" if total_sessions > 0 else "0%"
        },
        "is_valid": len([i for i in issues if i["severity"] == "high"]) == 0
    }
