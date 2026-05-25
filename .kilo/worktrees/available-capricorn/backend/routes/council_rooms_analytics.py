"""
Council Rooms Analytics Routes
Participation metrics, engagement scores, progress reports, and export functionality
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone, timedelta
from typing import Optional, List
import uuid

from core.database import db
from core.auth import get_current_user

router = APIRouter(tags=["Council Rooms Analytics"])


# ============== PARTICIPATION METRICS ==============

@router.get("/council-rooms/{room_id}/analytics/participation")
async def get_participation_metrics(
    room_id: str,
    period: str = "weekly",
    current_user: dict = Depends(get_current_user)
):
    """Get participation metrics for all members in a council room"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get all members
    member_ids = [m["user_id"] for m in room.get("members", [])]
    members = await db.users.find(
        {"id": {"$in": member_ids}},
        {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
    ).to_list(100)
    
    # Calculate date range based on period
    now = datetime.now(timezone.utc)
    if period == "daily":
        start_date = now - timedelta(days=1)
    elif period == "weekly":
        start_date = now - timedelta(weeks=1)
    elif period == "monthly":
        start_date = now - timedelta(days=30)
    else:
        start_date = now - timedelta(weeks=1)
    
    # Get messages in date range
    messages_count = {}
    for user_id in member_ids:
        count = await db.council_rooms.count_documents({
            "id": room_id,
            "messages.user_id": user_id,
            "messages.created_at": {"$gte": start_date.isoformat()}
        })
        messages_count[user_id] = count
    
    # Get tasks completed
    room_data = await db.council_rooms.find_one(
        {"id": room_id},
        {"_id": 0, "action_plan.phases.tasks": 1}
    )
    tasks_completed = {}
    if room_data and room_data.get("action_plan", {}).get("phases"):
        for phase in room_data["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                if task.get("completed") and task.get("completed_at"):
                    completed_at = datetime.fromisoformat(task["completed_at"].replace("Z", "+00:00"))
                    if completed_at >= start_date:
                        assigned_to = task.get("assigned_to")
                        if assigned_to:
                            tasks_completed[assigned_to] = tasks_completed.get(assigned_to, 0) + 1
    
    # Get decisions voted
    decisions_voted = {}
    if room_data and room_data.get("decisions"):
        for decision in room_data.get("decisions", []):
            for vote in decision.get("votes", []):
                voter_id = vote.get("user_id")
                if voter_id and vote.get("created_at"):
                    voted_at = datetime.fromisoformat(vote["created_at"].replace("Z", "+00:00"))
                    if voted_at >= start_date:
                        decisions_voted[voter_id] = decisions_voted.get(voter_id, 0) + 1
    
    # Build participation metrics
    metrics = []
    for member in members:
        user_id = member["id"]
        metrics.append({
            "user_id": user_id,
            "user_name": member.get("full_name", "Unknown"),
            "avatar_url": member.get("avatar_url"),
            "messages_sent": messages_count.get(user_id, 0),
            "tasks_completed": tasks_completed.get(user_id, 0),
            "decisions_voted": decisions_voted.get(user_id, 0),
            "period": period
        })
    
    # Sort by total activity
    metrics.sort(key=lambda x: x["messages_sent"] + x["tasks_completed"] + x["decisions_voted"], reverse=True)
    
    return {"participation_metrics": metrics, "period": period, "start_date": start_date.isoformat()}


@router.get("/council-rooms/{room_id}/analytics/member/{user_id}")
async def get_member_analytics(
    room_id: str,
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get detailed analytics for a specific member"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get user info
    user = await db.users.find_one(
        {"id": user_id},
        {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1, "email": 1}
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get member role in room
    member_data = next((m for m in room.get("members", []) if m["user_id"] == user_id), None)
    
    # Get room data for detailed stats
    room_data = await db.council_rooms.find_one(
        {"id": room_id},
        {"_id": 0, "messages": 1, "decisions": 1, "action_plan": 1, "created_at": 1}
    )
    
    # Calculate all-time stats
    messages_sent = 0
    if room_data and room_data.get("messages"):
        messages_sent = sum(1 for m in room_data["messages"] if m.get("user_id") == user_id)
    
    decisions_voted = 0
    if room_data and room_data.get("decisions"):
        for decision in room_data.get("decisions", []):
            for vote in decision.get("votes", []):
                if vote.get("user_id") == user_id:
                    decisions_voted += 1
    
    tasks_completed = 0
    tasks_assigned = 0
    if room_data and room_data.get("action_plan", {}).get("phases"):
        for phase in room_data["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                if task.get("assigned_to") == user_id:
                    tasks_assigned += 1
                    if task.get("completed"):
                        tasks_completed += 1
    
    # Calculate join date
    joined_at = member_data.get("joined_at") if member_data else room_data.get("created_at")
    
    return {
        "user_id": user_id,
        "user_name": user.get("full_name"),
        "avatar_url": user.get("avatar_url"),
        "role": member_data.get("role") if member_data else "unknown",
        "joined_at": joined_at,
        "stats": {
            "messages_sent": messages_sent,
            "decisions_voted": decisions_voted,
            "tasks_assigned": tasks_assigned,
            "tasks_completed": tasks_completed,
            "completion_rate": round((tasks_completed / tasks_assigned * 100), 1) if tasks_assigned > 0 else 0
        }
    }


# ============== ENGAGEMENT SCORES ==============

@router.get("/council-rooms/{room_id}/analytics/engagement")
async def get_engagement_scores(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get engagement scores for all members in a council room"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get room data for calculations
    room_data = await db.council_rooms.find_one(
        {"id": room_id},
        {"_id": 0, "messages": 1, "decisions": 1, "action_plan": 1, "members": 1, "meetings": 1}
    )
    
    if not room_data:
        raise HTTPException(status_code=404, detail="Room not found")
    
    members = room_data.get("members", [])
    
    # Calculate engagement scores
    engagement_scores = []
    
    for member in members:
        user_id = member.get("user_id")
        
        # Get user info
        user = await db.users.find_one(
            {"id": user_id},
            {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
        )
        
        # Message frequency (weight: 0.2)
        messages = room_data.get("messages", [])
        message_count = sum(1 for m in messages if m.get("user_id") == user_id)
        message_score = min(message_count * 2, 20)  # Max 20 points
        
        # Task completion rate (weight: 0.25)
        action_plan = room_data.get("action_plan", {})
        assigned_tasks = 0
        completed_tasks = 0
        if action_plan.get("phases"):
            for phase in action_plan["phases"]:
                for task in phase.get("tasks", []):
                    if task.get("assigned_to") == user_id:
                        assigned_tasks += 1
                        if task.get("completed"):
                            completed_tasks += 1
        
        task_score = 25 if assigned_tasks == 0 else (completed_tasks / assigned_tasks) * 25
        
        # Voting participation (weight: 0.1)
        decisions = room_data.get("decisions", [])
        votes_cast = 0
        for decision in decisions:
            for vote in decision.get("votes", []):
                if vote.get("user_id") == user_id:
                    votes_cast += 1
        
        vote_score = min(votes_cast * 2, 10)  # Max 10 points
        
        # Discussion participation (weight: 0.2)
        # Simplified - count messages as proxy
        discussion_score = min(message_count, 20)  # Max 20 points
        
        # Meeting attendance (weight: 0.15)
        meetings = room_data.get("meetings", [])
        attended_meetings = 0
        total_meetings = len(meetings)
        for meeting in meetings:
            if user_id in meeting.get("attendees", []):
                attended_meetings += 1
        
        meeting_score = 15 if total_meetings == 0 else (attended_meetings / total_meetings) * 15
        
        # Resource sharing (weight: 0.1)
        # Could add more collection, but simplified for now
        resource_score = 10  # Default, could be enhanced
        
        # Calculate total score
        total_score = message_score + task_score + vote_score + discussion_score + meeting_score + resource_score
        
        # Determine trend (simplified - based on recent activity)
        # Could be enhanced with historical data
        trend = "stable"
        
        engagement_scores.append({
            "user_id": user_id,
            "user_name": user.get("full_name", "Unknown") if user else "Unknown",
            "avatar_url": user.get("avatar_url") if user else None,
            "role": member.get("role"),
            "score": round(total_score, 1),
            "trend": trend,
            "breakdown": {
                "messages": round(message_score, 1),
                "tasks": round(task_score, 1),
                "voting": round(vote_score, 1),
                "discussions": round(discussion_score, 1),
                "meetings": round(meeting_score, 1),
                "resources": round(resource_score, 1)
            }
        })
    
    # Sort by score descending
    engagement_scores.sort(key=lambda x: x["score"], reverse=True)
    
    return {"engagement_scores": engagement_scores}


# ============== PROGRESS REPORTS ==============

@router.get("/council-rooms/{room_id}/analytics/progress")
async def get_progress_report(
    room_id: str,
    period_start: Optional[str] = None,
    period_end: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get progress report for a council room"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Set default period (last 30 days)
    now = datetime.now(timezone.utc)
    if period_end:
        end_date = datetime.fromisoformat(period_end.replace("Z", "+00:00"))
    else:
        end_date = now
    
    if period_start:
        start_date = datetime.fromisoformat(period_start.replace("Z", "+00:00"))
    else:
        start_date = end_date - timedelta(days=30)
    
    # Get room data
    room_data = await db.council_rooms.find_one(
        {"id": room_id},
        {"_id": 0, "title": 1, "action_plan": 1, "decisions": 1, "milestones": 1, "members": 1}
    )
    
    if not room_data:
        raise HTTPException(status_code=404, detail="Room not found")
    
    # Calculate tasks summary
    total_tasks = 0
    completed_tasks = 0
    in_progress_tasks = 0
    blocked_tasks = 0
    
    if room_data.get("action_plan", {}).get("phases"):
        for phase in room_data["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                total_tasks += 1
                status = task.get("status", "pending")
                if task.get("completed"):
                    completed_tasks += 1
                elif status == "in_progress":
                    in_progress_tasks += 1
                elif status == "blocked":
                    blocked_tasks += 1
    
    # Get member contributions
    member_contributions = []
    members = room_data.get("members", [])
    
    for member in members:
        user_id = member.get("user_id")
        user = await db.users.find_one(
            {"id": user_id},
            {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
        )
        
        # Count contributions in period (simplified - would need more detailed tracking)
        member_contributions.append({
            "user_id": user_id,
            "user_name": user.get("full_name", "Unknown") if user else "Unknown",
            "avatar_url": user.get("avatar_url") if user else None,
            "tasks_completed": 0,  # Would need detailed tracking
            "messages_sent": 0,   # Would need detailed tracking
            "votes_cast": 0       # Would need detailed tracking
        })
    
    # Get milestones achieved in period
    milestones_achieved = []
    if room_data.get("milestones"):
        for milestone in room_data["milestones"]:
            if milestone.get("status") == "completed" and milestone.get("completed_at"):
                completed_at = datetime.fromisoformat(milestone["completed_at"].replace("Z", "+00:00"))
                if start_date <= completed_at <= end_date:
                    milestones_achieved.append(milestone.get("id"))
    
    # Calculate overall progress percentage
    overall_progress = round((completed_tasks / total_tasks * 100), 1) if total_tasks > 0 else 0
    
    report = {
        "room_id": room_id,
        "room_title": room_data.get("title"),
        "period_start": start_date.isoformat(),
        "period_end": end_date.isoformat(),
        "generated_at": now.isoformat(),
        "tasks_summary": {
            "total": total_tasks,
            "completed": completed_tasks,
            "in_progress": in_progress_tasks,
            "blocked": blocked_tasks
        },
        "member_contributions": member_contributions,
        "milestones_achieved": milestones_achieved,
        "overall_progress": overall_progress
    }
    
    return report


# ============== EXPORT FUNCTIONALITY ==============

@router.get("/council-rooms/{room_id}/analytics/export")
async def export_council_room_report(
    room_id: str,
    format: str = "json",
    current_user: dict = Depends(get_current_user)
):
    """Export council room report in various formats"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get full room data
    room_data = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    
    if not room_data:
        raise HTTPException(status_code=404, detail="Room not found")
    
    # Calculate summary statistics
    total_tasks = 0
    completed_tasks = 0
    if room_data.get("action_plan", {}).get("phases"):
        for phase in room_data["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                total_tasks += 1
                if task.get("completed"):
                    completed_tasks += 1
    
    total_messages = len(room_data.get("messages", []))
    total_decisions = len(room_data.get("decisions", []))
    total_milestones = len(room_data.get("milestones", []))
    completed_milestones = sum(1 for m in room_data.get("milestones", []) if m.get("status") == "completed")
    
    # Prepare export data
    export_data = {
        "room_info": {
            "id": room_data.get("id"),
            "title": room_data.get("title"),
            "description": room_data.get("description"),
            "objective": room_data.get("objective"),
            "status": room_data.get("status"),
            "created_at": room_data.get("created_at"),
            "created_by": room_data.get("created_by")
        },
        "summary": {
            "total_members": len(room_data.get("members", [])),
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "task_completion_rate": round((completed_tasks / total_tasks * 100), 1) if total_tasks > 0 else 0,
            "total_messages": total_messages,
            "total_decisions": total_decisions,
            "total_milestones": total_milestones,
            "completed_milestones": completed_milestones
        },
        "action_plan": room_data.get("action_plan"),
        "decisions": room_data.get("decisions"),
        "milestones": room_data.get("milestones"),
        "members": [
            {
                "user_id": m.get("user_id"),
                "role": m.get("role"),
                "joined_at": m.get("joined_at")
            } for m in room_data.get("members", [])
        ],
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "exported_by": current_user.get("id")
    }
    
    if format == "csv":
        # For CSV, we'd return a simplified format
        # In production, use proper CSV generation
        return {
            "format": "csv",
            "data": export_data,
            "note": "CSV export would be generated here. JSON format provided for now."
        }
    
    return {
        "format": "json",
        "data": export_data
    }


# ============== DASHBOARD SUMMARY ==============

@router.get("/council-rooms/{room_id}/analytics/dashboard")
async def get_council_room_dashboard(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a summary dashboard for the council room"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get room data
    room_data = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    
    if not room_data:
        raise HTTPException(status_code=404, detail="Room not found")
    
    # Calculate overview stats
    total_tasks = 0
    completed_tasks = 0
    overdue_tasks = 0
    
    now = datetime.now(timezone.utc)
    
    if room_data.get("action_plan", {}).get("phases"):
        for phase in room_data["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                total_tasks += 1
                if task.get("completed"):
                    completed_tasks += 1
                elif task.get("due_date"):
                    due_date = datetime.fromisoformat(task["due_date"].replace("Z", "+00:00"))
                    if due_date < now:
                        overdue_tasks += 1
    
    # Get upcoming meetings (next 7 days)
    upcoming_meetings = []
    if room_data.get("meetings"):
        for meeting in room_data["meetings"]:
            if meeting.get("scheduled_at"):
                scheduled = datetime.fromisoformat(meeting["scheduled_at"].replace("Z", "+00:00"))
                if scheduled > now and scheduled <= now + timedelta(days=7):
                    upcoming_meetings.append({
                        "id": meeting.get("id"),
                        "title": meeting.get("title"),
                        "scheduled_at": meeting.get("scheduled_at")
                    })
    
    # Get recent milestones
    recent_milestones = []
    if room_data.get("milestones"):
        for milestone in room_data["milestones"]:
            if milestone.get("status") == "completed":
                recent_milestones.append({
                    "id": milestone.get("id"),
                    "title": milestone.get("title"),
                    "completed_at": milestone.get("completed_at")
                })
    
    # Get top contributors (simplified)
    top_contributors = []
    member_ids = [m["user_id"] for m in room_data.get("members", [])]
    if room_data.get("messages"):
        message_counts = {}
        for msg in room_data["messages"]:
            user_id = msg.get("user_id")
            if user_id:
                message_counts[user_id] = message_counts.get(user_id, 0) + 1
        
        sorted_users = sorted(message_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        for user_id, count in sorted_users:
            user = await db.users.find_one({"id": user_id}, {"_id": 0, "full_name": 1, "avatar_url": 1})
            if user:
                top_contributors.append({
                    "user_id": user_id,
                    "user_name": user.get("full_name"),
                    "avatar_url": user.get("avatar_url"),
                    "messages": count
                })
    
    return {
        "room_id": room_id,
        "room_title": room_data.get("title"),
        "overview": {
            "total_members": len(room_data.get("members", [])),
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "overdue_tasks": overdue_tasks,
            "progress_percentage": round((completed_tasks / total_tasks * 100), 1) if total_tasks > 0 else 0,
            "total_messages": len(room_data.get("messages", [])),
            "total_decisions": len(room_data.get("decisions", [])),
            "active_milestones": sum(1 for m in room_data.get("milestones", []) if m.get("status") == "in_progress")
        },
        "upcoming_meetings": upcoming_meetings[:5],
        "recent_milestones": recent_milestones[:3],
        "top_contributors": top_contributors,
        "generated_at": now.isoformat()
    }