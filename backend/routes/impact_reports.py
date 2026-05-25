"""
Scheduled Impact Reports - Auto-generate and email monthly impact summaries
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from datetime import datetime, timezone, timedelta
from typing import List, Optional
import uuid
import os

from core.database import db
from core.auth import get_current_user

router = APIRouter(tags=["Impact Reports"])

RESEND_API_KEY = os.environ.get("RESEND_API_KEY")


def get_impact_report_html(
    room_title: str,
    report_period: str,
    metrics: dict,
    achievements: List[dict],
    contributors: List[dict],
    decisions: List[dict],
    next_steps: List[str],
    custom_note: str = ""
) -> str:
    """Generate HTML for monthly impact report"""
    
    # Build achievements section
    achievements_html = ""
    if achievements:
        items = "".join([
            f'''<div style="display: flex; align-items: flex-start; gap: 12px; padding: 12px 0; border-bottom: 1px solid #e5e7eb;">
                <span style="font-size: 24px;">{a.get("emoji", "🎯")}</span>
                <div>
                    <p style="font-weight: 600; color: #1e293b; margin: 0;">{a["title"]}</p>
                    <p style="color: #64748b; font-size: 14px; margin: 4px 0 0 0;">{a.get("description", "")}</p>
                </div>
            </div>'''
            for a in achievements[:5]
        ])
        achievements_html = f'''
        <div style="margin: 24px 0;">
            <h3 style="color: #1e3a5f; margin: 0 0 16px 0; font-size: 18px;">🏆 Key Achievements</h3>
            {items}
        </div>
        '''
    
    # Build contributors section
    contributors_html = ""
    if contributors:
        items = "".join([
            f'''<div style="display: flex; align-items: center; gap: 12px; padding: 8px 0;">
                <div style="width: 40px; height: 40px; border-radius: 50%; background: linear-gradient(135deg, #1e3a5f 0%, #3b82f6 100%); display: flex; align-items: center; justify-content: center; color: white; font-weight: 600;">
                    {c["name"][0]}
                </div>
                <div style="flex: 1;">
                    <p style="font-weight: 600; color: #1e293b; margin: 0;">{c["name"]}</p>
                    <p style="color: #64748b; font-size: 12px; margin: 0;">{c.get("contribution", "Active contributor")}</p>
                </div>
                <span style="background: #dbeafe; color: #1e40af; padding: 4px 12px; border-radius: 16px; font-size: 12px; font-weight: 600;">
                    {c.get("score", 0)} pts
                </span>
            </div>'''
            for c in contributors[:5]
        ])
        contributors_html = f'''
        <div style="margin: 24px 0;">
            <h3 style="color: #1e3a5f; margin: 0 0 16px 0; font-size: 18px;">⭐ Top Contributors</h3>
            {items}
        </div>
        '''
    
    # Build decisions section
    decisions_html = ""
    if decisions:
        items = "".join([
            f'''<div style="background: #f0fdf4; border-left: 4px solid #22c55e; padding: 12px; margin-bottom: 8px; border-radius: 0 8px 8px 0;">
                <p style="font-weight: 600; color: #166534; margin: 0;">✅ {d["title"]}</p>
                <p style="color: #15803d; font-size: 14px; margin: 4px 0 0 0;">Result: {d.get("result", "Approved")}</p>
            </div>'''
            for d in decisions[:5]
        ])
        decisions_html = f'''
        <div style="margin: 24px 0;">
            <h3 style="color: #1e3a5f; margin: 0 0 16px 0; font-size: 18px;">📋 Decisions Made</h3>
            {items}
        </div>
        '''
    
    # Build next steps section
    next_steps_html = ""
    if next_steps:
        items = "".join([
            f'<li style="padding: 6px 0; color: #475569;">{step}</li>'
            for step in next_steps[:5]
        ])
        next_steps_html = f'''
        <div style="margin: 24px 0;">
            <h3 style="color: #1e3a5f; margin: 0 0 16px 0; font-size: 18px;">🚀 Next Steps</h3>
            <ul style="margin: 0; padding-left: 20px;">{items}</ul>
        </div>
        '''
    
    # Custom note
    note_html = ""
    if custom_note:
        note_html = f'''
        <div style="background: #fef3c7; border-left: 4px solid #f59e0b; padding: 16px; margin: 24px 0; border-radius: 0 8px 8px 0;">
            <p style="color: #92400e; margin: 0; font-style: italic;">💬 {custom_note}</p>
        </div>
        '''
    
    return f'''
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: 'Manrope', 'Segoe UI', Arial, sans-serif; background-color: #f8fafc;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table width="650" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                    <!-- Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #1e3a5f 0%, #0f172a 100%); padding: 40px; text-align: center;">
                            <h1 style="color: #d4af37; margin: 0; font-size: 32px; font-weight: bold;">GCN</h1>
                            <p style="color: #94a3b8; margin: 8px 0 0 0; font-size: 14px;">Global Council of Nations</p>
                            <div style="margin-top: 24px;">
                                <span style="display: inline-block; background: linear-gradient(135deg, #d4af37 0%, #f59e0b 100%); color: #1e3a5f; padding: 8px 24px; border-radius: 24px; font-size: 14px; font-weight: 700;">
                                    📊 MONTHLY IMPACT REPORT
                                </span>
                            </div>
                        </td>
                    </tr>
                    
                    <!-- Title -->
                    <tr>
                        <td style="padding: 30px 40px 0 40px;">
                            <h2 style="color: #1e293b; margin: 0; font-size: 24px;">{room_title}</h2>
                            <p style="color: #64748b; margin: 8px 0 0 0;">{report_period}</p>
                        </td>
                    </tr>
                    
                    <!-- Metrics Grid -->
                    <tr>
                        <td style="padding: 30px 40px;">
                            <table width="100%" cellpadding="0" cellspacing="0">
                                <tr>
                                    <td width="25%" style="padding: 8px;">
                                        <div style="background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%); border-radius: 12px; padding: 20px; text-align: center;">
                                            <p style="color: #1e40af; font-size: 32px; font-weight: bold; margin: 0;">{metrics.get("people_reached", 0)}</p>
                                            <p style="color: #3b82f6; font-size: 12px; margin: 4px 0 0 0;">People Reached</p>
                                        </div>
                                    </td>
                                    <td width="25%" style="padding: 8px;">
                                        <div style="background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%); border-radius: 12px; padding: 20px; text-align: center;">
                                            <p style="color: #166534; font-size: 32px; font-weight: bold; margin: 0;">{metrics.get("tasks_completed", 0)}</p>
                                            <p style="color: #22c55e; font-size: 12px; margin: 4px 0 0 0;">Tasks Done</p>
                                        </div>
                                    </td>
                                    <td width="25%" style="padding: 8px;">
                                        <div style="background: linear-gradient(135deg, #faf5ff 0%, #f3e8ff 100%); border-radius: 12px; padding: 20px; text-align: center;">
                                            <p style="color: #7e22ce; font-size: 32px; font-weight: bold; margin: 0;">{metrics.get("decisions_made", 0)}</p>
                                            <p style="color: #a855f7; font-size: 12px; margin: 4px 0 0 0;">Decisions</p>
                                        </div>
                                    </td>
                                    <td width="25%" style="padding: 8px;">
                                        <div style="background: linear-gradient(135deg, #fefce8 0%, #fef9c3 100%); border-radius: 12px; padding: 20px; text-align: center;">
                                            <p style="color: #a16207; font-size: 32px; font-weight: bold; margin: 0;">${"{:,}".format(metrics.get("funds_mobilized", 0))}</p>
                                            <p style="color: #eab308; font-size: 12px; margin: 4px 0 0 0;">Funds Mobilized</p>
                                        </div>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Content Sections -->
                    <tr>
                        <td style="padding: 0 40px 30px 40px;">
                            {note_html}
                            {achievements_html}
                            {contributors_html}
                            {decisions_html}
                            {next_steps_html}
                        </td>
                    </tr>
                    
                    <!-- CTA Button -->
                    <tr>
                        <td style="padding: 0 40px 40px 40px; text-align: center;">
                            <a href="#" style="display: inline-block; background: linear-gradient(135deg, #1e3a5f 0%, #3b82f6 100%); color: white; padding: 16px 40px; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 16px;">
                                View Full Report
                            </a>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="background-color: #f8fafc; padding: 25px 40px; border-top: 1px solid #e2e8f0;">
                            <p style="color: #94a3b8; font-size: 12px; margin: 0; text-align: center;">
                                This is an automated monthly impact report from GCN.<br>
                                <a href="#" style="color: #64748b;">Manage report preferences</a>
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
'''


async def generate_impact_report(room_id: str, days: int = 30) -> dict:
    """Generate impact report data for a council room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        return None
    
    now = datetime.now(timezone.utc)
    period_start = now - timedelta(days=days)
    
    # Calculate period string
    report_period = f"{period_start.strftime('%B %d')} - {now.strftime('%B %d, %Y')}"
    
    # Get metrics
    metrics = room.get("impact_metrics", {})
    
    # Enhance with calculated data
    messages = room.get("messages", [])
    recent_messages = [
        m for m in messages 
        if m.get("created_at") and datetime.fromisoformat(m["created_at"].replace("Z", "+00:00")) > period_start
    ]
    
    # Count tasks completed
    tasks_completed = 0
    if room.get("action_plan") and room["action_plan"].get("phases"):
        for phase in room["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                if task.get("completed"):
                    tasks_completed += 1
    
    # Get decisions resolved
    decisions = room.get("decisions", [])
    resolved_decisions = [
        d for d in decisions
        if d.get("status") == "resolved"
    ]
    
    # Calculate contributor scores
    contributor_scores = {}
    for msg in recent_messages:
        name = msg.get("user_name", "Unknown")
        contributor_scores[name] = contributor_scores.get(name, 0) + 10
    
    top_contributors = sorted(
        [{"name": k, "score": v, "contribution": f"{v // 10} messages"} for k, v in contributor_scores.items()],
        key=lambda x: x["score"],
        reverse=True
    )[:5]
    
    # Generate achievements
    achievements = []
    if tasks_completed > 0:
        achievements.append({
            "emoji": "✅",
            "title": f"{tasks_completed} Tasks Completed",
            "description": "Team delivered on key action items"
        })
    if len(resolved_decisions) > 0:
        achievements.append({
            "emoji": "⚖️",
            "title": f"{len(resolved_decisions)} Decisions Reached",
            "description": "Consensus achieved on critical matters"
        })
    if len(recent_messages) > 50:
        achievements.append({
            "emoji": "💬",
            "title": "Active Engagement",
            "description": f"{len(recent_messages)} messages exchanged this period"
        })
    if metrics.get("funds_mobilized", 0) > 0:
        achievements.append({
            "emoji": "💰",
            "title": f"${metrics['funds_mobilized']:,} Mobilized",
            "description": "Resources secured for initiatives"
        })
    
    # Generate next steps
    next_steps = []
    # Get pending tasks
    if room.get("action_plan") and room["action_plan"].get("phases"):
        for phase in room["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                if not task.get("completed"):
                    next_steps.append(task.get("title", "Pending task"))
                    if len(next_steps) >= 5:
                        break
            if len(next_steps) >= 5:
                break
    
    # Get upcoming meetings
    upcoming_meetings = await db.council_room_meetings.find({
        "room_id": room_id,
        "status": "scheduled",
        "scheduled_time": {"$gte": now.isoformat()}
    }).sort("scheduled_time", 1).limit(3).to_list(3)
    
    for meeting in upcoming_meetings:
        next_steps.append(f"📅 {meeting.get('title', 'Scheduled meeting')}")
    
    enhanced_metrics = {
        "people_reached": metrics.get("people_reached", len(room.get("members", [])) * 10),
        "tasks_completed": tasks_completed,
        "decisions_made": len(resolved_decisions),
        "funds_mobilized": metrics.get("funds_mobilized", 0)
    }
    
    return {
        "room_id": room_id,
        "room_title": room.get("title", "Council Room"),
        "report_period": report_period,
        "metrics": enhanced_metrics,
        "achievements": achievements,
        "contributors": top_contributors,
        "decisions": [
            {"title": d.get("title", ""), "result": d.get("result", "Approved")}
            for d in resolved_decisions[:5]
        ],
        "next_steps": next_steps,
        "member_ids": [m["user_id"] for m in room.get("members", [])]
    }


async def send_impact_report(user: dict, report_data: dict, custom_note: str = ""):
    """Send impact report email to a user"""
    if not RESEND_API_KEY:
        logger.warning(f"Resend API key not configured, skipping report for {user.get('email')}")
        return
    
    try:
        import resend
        resend.api_key = RESEND_API_KEY
        
        html = get_impact_report_html(
            room_title=report_data["room_title"],
            report_period=report_data["report_period"],
            metrics=report_data["metrics"],
            achievements=report_data["achievements"],
            contributors=report_data["contributors"],
            decisions=report_data["decisions"],
            next_steps=report_data["next_steps"],
            custom_note=custom_note
        )
        
        resend.Emails.send({
            "from": "GCN <noreply@updates.emergent.sh>",
            "to": user["email"],
            "subject": f"📊 Monthly Impact Report: {report_data['room_title']}",
            "html": html
        })
        
        # Log the report
        await db.impact_report_logs.insert_one({
            "id": str(uuid.uuid4()),
            "room_id": report_data["room_id"],
            "user_id": user["id"],
            "user_email": user["email"],
            "report_period": report_data["report_period"],
            "sent_at": datetime.now(timezone.utc).isoformat()
        })
        
        logger.info(f"Impact report sent to {user['email']} for room {report_data['room_title']}")
        
    except Exception as e:
        logger.error(f"Failed to send impact report: {e}")


# ============== API ENDPOINTS ==============

@router.get("/council-rooms/{room_id}/impact-report/preview")
async def preview_impact_report(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Preview monthly impact report for a council room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    report_data = await generate_impact_report(room_id)
    if not report_data:
        raise HTTPException(status_code=400, detail="Could not generate report")
    
    # Remove member_ids from response
    report_data.pop("member_ids", None)
    
    return {"report": report_data}


@router.get("/council-rooms/{room_id}/impact-report/email-preview")
async def get_impact_report_email_preview(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Generate HTML preview of impact report email"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders can preview reports")
    
    report_data = await generate_impact_report(room_id)
    if not report_data:
        raise HTTPException(status_code=400, detail="Could not generate report")
    
    html = get_impact_report_html(
        room_title=report_data["room_title"],
        report_period=report_data["report_period"],
        metrics=report_data["metrics"],
        achievements=report_data["achievements"],
        contributors=report_data["contributors"],
        decisions=report_data["decisions"],
        next_steps=report_data["next_steps"]
    )
    
    return {
        "html": html,
        "preview_data": {
            "room_title": report_data["room_title"],
            "period": report_data["report_period"],
            "metrics": report_data["metrics"],
            "achievements_count": len(report_data["achievements"]),
            "contributors_count": len(report_data["contributors"])
        }
    }


@router.post("/council-rooms/{room_id}/impact-report/send")
async def send_impact_report_now(
    room_id: str,
    background_tasks: BackgroundTasks,
    data: dict = None,
    current_user: dict = Depends(get_current_user)
):
    """Send impact report to all members (leaders only)"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders can send reports")
    
    report_data = await generate_impact_report(room_id)
    if not report_data:
        raise HTTPException(status_code=400, detail="Could not generate report")
    
    custom_note = data.get("custom_note", "") if data else ""
    
    # Get members
    members = await db.users.find(
        {"id": {"$in": report_data["member_ids"]}},
        {"_id": 0, "id": 1, "email": 1, "full_name": 1}
    ).to_list(100)
    
    # Send to all members in background
    for member_user in members:
        background_tasks.add_task(send_impact_report, member_user, report_data, custom_note)
    
    return {"message": f"Impact report being sent to {len(members)} members"}


@router.get("/council-rooms/{room_id}/impact-report/history")
async def get_impact_report_history(
    room_id: str,
    limit: int = 10,
    current_user: dict = Depends(get_current_user)
):
    """Get history of sent impact reports"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    logs = await db.impact_report_logs.find(
        {"room_id": room_id},
        {"_id": 0}
    ).sort("sent_at", -1).limit(limit).to_list(limit)
    
    return {"history": logs}


# ============== AUTO-SEND CONFIGURATION ==============

@router.get("/council-rooms/{room_id}/impact-report/auto-config")
async def get_impact_report_auto_config(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get auto-send configuration for monthly impact reports"""
    room = await db.council_rooms.find_one(
        {"id": room_id}, 
        {"_id": 0, "members": 1, "digest_config": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    config = room.get("digest_config", {})
    
    return {
        "auto_impact_reports": config.get("auto_impact_reports", False),
        "impact_report_day": config.get("impact_report_day", 1),
        "impact_report_note": config.get("impact_report_note", "")
    }


@router.put("/council-rooms/{room_id}/impact-report/auto-config")
async def update_impact_report_auto_config(
    room_id: str,
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update auto-send configuration for monthly impact reports (leaders only)"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders can configure auto-send")
    
    # Validate day of month
    impact_report_day = data.get("impact_report_day", 1)
    if not isinstance(impact_report_day, int) or impact_report_day < 1 or impact_report_day > 28:
        raise HTTPException(status_code=400, detail="Day must be between 1 and 28")
    
    # Update config
    update_fields = {
        "digest_config.auto_impact_reports": data.get("auto_impact_reports", False),
        "digest_config.impact_report_day": impact_report_day,
        "digest_config.impact_report_note": data.get("impact_report_note", "")
    }
    
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$set": update_fields}
    )
    
    return {
        "message": "Auto-send configuration updated",
        "auto_impact_reports": data.get("auto_impact_reports", False),
        "impact_report_day": impact_report_day
    }


# ============== CALENDAR VIEW ==============

@router.get("/impact-reports/calendar")
async def get_impact_report_calendar(
    current_user: dict = Depends(get_current_user)
):
    """
    Get calendar view of all impact report schedules for rooms the user is a member of.
    Returns a list of rooms with their auto-send configurations for calendar display.
    """
    # Get all council rooms where user is a member
    rooms = await db.council_rooms.find(
        {"members.user_id": current_user["id"]},
        {"_id": 0, "id": 1, "title": 1, "digest_config": 1, "members": 1}
    ).to_list(100)
    
    calendar_data = []
    
    for room in rooms:
        config = room.get("digest_config", {})
        auto_enabled = config.get("auto_impact_reports", False)
        send_day = config.get("impact_report_day", 1)
        
        # Check user's role in this room
        member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
        user_role = member.get("role", "contributor") if member else "contributor"
        is_leader = user_role in ["leader", "facilitator"]
        
        calendar_data.append({
            "room_id": room["id"],
            "room_title": room.get("title", "Untitled Room"),
            "auto_enabled": auto_enabled,
            "send_day": send_day,
            "user_role": user_role,
            "is_leader": is_leader
        })
    
    # Sort by send_day for calendar view
    calendar_data.sort(key=lambda x: (not x["auto_enabled"], x["send_day"]))
    
    # Get upcoming dates for the next 3 months
    import calendar
    now = datetime.now(timezone.utc)
    upcoming_dates = []
    
    for month_offset in range(3):
        target_month = now.month + month_offset
        target_year = now.year
        
        # Handle year rollover
        while target_month > 12:
            target_month -= 12
            target_year += 1
        
        _, last_day = calendar.monthrange(target_year, target_month)
        
        for room in calendar_data:
            if room["auto_enabled"]:
                # Adjust day if it exceeds month's days
                actual_day = min(room["send_day"], last_day)
                scheduled_date = datetime(target_year, target_month, actual_day, tzinfo=timezone.utc)
                
                # Only include future dates
                if scheduled_date > now:
                    upcoming_dates.append({
                        "date": scheduled_date.strftime("%Y-%m-%d"),
                        "room_id": room["room_id"],
                        "room_title": room["room_title"],
                        "day": actual_day
                    })
    
    # Sort upcoming dates chronologically
    upcoming_dates.sort(key=lambda x: x["date"])
    
    return {
        "rooms": calendar_data,
        "upcoming": upcoming_dates[:20],  # Limit to next 20 scheduled reports
        "summary": {
            "total_rooms": len(calendar_data),
            "auto_enabled_count": sum(1 for r in calendar_data if r["auto_enabled"]),
            "leader_rooms_count": sum(1 for r in calendar_data if r["is_leader"])
        }
    }


@router.get("/impact-reports/reminders")
async def get_upcoming_reminders(
    current_user: dict = Depends(get_current_user)
):
    """
    Get upcoming reminder dates for rooms where user is a leader.
    Shows which reports will trigger reminder emails in the next 7 days.
    """
    import calendar as cal_module
    
    now = datetime.now(timezone.utc)
    
    # Get rooms where user is a leader/facilitator
    rooms = await db.council_rooms.find(
        {
            "members": {
                "$elemMatch": {
                    "user_id": current_user["id"],
                    "role": {"$in": ["leader", "facilitator"]}
                }
            },
            "digest_config.auto_impact_reports": True
        },
        {"_id": 0, "id": 1, "title": 1, "digest_config": 1}
    ).to_list(100)
    
    reminders = []
    
    for room in rooms:
        config = room.get("digest_config", {})
        send_day = config.get("impact_report_day", 1)
        
        # Check next 3 months for reminder dates (3 days before send_day)
        for month_offset in range(3):
            target_month = now.month + month_offset
            target_year = now.year
            
            while target_month > 12:
                target_month -= 12
                target_year += 1
            
            _, last_day = cal_module.monthrange(target_year, target_month)
            actual_send_day = min(send_day, last_day)
            
            # Reminder is 3 days before send day
            reminder_day = actual_send_day - 3
            if reminder_day < 1:
                # Reminder falls in previous month
                prev_month = target_month - 1
                prev_year = target_year
                if prev_month < 1:
                    prev_month = 12
                    prev_year -= 1
                _, prev_last_day = cal_module.monthrange(prev_year, prev_month)
                reminder_day = prev_last_day + reminder_day
                reminder_date = datetime(prev_year, prev_month, reminder_day, tzinfo=timezone.utc)
            else:
                reminder_date = datetime(target_year, target_month, reminder_day, tzinfo=timezone.utc)
            
            send_date = datetime(target_year, target_month, actual_send_day, tzinfo=timezone.utc)
            
            # Only include future reminders within next 30 days
            if reminder_date > now and (reminder_date - now).days <= 30:
                reminders.append({
                    "room_id": room["id"],
                    "room_title": room.get("title", "Council Room"),
                    "reminder_date": reminder_date.strftime("%Y-%m-%d"),
                    "send_date": send_date.strftime("%Y-%m-%d"),
                    "days_until_reminder": (reminder_date - now).days,
                    "days_until_send": (send_date - now).days
                })
    
    # Sort by reminder date
    reminders.sort(key=lambda x: x["reminder_date"])
    
    return {
        "reminders": reminders[:10],
        "total_upcoming": len(reminders)
    }


# ============== SNOOZE FUNCTIONALITY ==============

@router.post("/council-rooms/{room_id}/impact-report/snooze")
async def snooze_impact_report(
    room_id: str,
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """
    Snooze the auto-send of impact report by 1-2 days.
    Only leaders/facilitators can snooze. Creates a temporary override.
    """
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "digest_config": 1, "title": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders can snooze reports")
    
    # Validate snooze days (1-2 days)
    snooze_days = data.get("snooze_days", 1)
    if not isinstance(snooze_days, int) or snooze_days < 1 or snooze_days > 2:
        raise HTTPException(status_code=400, detail="Snooze must be 1 or 2 days")
    
    config = room.get("digest_config", {})
    if not config.get("auto_impact_reports"):
        raise HTTPException(status_code=400, detail="Auto-send not enabled for this room")
    
    now = datetime.now(timezone.utc)
    
    # Calculate new send date (original send day + snooze days for this month)
    original_send_day = config.get("impact_report_day", 1)
    new_send_day = min(original_send_day + snooze_days, 28)  # Cap at 28
    
    # Create snooze record for this month
    snooze_record = {
        "id": str(uuid.uuid4()),
        "room_id": room_id,
        "original_send_day": original_send_day,
        "snoozed_to_day": new_send_day,
        "snooze_days": snooze_days,
        "month": now.month,
        "year": now.year,
        "snoozed_by": current_user["id"],
        "snoozed_by_name": current_user.get("full_name", "Unknown"),
        "created_at": now.isoformat(),
        "expires_at": datetime(now.year, now.month + 1 if now.month < 12 else 1, 
                               1, tzinfo=timezone.utc).isoformat()  # Expires at start of next month
    }
    
    # Check if already snoozed this month
    existing_snooze = await db.impact_report_snoozes.find_one({
        "room_id": room_id,
        "month": now.month,
        "year": now.year
    })
    
    if existing_snooze:
        raise HTTPException(status_code=400, detail="Report already snoozed this month")
    
    await db.impact_report_snoozes.insert_one(snooze_record)
    
    return {
        "message": f"Impact report snoozed by {snooze_days} day(s)",
        "original_send_day": original_send_day,
        "new_send_day": new_send_day,
        "snooze_id": snooze_record["id"]
    }


@router.get("/council-rooms/{room_id}/impact-report/snooze-status")
async def get_snooze_status(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get current snooze status for a room's impact report"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    now = datetime.now(timezone.utc)
    
    snooze = await db.impact_report_snoozes.find_one(
        {"room_id": room_id, "month": now.month, "year": now.year},
        {"_id": 0}
    )
    
    if snooze:
        return {
            "is_snoozed": True,
            "original_send_day": snooze.get("original_send_day"),
            "snoozed_to_day": snooze.get("snoozed_to_day"),
            "snooze_days": snooze.get("snooze_days"),
            "snoozed_by": snooze.get("snoozed_by_name"),
            "snoozed_at": snooze.get("created_at")
        }
    
    return {"is_snoozed": False}


@router.delete("/council-rooms/{room_id}/impact-report/snooze")
async def cancel_snooze(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Cancel a snooze and restore original send date"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders can cancel snooze")
    
    now = datetime.now(timezone.utc)
    
    result = await db.impact_report_snoozes.delete_one({
        "room_id": room_id,
        "month": now.month,
        "year": now.year
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="No active snooze found")
    
    return {"message": "Snooze cancelled, report will send on original date"}
