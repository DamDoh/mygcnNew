"""
Localized PDF Generation for Events

Generates PDF documents with localized content based on user locale preferences.
Supports multiple languages, RTL layouts, and locale-specific formatting.
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import Response
from datetime import datetime, timezone, timedelta
from typing import Optional, List
import io
import uuid

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from core.database import db
from core.auth import get_current_user
from core.i18n import (
    i18n,
    get_locale_from_request,
    get_timezone_from_request,
    SUPPORTED_LOCALES,
    RTL_LOCALES,
    DEFAULT_LOCALE
)

router = APIRouter(tags=["i18n - PDF Generation"])


# ============================================================================
# PDF Generation Utilities
# ============================================================================

def get_page_size(format: str = "letter"):
    """Get page size based on format."""
    sizes = {
        "letter": letter,
        "A4": A4,
        "legal": (8.5 * inch, 14 * inch),
        "tabloid": (11 * inch, 17 * inch)
    }
    return sizes.get(format.lower(), letter)


def get_text_alignment(locale: str) -> int:
    """Get text alignment based on locale (LTR vs RTL)."""
    if i18n.is_rtl(locale):
        return TA_RIGHT
    return TA_LEFT


def create_localized_styles(locale: str, format: str = "letter"):
    """Create localized styles for PDF generation."""
    styles = getSampleStyleSheet()
    page_width, page_height = get_page_size(format)
    
    # Determine text alignment based on locale
    alignment = get_text_alignment(locale)
    
    # Title style
    title_style = ParagraphStyle(
        'LocalizedTitle',
        parent=styles['Heading1'],
        fontSize=24 if locale != 'ar' else 22,  # Arabic fonts may need smaller size
        textColor=colors.HexColor('#1a1a2e'),
        spaceAfter=30,
        alignment=TA_CENTER,  # Titles are usually centered
        fontName='Helvetica-Bold',
        leading=28
    )
    
    # Subtitle style
    subtitle_style = ParagraphStyle(
        'LocalizedSubtitle',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#16213e'),
        spaceAfter=12,
        spaceBefore=12,
        alignment=alignment,
        fontName='Helvetica-Bold'
    )
    
    # Body style
    body_style = ParagraphStyle(
        'LocalizedBody',
        parent=styles['Normal'],
        fontSize=10,
        alignment=alignment,
        leading=14,
        fontName='Helvetica'
    )
    
    # RTL-specific adjustments
    if i18n.is_rtl(locale):
        body_style.rightIndent = 0
        body_style.leftIndent = 0
    
    # Warning style
    warning_style = ParagraphStyle(
        'LocalizedWarning',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.red,
        spaceAfter=6,
        spaceBefore=6,
        alignment=alignment,
        fontName='Helvetica-Oblique'
    )
    
    # Header style
    header_style = ParagraphStyle(
        'LocalizedHeader',
        parent=styles['Heading3'],
        fontSize=12,
        textColor=colors.HexColor('#2c3e50'),
        spaceAfter=8,
        spaceBefore=8,
        alignment=alignment,
        fontName='Helvetica-Bold'
    )
    
    # Table header style
    table_header_style = ParagraphStyle(
        'LocalizedTableHeader',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.whitesmoke,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    # Table cell style
    table_cell_style = ParagraphStyle(
        'LocalizedTableCell',
        parent=styles['Normal'],
        fontSize=8,
        alignment=alignment,
        fontName='Helvetica'
    )
    
    return {
        'title': title_style,
        'subtitle': subtitle_style,
        'body': body_style,
        'warning': warning_style,
        'header': header_style,
        'table_header': table_header_style,
        'table_cell': table_cell_style
    }


# ============================================================================
# Localized Event Schedule PDF
# ============================================================================

@router.get("/events/{event_id}/schedule/pdf")
async def generate_localized_schedule_pdf(
    event_id: str,
    locale: Optional[str] = Query(DEFAULT_LOCALE, description="Locale code"),
    format: Optional[str] = Query("letter", description="Page format (letter, A4, legal, tabloid)"),
    include_sessions: bool = Query(True, description="Include sessions"),
    include_activities: bool = Query(True, description="Include activities"),
    include_speakers: bool = Query(True, description="Include speaker details"),
    include_conflicts: bool = Query(True, description="Include conflict warnings"),
    current_user: dict = Depends(get_current_user)
):
    """
    Generate a localized PDF schedule for an event.
    
    Supports multiple languages and RTL layouts.
    """
    # Validate locale
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported locale: {locale}. Supported: {', '.join(SUPPORTED_LOCALES)}"
        )
    
    # Get event
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check authorization
    if (event.get("organizer_id") != current_user["id"] and 
        not current_user.get("is_admin") and
        not event.get("schedule_published")):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Create PDF
    buffer = io.BytesIO()
    page_size = get_page_size(format)
    
    # Set RTL page margins if needed
    if i18n.is_rtl(locale):
        doc = SimpleDocTemplate(
            buffer,
            pagesize=page_size,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch
        )
    else:
        doc = SimpleDocTemplate(
            buffer,
            pagesize=page_size,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch
        )
    
    story = []
    styles = create_localized_styles(locale, format)
    
    # ============================================
    # Title Section
    # ============================================
    title = event.get("title", "Event Schedule")
    story.append(Paragraph(title, styles['title']))
    
    # Event description
    if event.get("description"):
        story.append(Paragraph(event.get("description"), styles['body']))
        story.append(Spacer(1, 12))
    
    # ============================================
    # Event Details
    # ============================================
    event_details = []
    
    # Date and time
    starts_at = event.get("starts_at", "")
    ends_at = event.get("ends_at", "")
    if starts_at and ends_at:
        try:
            start_dt = datetime.fromisoformat(starts_at.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(ends_at.replace('Z', '+00:00'))
            
            # Format dates for locale
            date_str = i18n.format_datetime(start_dt, locale, event.get("timezone", "UTC"), format='full')
            date_str += " - "
            date_str += i18n.format_datetime(end_dt, locale, event.get("timezone", "UTC"), format='full')
            
            event_details.append([
                Paragraph("<b>" + i18n.get_translation_manager().get_translation("events.schedule.dates", locale, "Date/Time") + ":</b>", styles['body']),
                Paragraph(date_str, styles['body'])
            ])
        except:
            pass
    
    # Location
    if event.get("location"):
        event_details.append([
            Paragraph("<b>" + i18n.get_translation_manager().get_translation("events.schedule.location", locale, "Location") + ":</b>", styles['body']),
            Paragraph(event.get("location"), styles['body'])
        ])
    
    # Event type
    if event.get("event_type"):
        event_details.append([
            Paragraph("<b>" + i18n.get_translation_manager().get_translation("events.schedule.type", locale, "Type") + ":</b>", styles['body']),
            Paragraph(event.get("event_type"), styles['body'])
        ])
    
    # Format
    if event.get("format"):
        event_details.append([
            Paragraph("<b>" + i18n.get_translation_manager().get_translation("events.schedule.format", locale, "Format") + ":</b>", styles['body']),
            Paragraph(event.get("format"), styles['body'])
        ])
    
    if event_details:
        details_table = Table(event_details, colWidths=[1.2*inch, 4*inch])
        details_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#2c3e50')),
            ('ALIGN', (0, 0), (0, -1), TA_RIGHT if i18n.is_rtl(locale) else TA_LEFT),
            ('ALIGN', (1, 0), (1, -1), TA_LEFT if i18n.is_rtl(locale) else TA_LEFT),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        story.append(details_table)
        story.append(Spacer(1, 20))
    
    # Divider
    story.append(Spacer(1, 15))
    
    # ============================================
    # Conflict Warnings
    # ============================================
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
                                f"⚠ {s1['title']} & {s2['title']}: "
                                + i18n.get_translation_manager().get_translation(
                                    "events.schedule.conflict.speakers", 
                                    locale, 
                                    "Shared speakers"
                                )
                            )
                except:
                    pass
        
        if conflicts_found:
            story.append(Paragraph(
                "<b>⚠ " + i18n.get_translation_manager().get_translation(
                    "events.schedule.conflicts.title", 
                    locale, 
                    "Schedule Conflicts Detected"
                ) + "</b>", 
                styles['warning']
            ))
            for warning in conflict_warnings:
                story.append(Paragraph(warning, styles['warning']))
            story.append(Spacer(1, 15))
    
    # ============================================
    # Sessions
    # ============================================
    if include_sessions and event.get("sessions"):
        story.append(Paragraph(
            "📅 " + i18n.get_translation_manager().get_translation(
                "events.schedule.sessions.title", 
                locale, 
                "Sessions"
            ), 
            styles['header']
        ))
        
        # Table headers
        headers = [
            i18n.get_translation_manager().get_translation("events.schedule.time", locale, "Time"),
            i18n.get_translation_manager().get_translation("events.schedule.session", locale, "Session"),
            i18n.get_translation_manager().get_translation("events.schedule.type", locale, "Type"),
            i18n.get_translation_manager().get_translation("events.schedule.location", locale, "Location"),
            i18n.get_translation_manager().get_translation("events.schedule.speakers", locale, "Speakers")
        ]
        
        session_data = [headers]
        
        sorted_sessions = sorted(
            event.get("sessions", []),
            key=lambda x: x.get("starts_at", "")
        )
        
        for session in sorted_sessions:
            try:
                start_dt = datetime.fromisoformat(session["starts_at"].replace('Z', '+00:00'))
                end_dt = datetime.fromisoformat(session["ends_at"].replace('Z', '+00:00'))
                time_str = i18n.format_time(start_dt, locale, event.get("timezone", "UTC"), format='short')
                time_str += " - "
                time_str += i18n.format_time(end_dt, locale, event.get("timezone", "UTC"), format='short')
            except:
                time_str = "TBD"
            
            speakers_str = ", ".join(session.get("speakers", [])) or "TBD"
            
            session_data.append([
                Paragraph(time_str, styles['table_cell']),
                Paragraph(session.get("title", "Untitled"), styles['table_cell']),
                Paragraph(session.get("session_type", "N/A"), styles['table_cell']),
                Paragraph(session.get("location", "TBD"), styles['table_cell']),
                Paragraph(speakers_str[:50] + "..." if len(speakers_str) > 50 else speakers_str, styles['table_cell'])
            ])
        
        session_table = Table(
            session_data,
            colWidths=[1.2*inch, 2.2*inch, 0.8*inch, 1*inch, 1.2*inch] if not i18n.is_rtl(locale) else [1.2*inch, 1*inch, 0.8*inch, 2.2*inch, 1.2*inch],
            repeatRows=1
        )
        
        session_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), TA_CENTER),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        
        story.append(session_table)
        story.append(Spacer(1, 20))
    
    # ============================================
    # Activities
    # ============================================
    if include_activities and event.get("activities"):
        story.append(Paragraph(
            "🎯 " + i18n.get_translation_manager().get_translation(
                "events.schedule.activities.title", 
                locale, 
                "Activities"
            ), 
            styles['header']
        ))
        
        for activity in event.get("activities", []):
            story.append(Paragraph(
                f"• {activity.get('title', 'Untitled')}", 
                styles['body']
            ))
            if activity.get("description"):
                story.append(Paragraph(
                    activity.get("description"), 
                    styles['body']
                ))
            story.append(Spacer(1, 6))
        
        story.append(Spacer(1, 15))
    
    # ============================================
    # Speaker Details
    # ============================================
    if include_speakers:
        all_speakers = {}
        for session in event.get("sessions", []):
            for speaker_detail in session.get("speaker_details", []):
                if isinstance(speaker_detail, dict):
                    uid = speaker_detail.get("user_id")
                    if uid and uid not in all_speakers:
                        all_speakers[uid] = speaker_detail
        
        if all_speakers:
            story.append(Paragraph(
                "👥 " + i18n.get_translation_manager().get_translation(
                    "events.schedule.speakers.title", 
                    locale, 
                    "Featured Speakers"
                ), 
                styles['header']
            ))
            
            for uid, speaker in all_speakers.items():
                story.append(Paragraph(
                    f"<b>{speaker.get('name', 'Unknown')}</b>", 
                    styles['subtitle']
                ))
                if speaker.get('title'):
                    story.append(Paragraph(
                        speaker.get('title'), 
                        styles['body']
                    ))
                if speaker.get('bio'):
                    story.append(Paragraph(
                        speaker.get('bio')[:200] + "...", 
                        styles['body']
                    ))
                story.append(Spacer(1, 10))
    
    # ============================================
    # Footer
    # ============================================
    story.append(Spacer(1, 30))
    story.append(Paragraph("<hr/>", styles['body']))
    
    footer_text = i18n.get_translation_manager().get_translation(
        "events.schedule.generated", 
        locale, 
        "Generated on"
    ) + f" {datetime.now().strftime('%B %d, %Y at %I:%M %p')}"
    
    story.append(Paragraph(footer_text, styles['body']))
    
    # Build PDF
    doc.build(story)
    
    buffer.seek(0)
    
    # Determine filename
    filename = f"event-{event_id}-schedule-{locale}.pdf"
    
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
        }
    )


# ============================================================================
# Batch PDF Generation
# ============================================================================

@router.post("/events/batch/pdf")
async def generate_batch_pdf(
    event_ids: List[str],
    locale: Optional[str] = Query(DEFAULT_LOCALE, description="Locale code"),
    format: Optional[str] = Query("letter", description="Page format"),
    current_user: dict = Depends(get_current_user)
):
    """
    Generate a combined PDF for multiple events.
    
    Useful for creating comprehensive conference materials.
    """
    if not event_ids:
        raise HTTPException(
            status_code=400,
            detail="No event IDs provided"
        )
    
    if len(event_ids) > 50:
        raise HTTPException(
            status_code=400,
            detail="Too many events. Maximum 50 per request"
        )
    
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported locale: {locale}"
        )
    
    # Create combined PDF
    buffer = io.BytesIO()
    page_size = get_page_size(format)
    
    doc = SimpleDocTemplate(
        buffer,
        pagesize=page_size,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch
    )
    
    story = []
    styles = create_localized_styles(locale, format)
    
    # Title page
    story.append(Paragraph(
        i18n.get_translation_manager().get_translation(
            "events.batch.title", 
            locale, 
            "Conference Schedule"
        ), 
        styles['title']
    ))
    
    story.append(Spacer(1, 20))
    
    story.append(Paragraph(
        i18n.get_translation_manager().get_translation(
            "events.batch.subtitle", 
            locale, 
            "Combined schedule for selected events"
        ), 
        styles['subtitle']
    ))
    
    story.append(Spacer(1, 20))
    
    story.append(Paragraph(
        i18n.format_datetime(
            datetime.now(timezone.utc), 
            locale, 
            "UTC", 
            format='full'
        ), 
        styles['body']
    ))
    
    story.append(PageBreak())
    
    # Fetch and add each event
    for event_id in event_ids:
        event = await db.events.find_one({"id": event_id}, {"_id": 0})
        
        if not event:
            continue
        
        # Check authorization
        if (event.get("organizer_id") != current_user["id"] and 
            not current_user.get("is_admin") and
            not event.get("schedule_published")):
            continue
        
        # Add event title
        story.append(Paragraph(
            event.get("title", "Untitled Event"), 
            styles['title']
        ))
        
        story.append(Spacer(1, 12))
        
        # Add sessions
        if event.get("sessions"):
            headers = [
                i18n.get_translation_manager().get_translation("events.schedule.time", locale, "Time"),
                i18n.get_translation_manager().get_translation("events.schedule.session", locale, "Session"),
                i18n.get_translation_manager().get_translation("events.schedule.location", locale, "Location")
            ]
            
            session_data = [headers]
            
            sorted_sessions = sorted(
                event.get("sessions", []),
                key=lambda x: x.get("starts_at", "")
            )
            
            for session in sorted_sessions:
                try:
                    start_dt = datetime.fromisoformat(session["starts_at"].replace('Z', '+00:00'))
                    end_dt = datetime.fromisoformat(session["ends_at"].replace('Z', '+00:00'))
                    time_str = i18n.format_time(start_dt, locale, event.get("timezone", "UTC"), format='short')
                    time_str += " - "
                    time_str += i18n.format_time(end_dt, locale, event.get("timezone", "UTC"), format='short')
                except:
                    time_str = "TBD"
                
                session_data.append([
                    Paragraph(time_str, styles['table_cell']),
                    Paragraph(session.get("title", "Untitled"), styles['table_cell']),
                    Paragraph(session.get("location", "TBD"), styles['table_cell'])
                ])
            
            session_table = Table(
                session_data,
                colWidths=[1.5*inch, 3*inch, 1.5*inch],
                repeatRows=1
            )
            
            session_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), TA_CENTER),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
            ]))
            
            story.append(session_table)
        
        story.append(PageBreak())
    
    # Build PDF
    doc.build(story)
    
    buffer.seek(0)
    
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=batch-schedule-{locale}.pdf",
        }
    )


# ============================================================================
# PDF Template Management
# ============================================================================

@router.get("/i18n/pdf-templates")
async def list_pdf_templates(
    locale: Optional[str] = Query(None, description="Filter by locale")
):
    """
    List available PDF templates.
    """
    templates = [
        {
            "id": "standard",
            "name": "Standard Schedule",
            "description": "Basic event schedule with sessions and activities",
            "locales": SUPPORTED_LOCALES
        },
        {
            "id": "detailed",
            "name": "Detailed Schedule",
            "description": "Comprehensive schedule with speaker details and conflicts",
            "locales": SUPPORTED_LOCALES
        },
        {
            "id": "minimal",
            "name": "Minimal Schedule",
            "description": "Compact schedule with essential information only",
            "locales": SUPPORTED_LOCALES
        },
        {
            "id": "conference",
            "name": "Conference Program",
            "description": "Multi-day conference program format",
            "locales": SUPPORTED_LOCALES
        }
    ]
    
    if locale:
        if locale not in SUPPORTED_LOCALES:
            raise HTTPException(status_code=400, detail=f"Unsupported locale: {locale}")
    
    return {
        "templates": templates,
        "total": len(templates),
        "supported_locales": SUPPORTED_LOCALES
    }


@router.post("/events/{event_id}/schedule/pdf/preview")
async def preview_pdf(
    event_id: str,
    locale: Optional[str] = Query(DEFAULT_LOCALE, description="Locale code"),
    format: Optional[str] = Query("letter", description="Page format"),
    current_user: dict = Depends(get_current_user)
):
    """
    Preview PDF generation without downloading.
    Returns metadata about the generated PDF.
    """
    if locale not in SUPPORTED_LOCALES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported locale: {locale}"
        )
    
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check authorization
    if (event.get("organizer_id") != current_user["id"] and 
        not current_user.get("is_admin") and
        not event.get("schedule_published")):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Count items
    sessions = event.get("sessions", [])
    activities = event.get("activities", [])
    
    # Estimate page count
    pages = 1  # Title page
    pages += len(sessions) // 10 + 1 if sessions else 0
    pages += len(activities) // 15 + 1 if activities else 0
    
    return {
        "status": "success",
        "event_id": event_id,
        "locale": locale,
        "format": format,
        "is_rtl": i18n.is_rtl(locale),
        "direction": i18n.get_direction(locale),
        "estimated_pages": pages,
        "content_summary": {
            "sessions": len(sessions),
            "activities": len(activities),
            "speakers": len(set(
                s for session in sessions 
                for s in session.get("speakers", [])
            ))
        },
        "file_size_estimate": f"{pages * 50} - {pages * 100} KB"
    }