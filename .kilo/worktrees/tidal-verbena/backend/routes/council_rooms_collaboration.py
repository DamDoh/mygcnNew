"""
Council Rooms Enhanced Collaboration Features
- Resource Library (shared documents, links, files)
- Commitment Tracker (accountability for promises)
- Meeting Scheduler
- Progress Reports
- Milestone Celebrations
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone, timedelta
from typing import Optional, List
import uuid

from core.database import db
from core.auth import get_current_user
from core.gamification import award_points

router = APIRouter(tags=["Council Rooms Collaboration"])


# ============== RESOURCE LIBRARY ==============

@router.post("/council-rooms/{room_id}/resources")
async def add_resource(
    room_id: str,
    resource_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a resource to the Council Room library"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    resource_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    resource = {
        "id": resource_id,
        "room_id": room_id,
        "title": resource_data.get("title"),
        "description": resource_data.get("description", ""),
        "resource_type": resource_data.get("resource_type", "link"),  # link, document, image, video, research
        "url": resource_data.get("url"),
        "file_path": resource_data.get("file_path"),
        "tags": resource_data.get("tags", []),
        "category": resource_data.get("category", "general"),  # research, policy, media, template, reference
        "added_by": current_user["id"],
        "added_by_name": current_user["full_name"],
        "added_at": now,
        "views": 0,
        "downloads": 0,
        "pinned": False
    }
    
    await db.council_room_resources.insert_one(resource)
    
    # Award points for contributing
    await award_points(current_user["id"], "resource_shared", 10)
    
    return {k: v for k, v in resource.items() if k != "_id"}


@router.get("/council-rooms/{room_id}/resources")
async def get_resources(
    room_id: str,
    category: Optional[str] = None,
    resource_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get all resources in a Council Room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    query = {"room_id": room_id}
    if category:
        query["category"] = category
    if resource_type:
        query["resource_type"] = resource_type
    
    resources = await db.council_room_resources.find(
        query,
        {"_id": 0}
    ).sort([("pinned", -1), ("added_at", -1)]).to_list(100)
    
    return {"resources": resources}


@router.patch("/council-rooms/{room_id}/resources/{resource_id}/pin")
async def toggle_pin_resource(
    room_id: str,
    resource_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Pin/unpin a resource"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Only leader/facilitator can pin
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can pin resources")
    
    resource = await db.council_room_resources.find_one({"id": resource_id})
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    
    new_pinned = not resource.get("pinned", False)
    await db.council_room_resources.update_one(
        {"id": resource_id},
        {"$set": {"pinned": new_pinned}}
    )
    
    return {"pinned": new_pinned}


@router.delete("/council-rooms/{room_id}/resources/{resource_id}")
async def delete_resource(
    room_id: str,
    resource_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a resource"""
    resource = await db.council_room_resources.find_one({"id": resource_id})
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    
    # Only the person who added it or a leader can delete
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    
    if resource["added_by"] != current_user["id"] and (not member or member["role"] != "leader"):
        raise HTTPException(status_code=403, detail="Cannot delete this resource")
    
    await db.council_room_resources.delete_one({"id": resource_id})
    return {"message": "Resource deleted"}


# ============== COMMITMENT TRACKER ==============

@router.post("/council-rooms/{room_id}/commitments")
async def create_commitment(
    room_id: str,
    commitment_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a new commitment/promise"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    commitment_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    commitment = {
        "id": commitment_id,
        "room_id": room_id,
        "title": commitment_data.get("title"),
        "description": commitment_data.get("description", ""),
        "commitment_type": commitment_data.get("commitment_type", "action"),  # action, resource, connection, funding
        "owner_id": commitment_data.get("owner_id", current_user["id"]),
        "owner_name": commitment_data.get("owner_name", current_user["full_name"]),
        "accountability_partner_id": commitment_data.get("accountability_partner_id"),
        "deadline": commitment_data.get("deadline"),
        "priority": commitment_data.get("priority", "medium"),  # high, medium, low
        "status": "active",  # active, completed, overdue, cancelled
        "progress": 0,  # 0-100
        "updates": [],
        "created_by": current_user["id"],
        "created_at": now,
        "completed_at": None
    }
    
    await db.council_room_commitments.insert_one(commitment)
    
    return {k: v for k, v in commitment.items() if k != "_id"}


@router.get("/council-rooms/{room_id}/commitments")
async def get_commitments(
    room_id: str,
    status: Optional[str] = None,
    owner_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get all commitments in a Council Room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    query = {"room_id": room_id}
    if status:
        query["status"] = status
    if owner_id:
        query["owner_id"] = owner_id
    
    commitments = await db.council_room_commitments.find(
        query,
        {"_id": 0}
    ).sort([("priority", 1), ("deadline", 1)]).to_list(100)
    
    # Check for overdue commitments
    now = datetime.now(timezone.utc)
    for c in commitments:
        if c.get("deadline") and c["status"] == "active":
            try:
                deadline_str = c["deadline"]
                # Handle various datetime formats
                if "T" in deadline_str:
                    deadline = datetime.fromisoformat(deadline_str.replace("Z", "+00:00"))
                else:
                    # Date only format (YYYY-MM-DD)
                    deadline = datetime.strptime(deadline_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                
                # Ensure deadline is timezone-aware
                if deadline.tzinfo is None:
                    deadline = deadline.replace(tzinfo=timezone.utc)
                
                if deadline < now:
                    c["status"] = "overdue"
            except (ValueError, TypeError):
                # Skip if deadline format is invalid
                pass
    
    return {"commitments": commitments}


@router.patch("/council-rooms/{room_id}/commitments/{commitment_id}")
async def update_commitment(
    room_id: str,
    commitment_id: str,
    update_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update commitment progress or status"""
    commitment = await db.council_room_commitments.find_one({"id": commitment_id})
    if not commitment:
        raise HTTPException(status_code=404, detail="Commitment not found")
    
    # Only owner or leader can update
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    
    if commitment["owner_id"] != current_user["id"] and (not member or member["role"] != "leader"):
        raise HTTPException(status_code=403, detail="Cannot update this commitment")
    
    update_fields = {}
    now = datetime.now(timezone.utc).isoformat()
    
    if "progress" in update_data:
        update_fields["progress"] = min(100, max(0, update_data["progress"]))
    
    if "status" in update_data:
        update_fields["status"] = update_data["status"]
        if update_data["status"] == "completed":
            update_fields["completed_at"] = now
            update_fields["progress"] = 100
            # Award points for completing commitment
            await award_points(commitment["owner_id"], "commitment_completed", 25)
    
    # Add progress update note
    if update_data.get("update_note"):
        update_entry = {
            "id": str(uuid.uuid4()),
            "note": update_data["update_note"],
            "progress": update_data.get("progress", commitment.get("progress", 0)),
            "updated_by": current_user["id"],
            "updated_by_name": current_user["full_name"],
            "updated_at": now
        }
        await db.council_room_commitments.update_one(
            {"id": commitment_id},
            {"$push": {"updates": update_entry}}
        )
    
    if update_fields:
        await db.council_room_commitments.update_one(
            {"id": commitment_id},
            {"$set": update_fields}
        )
    
    return {"message": "Commitment updated", "updates": update_fields}


# ============== MEETING SCHEDULER ==============

@router.post("/council-rooms/{room_id}/meetings")
async def schedule_meeting(
    room_id: str,
    meeting_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Schedule a meeting for the Council Room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "title": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Only leader or facilitator can schedule
    member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not member or member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can schedule meetings")
    
    meeting_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    meeting = {
        "id": meeting_id,
        "room_id": room_id,
        "room_title": room.get("title"),
        "title": meeting_data.get("title"),
        "description": meeting_data.get("description", ""),
        "meeting_type": meeting_data.get("meeting_type", "discussion"),  # discussion, decision, review, planning
        "scheduled_time": meeting_data.get("scheduled_time"),
        "duration_minutes": meeting_data.get("duration_minutes", 60),
        "timezone": meeting_data.get("timezone", "UTC"),
        "location": meeting_data.get("location", "Virtual"),  # Virtual or physical location
        "meeting_link": meeting_data.get("meeting_link"),
        "agenda": meeting_data.get("agenda", []),  # List of agenda items
        "attendees": [{"user_id": m["user_id"], "status": "pending"} for m in room.get("members", [])],
        "organizer_id": current_user["id"],
        "organizer_name": current_user["full_name"],
        "status": "scheduled",  # scheduled, in_progress, completed, cancelled
        "notes": "",
        "action_items": [],
        "created_at": now
    }
    
    await db.council_room_meetings.insert_one(meeting)
    
    return {k: v for k, v in meeting.items() if k != "_id"}


@router.get("/council-rooms/{room_id}/meetings")
async def get_meetings(
    room_id: str,
    status: Optional[str] = None,
    upcoming_only: bool = False,
    current_user: dict = Depends(get_current_user)
):
    """Get meetings for a Council Room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    query = {"room_id": room_id}
    if status:
        query["status"] = status
    if upcoming_only:
        query["scheduled_time"] = {"$gte": datetime.now(timezone.utc).isoformat()}
        query["status"] = "scheduled"
    
    meetings = await db.council_room_meetings.find(
        query,
        {"_id": 0}
    ).sort("scheduled_time", 1).to_list(50)
    
    return {"meetings": meetings}


@router.patch("/council-rooms/{room_id}/meetings/{meeting_id}/rsvp")
async def rsvp_meeting(
    room_id: str,
    meeting_id: str,
    rsvp_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """RSVP to a meeting"""
    meeting = await db.council_room_meetings.find_one({"id": meeting_id})
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    
    status = rsvp_data.get("status", "accepted")  # accepted, declined, tentative
    
    await db.council_room_meetings.update_one(
        {"id": meeting_id, "attendees.user_id": current_user["id"]},
        {"$set": {"attendees.$.status": status}}
    )
    
    return {"message": f"RSVP updated to {status}"}


# ============== PROGRESS REPORTS ==============

@router.get("/council-rooms/{room_id}/progress-report")
async def generate_progress_report(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Generate a comprehensive progress report for the Council Room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Calculate action plan progress
    action_plan = room.get("action_plan", {})
    phases = action_plan.get("phases", [])
    
    phase_progress = []
    total_tasks = 0
    completed_tasks = 0
    
    for phase in phases:
        tasks = phase.get("tasks", [])
        phase_completed = len([t for t in tasks if t.get("completed")])
        phase_total = len(tasks)
        total_tasks += phase_total
        completed_tasks += phase_completed
        
        phase_progress.append({
            "name": phase.get("name"),
            "status": phase.get("status"),
            "completed": phase_completed,
            "total": phase_total,
            "percentage": round((phase_completed / phase_total * 100) if phase_total > 0 else 0)
        })
    
    # Get decision stats
    decisions = room.get("decisions", [])
    resolved_decisions = [d for d in decisions if d.get("status") == "resolved"]
    
    # Get commitment stats
    commitments = await db.council_room_commitments.find(
        {"room_id": room_id},
        {"_id": 0}
    ).to_list(100)
    
    completed_commitments = len([c for c in commitments if c.get("status") == "completed"])
    active_commitments = len([c for c in commitments if c.get("status") == "active"])
    overdue_commitments = len([c for c in commitments if c.get("status") == "overdue"])
    
    # Get resource count
    resources = await db.council_room_resources.count_documents({"room_id": room_id})
    
    # Get meeting stats
    meetings = await db.council_room_meetings.find(
        {"room_id": room_id},
        {"_id": 0}
    ).to_list(100)
    
    completed_meetings = len([m for m in meetings if m.get("status") == "completed"])
    upcoming_meetings = len([m for m in meetings if m.get("status") == "scheduled"])
    
    # Impact metrics
    metrics = room.get("impact_metrics", {})
    
    report = {
        "room_title": room.get("title"),
        "template": action_plan.get("template_name", "Custom"),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "overall_progress": {
            "tasks_completed": completed_tasks,
            "total_tasks": total_tasks,
            "percentage": round((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0),
            "phases": phase_progress
        },
        "decisions": {
            "total": len(decisions),
            "resolved": len(resolved_decisions),
            "pending": len(decisions) - len(resolved_decisions)
        },
        "commitments": {
            "total": len(commitments),
            "completed": completed_commitments,
            "active": active_commitments,
            "overdue": overdue_commitments
        },
        "collaboration": {
            "members": len(room.get("members", [])),
            "messages": len(room.get("messages", [])),
            "resources": resources,
            "meetings_held": completed_meetings,
            "meetings_scheduled": upcoming_meetings
        },
        "impact": {
            "people_reached": metrics.get("people_reached", 0),
            "funds_mobilized": metrics.get("funds_mobilized", 0),
            "sectors_engaged": metrics.get("sectors_engaged", []),
            "milestones_achieved": metrics.get("milestones_achieved", 0)
        }
    }
    
    return report


# ============== MILESTONE CELEBRATIONS ==============

@router.post("/council-rooms/{room_id}/celebrations")
async def create_celebration(
    room_id: str,
    celebration_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a milestone celebration"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    celebration_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    celebration = {
        "id": celebration_id,
        "room_id": room_id,
        "title": celebration_data.get("title"),
        "description": celebration_data.get("description", ""),
        "milestone_type": celebration_data.get("milestone_type", "achievement"),  # achievement, phase_complete, impact_reached
        "created_by": current_user["id"],
        "created_by_name": current_user["full_name"],
        "created_at": now,
        "reactions": [],
        "comments": []
    }
    
    await db.council_room_celebrations.insert_one(celebration)
    
    # Award points for the team
    for member in room.get("members", []):
        await award_points(member["user_id"], "milestone_reached", 15)
    
    return {k: v for k, v in celebration.items() if k != "_id"}


@router.get("/council-rooms/{room_id}/celebrations")
async def get_celebrations(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get all celebrations for a Council Room"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    celebrations = await db.council_room_celebrations.find(
        {"room_id": room_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    
    return {"celebrations": celebrations}


@router.post("/council-rooms/{room_id}/celebrations/{celebration_id}/react")
async def react_to_celebration(
    room_id: str,
    celebration_id: str,
    reaction_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a reaction to a celebration"""
    emoji = reaction_data.get("emoji", "🎉")
    
    await db.council_room_celebrations.update_one(
        {"id": celebration_id},
        {"$push": {"reactions": {
            "user_id": current_user["id"],
            "user_name": current_user["full_name"],
            "emoji": emoji,
            "created_at": datetime.now(timezone.utc).isoformat()
        }}}
    )
    
    return {"message": "Reaction added"}
