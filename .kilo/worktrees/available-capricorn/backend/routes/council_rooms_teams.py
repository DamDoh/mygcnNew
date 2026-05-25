"""
Council Rooms Teams Routes
Manage teams within council rooms - distinct from subgroups
Teams are cross-functional groups with their own task tracking and progress
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional
import uuid

from core.database import db
from core.auth import get_current_user
from core.gamification import award_points

router = APIRouter(tags=["Council Rooms Teams"])

# ============== TEAM TYPES ==============

TEAM_TYPES = {
    "working_group": {
        "name": "Working Group",
        "description": "Cross-functional team working on specific deliverables",
        "color": "#3B82F6"  # Blue
    },
    "task_force": {
        "name": "Task Force",
        "description": "Focused team addressing specific urgent issues",
        "color": "#EF4444"  # Red
    },
    "committee": {
        "name": "Committee",
        "description": "Standing team with ongoing responsibilities",
        "color": "#8B5CF6"  # Purple
    },
    "project_team": {
        "name": "Project Team",
        "description": "Team working on time-bound projects",
        "color": "#10B981"  # Green
    },
    "advisory": {
        "name": "Advisory Team",
        "description": "Team providing guidance and expertise",
        "color": "#F59E0B"  # Amber
    }
}


# ============== TEAMS CRUD ==============

@router.get("/council-rooms/{room_id}/teams/types")
async def get_team_types():
    """Get available team types"""
    return {"team_types": TEAM_TYPES}


@router.post("/council-rooms/{room_id}/teams")
async def create_team(
    room_id: str,
    team_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a new team within a council room"""
    # Verify room exists and user is member
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check if user is leader or facilitator
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can create teams")
    
    team_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    team_type = team_data.get("team_type", "working_group")
    if team_type not in TEAM_TYPES:
        team_type = "working_group"
    
    team = {
        "id": team_id,
        "room_id": room_id,
        "name": team_data.get("name"),
        "description": team_data.get("description", ""),
        "team_type": team_type,
        "color": team_data.get("color", TEAM_TYPES[team_type]["color"]),
        "created_by": current_user["id"],
        "created_by_name": current_user.get("full_name"),
        "lead": team_data.get("lead"),  # Optional lead user_id
        "members": [current_user["id"]],  # Creator is automatically a member
        "tasks": [],  # Team-specific tasks
        "created_at": now,
        "updated_at": now,
        "status": "active",
        "goals": team_data.get("goals", []),
        "milestones": []
    }
    
    # Add to room document
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$push": {"teams": team}}
    )
    
    # Also add the lead if specified
    if team_data.get("lead") and team_data["lead"] != current_user["id"]:
        lead_user = await db.users.find_one({"id": team_data["lead"]}, {"_id": 0, "full_name": 1})
        if lead_user:
            # Add lead as member if not already
            await db.council_rooms.update_one(
                {"id": room_id, "teams.id": team_id},
                {"$addToSet": {"teams.$.members": team_data["lead"]}}
            )
    
    # Award points for creating a team
    await award_points(current_user["id"], "team_created", 20)
    
    return {k: v for k, v in team.items() if k != "_id"}


@router.get("/council-rooms/{room_id}/teams")
async def get_teams(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get all teams in a council room"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "teams": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    teams = room.get("teams", [])
    
    # Enrich with member details
    for team in teams:
        member_details = []
        for user_id in team.get("members", []):
            user = await db.users.find_one(
                {"id": user_id},
                {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1, "headline": 1}
            )
            if user:
                member_details.append({
                    "user_id": user["id"],
                    "full_name": user.get("full_name"),
                    "avatar_url": user.get("avatar_url"),
                    "headline": user.get("headline")
                })
        
        # Get lead user details
        lead_details = None
        if team.get("lead"):
            lead_user = await db.users.find_one(
                {"id": team["lead"]},
                {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
            )
            if lead_user:
                lead_details = {
                    "user_id": lead_user["id"],
                    "full_name": lead_user.get("full_name"),
                    "avatar_url": lead_user.get("avatar_url")
                }
        
        team["member_details"] = member_details
        team["lead_details"] = lead_details
        team["member_count"] = len(team.get("members", []))
        
        # Calculate task progress
        tasks = team.get("tasks", [])
        total_tasks = len(tasks)
        completed_tasks = sum(1 for t in tasks if t.get("status") == "completed")
        team["task_stats"] = {
            "total": total_tasks,
            "completed": completed_tasks,
            "in_progress": sum(1 for t in tasks if t.get("status") == "in_progress"),
            "pending": sum(1 for t in tasks if t.get("status") == "pending"),
            "completion_rate": round((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0, 1)
        }
    
    return {"teams": teams}


@router.get("/council-rooms/{room_id}/teams/{team_id}")
async def get_team(
    room_id: str,
    team_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific team"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "teams.id": team_id},
        {"_id": 0, "members": 1, "teams.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Team not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    team = room.get("teams", [{}])[0]
    
    # Enrich with member details
    member_details = []
    for user_id in team.get("members", []):
        user = await db.users.find_one(
            {"id": user_id},
            {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1, "email": 1, "headline": 1}
        )
        if user:
            member_details.append({
                "user_id": user["id"],
                "full_name": user.get("full_name"),
                "avatar_url": user.get("avatar_url"),
                "email": user.get("email"),
                "headline": user.get("headline")
            })
    
    # Get lead user details
    lead_details = None
    if team.get("lead"):
        lead_user = await db.users.find_one(
            {"id": team["lead"]},
            {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
        )
        if lead_user:
            lead_details = {
                "user_id": lead_user["id"],
                "full_name": lead_user.get("full_name"),
                "avatar_url": lead_user.get("avatar_url")
            }
    
    # Enrich tasks with assignee details
    for task in team.get("tasks", []):
        if task.get("assigned_to"):
            assignee = await db.users.find_one(
                {"id": task["assigned_to"]},
                {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
            )
            if assignee:
                task["assignee_details"] = {
                    "user_id": assignee["id"],
                    "full_name": assignee.get("full_name"),
                    "avatar_url": assignee.get("avatar_url")
                }
    
    team["member_details"] = member_details
    team["lead_details"] = lead_details
    team["member_count"] = len(team.get("members", []))
    
    # Calculate task progress
    tasks = team.get("tasks", [])
    total_tasks = len(tasks)
    completed_tasks = sum(1 for t in tasks if t.get("status") == "completed")
    team["task_stats"] = {
        "total": total_tasks,
        "completed": completed_tasks,
        "in_progress": sum(1 for t in tasks if t.get("status") == "in_progress"),
        "pending": sum(1 for t in tasks if t.get("status") == "pending"),
        "completion_rate": round((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0, 1)
    }
    
    return team


@router.patch("/council-rooms/{room_id}/teams/{team_id}")
async def update_team(
    room_id: str,
    team_id: str,
    update_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update a team's details"""
    # Verify room exists
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "teams": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check if user is leader/facilitator or team lead
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    
    # Get team
    team = next((t for t in room.get("teams", []) if t.get("id") == team_id), None)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # Check permissions: leader/facilitator or team lead can update
    can_update = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
                 (team.get("lead") == current_user["id"])
    
    if not can_update:
        raise HTTPException(status_code=403, detail="Not authorized to update this team")
    
    # Build update fields
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    allowed_fields = ["name", "description", "team_type", "color", "lead", "status", "goals"]
    for field in allowed_fields:
        if field in update_data:
            if field == "team_type" and update_data[field] in TEAM_TYPES:
                update_fields[f"teams.$.{field}"] = update_data[field]
                update_fields[f"teams.$.color"] = TEAM_TYPES[update_data[field]]["color"]
            elif field != "team_type":
                update_fields[f"teams.$.{field}"] = update_data[field]
    
    await db.council_rooms.update_one(
        {"id": room_id, "teams.id": team_id},
        {"$set": update_fields}
    )
    
    return {"message": "Team updated"}


@router.delete("/council-rooms/{room_id}/teams/{team_id}")
async def delete_team(
    room_id: str,
    team_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a team"""
    # Verify room exists
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "teams": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Only leader/facilitator can delete teams
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can delete teams")
    
    # Remove team
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$pull": {"teams": {"id": team_id}}}
    )
    
    return {"message": "Team deleted"}


# ============== TEAM MEMBERS ==============

@router.post("/council-rooms/{room_id}/teams/{team_id}/members")
async def add_team_member(
    room_id: str,
    team_id: str,
    member_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a member to a team"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "teams": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get team
    team = next((t for t in room.get("teams", []) if t.get("id") == team_id), None)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    user_id = member_data.get("user_id")
    
    # Check permissions: leader/facilitator or team lead can add members
    can_add = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
              (team.get("lead") == current_user["id"])
    
    if not can_add:
        raise HTTPException(status_code=403, detail="Not authorized to add members to this team")
    
    # Verify user is a room member
    room_member = next((m for m in room.get("members", []) if m.get("user_id") == user_id), None)
    if not room_member:
        raise HTTPException(status_code=400, detail="User is not a member of this council room")
    
    # Check if already in team
    if user_id in team.get("members", []):
        raise HTTPException(status_code=400, detail="User is already in this team")
    
    # Add to team
    await db.council_rooms.update_one(
        {"id": room_id, "teams.id": team_id},
        {"$push": {"teams.$.members": user_id}}
    )
    
    # Award points for team collaboration
    await award_points(user_id, "joined_team", 5)
    
    return {"message": "Member added to team", "team_id": team_id}


@router.delete("/council-rooms/{room_id}/teams/{team_id}/members/{user_id}")
async def remove_team_member(
    room_id: str,
    team_id: str,
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a member from a team"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "teams": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get team
    team = next((t for t in room.get("teams", []) if t.get("id") == team_id), None)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # Check permissions: leader/facilitator or team lead or self-removal
    can_remove = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
                 (team.get("lead") == current_user["id"]) or \
                 (user_id == current_user["id"])
    
    if not can_remove:
        raise HTTPException(status_code=403, detail="Not authorized to remove members from this team")
    
    # Cannot remove the team lead
    if user_id == team.get("lead"):
        raise HTTPException(status_code=400, detail="Cannot remove the team lead. Transfer lead first.")
    
    # Remove from team
    await db.council_rooms.update_one(
        {"id": room_id, "teams.id": team_id},
        {"$pull": {"teams.$.members": user_id}}
    )
    
    # Clear assignee from team tasks
    await db.council_rooms.update_one(
        {"id": room_id, "teams.id": team_id, "teams.tasks.assigned_to": user_id},
        {"$set": {"teams.$.tasks.$[t].assigned_to": None}},
        array_filters=[{"t.assigned_to": user_id}]
    )
    
    return {"message": "Member removed from team"}


# ============== TEAM TASKS ==============

@router.post("/council-rooms/{room_id}/teams/{team_id}/tasks")
async def add_team_task(
    room_id: str,
    team_id: str,
    task_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a task to a team"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "teams": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get team
    team = next((t for t in room.get("teams", []) if t.get("id") == team_id), None)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # Check permissions: leader/facilitator or team lead or team member
    can_add = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
              (team.get("lead") == current_user["id"]) or \
              (current_user["id"] in team.get("members", []))
    
    if not can_add:
        raise HTTPException(status_code=403, detail="Not authorized to add tasks to this team")
    
    task_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    task = {
        "id": task_id,
        "title": task_data.get("title"),
        "description": task_data.get("description", ""),
        "assigned_to": task_data.get("assigned_to"),
        "status": task_data.get("status", "pending"),  # pending, in_progress, completed, blocked
        "priority": task_data.get("priority", "medium"),  # low, medium, high, critical
        "due_date": task_data.get("due_date"),
        "created_by": current_user["id"],
        "created_at": now,
        "updated_at": now,
        "completed_at": None,
        "comments": []
    }
    
    # Add task to team
    await db.council_rooms.update_one(
        {"id": room_id, "teams.id": team_id},
        {"$push": {"teams.$.tasks": task}}
    )
    
    return {k: v for k, v in task.items() if k != "_id"}


@router.patch("/council-rooms/{room_id}/teams/{team_id}/tasks/{task_id}")
async def update_team_task(
    room_id: str,
    team_id: str,
    task_id: str,
    update_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update a team's task"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "teams": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get team
    team = next((t for t in room.get("teams", []) if t.get("id") == team_id), None)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # Find task
    task = next((t for t in team.get("tasks", []) if t.get("id") == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Check permissions
    is_team_member = current_user["id"] in team.get("members", [])
    can_update = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
                 (team.get("lead") == current_user["id"]) or \
                 (task.get("assigned_to") == current_user["id"])
    
    if not can_update:
        raise HTTPException(status_code=403, detail="Not authorized to update this task")
    
    # Build update fields
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    allowed_fields = ["title", "description", "status", "priority", "due_date", "assigned_to"]
    for field in allowed_fields:
        if field in update_data:
            update_fields[f"teams.$.tasks.$.{field}"] = update_data[field]
    
    # Handle completion
    if update_data.get("status") == "completed" and task.get("status") != "completed":
        update_fields["teams.$.tasks.$.completed_at"] = datetime.now(timezone.utc).isoformat()
        # Award points
        await award_points(current_user["id"], "team_task_completed", 10)
    
    await db.council_rooms.update_one(
        {"id": room_id, "teams.id": team_id, "teams.tasks.id": task_id},
        {"$set": update_fields}
    )
    
    return {"message": "Task updated"}


@router.delete("/council-rooms/{room_id}/teams/{team_id}/tasks/{task_id}")
async def delete_team_task(
    room_id: str,
    team_id: str,
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a team's task"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "teams": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get team
    team = next((t for t in room.get("teams", []) if t.get("id") == team_id), None)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # Find task
    task = next((t for t in team.get("tasks", []) if t.get("id") == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Check permissions: leader/facilitator, team lead, or task creator
    can_delete = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
                 (team.get("lead") == current_user["id"]) or \
                 (task.get("created_by") == current_user["id"])
    
    if not can_delete:
        raise HTTPException(status_code=403, detail="Not authorized to delete this task")
    
    # Remove task
    await db.council_rooms.update_one(
        {"id": room_id, "teams.id": team_id},
        {"$pull": {"teams.$.tasks": {"id": task_id}}}
    )
    
    return {"message": "Task deleted"}


# ============== TEAM PROGRESS ==============

@router.get("/council-rooms/{room_id}/teams/{team_id}/progress")
async def get_team_progress(
    room_id: str,
    team_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get detailed progress report for a team"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "teams.id": team_id},
        {"_id": 0, "members": 1, "teams.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Team not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    team = room.get("teams", [{}])[0]
    tasks = team.get("tasks", [])
    
    # Calculate progress metrics
    total_tasks = len(tasks)
    completed_tasks = sum(1 for t in tasks if t.get("status") == "completed")
    in_progress_tasks = sum(1 for t in tasks if t.get("status") == "in_progress")
    blocked_tasks = sum(1 for t in tasks if t.get("status") == "blocked")
    pending_tasks = sum(1 for t in tasks if t.get("status") == "pending")
    
    # Member contributions
    member_contributions = {}
    for task in tasks:
        if task.get("assigned_to"):
            user_id = task["assigned_to"]
            if user_id not in member_contributions:
                member_contributions[user_id] = {
                    "tasks_assigned": 0,
                    "tasks_completed": 0,
                    "tasks_in_progress": 0
                }
            member_contributions[user_id]["tasks_assigned"] += 1
            if task.get("status") == "completed":
                member_contributions[user_id]["tasks_completed"] += 1
            elif task.get("status") == "in_progress":
                member_contributions[user_id]["tasks_in_progress"] += 1
    
    # Enrich member contributions with user details
    for user_id, contrib in member_contributions.items():
        user = await db.users.find_one(
            {"id": user_id},
            {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1}
        )
        if user:
            contrib["user_id"] = user_id
            contrib["full_name"] = user.get("full_name")
            contrib["avatar_url"] = user.get("avatar_url")
    
    # Priority breakdown
    priority_breakdown = {
        "critical": sum(1 for t in tasks if t.get("priority") == "critical"),
        "high": sum(1 for t in tasks if t.get("priority") == "high"),
        "medium": sum(1 for t in tasks if t.get("priority") == "medium"),
        "low": sum(1 for t in tasks if t.get("priority") == "low")
    }
    
    # Overdue tasks
    now = datetime.now(timezone.utc)
    overdue_tasks = []
    for task in tasks:
        if task.get("due_date") and task.get("status") != "completed":
            due_date = datetime.fromisoformat(task["due_date"].replace("Z", "+00:00"))
            if due_date < now:
                overdue_tasks.append({
                    "id": task.get("id"),
                    "title": task.get("title"),
                    "due_date": task.get("due_date"),
                    "status": task.get("status")
                })
    
    return {
        "team_id": team_id,
        "team_name": team.get("name"),
        "progress": {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "in_progress_tasks": in_progress_tasks,
            "blocked_tasks": blocked_tasks,
            "pending_tasks": pending_tasks,
            "completion_rate": round((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0, 1)
        },
        "member_contributions": list(member_contributions.values()),
        "priority_breakdown": priority_breakdown,
        "overdue_tasks": overdue_tasks,
        "total_overdue": len(overdue_tasks)
    }


@router.get("/council-rooms/{room_id}/teams/analytics")
async def get_all_teams_analytics(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get analytics for all teams in a council room"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "members.user_id": current_user["id"]},
        {"_id": 0, "members": 1, "teams": 1, "title": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    teams = room.get("teams", [])
    
    # Calculate room-level team stats
    total_teams = len(teams)
    active_teams = sum(1 for t in teams if t.get("status") == "active")
    
    # Aggregate task stats
    total_tasks = 0
    completed_tasks = 0
    in_progress_tasks = 0
    blocked_tasks = 0
    total_members = set()
    
    team_summaries = []
    for team in teams:
        tasks = team.get("tasks", [])
        team_total = len(tasks)
        team_completed = sum(1 for t in tasks if t.get("status") == "completed")
        team_in_progress = sum(1 for t in tasks if t.get("status") == "in_progress")
        team_blocked = sum(1 for t in tasks if t.get("status") == "blocked")
        
        total_tasks += team_total
        completed_tasks += team_completed
        in_progress_tasks += team_in_progress
        blocked_tasks += team_blocked
        
        # Count unique members
        for member in team.get("members", []):
            total_members.add(member)
        
        # Team summary
        team_summaries.append({
            "team_id": team.get("id"),
            "team_name": team.get("name"),
            "team_type": team.get("team_type"),
            "status": team.get("status"),
            "total_tasks": team_total,
            "completed_tasks": team_completed,
            "completion_rate": round((team_completed / team_total * 100) if team_total > 0 else 0, 1),
            "member_count": len(team.get("members", [])),
            "lead": team.get("lead")
        })
    
    # Sort by completion rate (descending)
    team_summaries.sort(key=lambda x: x["completion_rate"], reverse=True)
    
    # Top performers (highest completion)
    top_performers = team_summaries[:3] if len(team_summaries) >= 3 else team_summaries
    
    # Needs attention (lowest completion or blocked tasks)
    needs_attention = [t for t in team_summaries if t["completion_rate"] < 50 or t.get("total_tasks", 0) == 0]
    
    return {
        "room_id": room_id,
        "room_name": room.get("title"),
        "summary": {
            "total_teams": total_teams,
            "active_teams": active_teams,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "in_progress_tasks": in_progress_tasks,
            "blocked_tasks": blocked_tasks,
            "completion_rate": round((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0, 1),
            "unique_members": len(total_members)
        },
        "team_summaries": team_summaries,
        "top_performers": top_performers,
        "needs_attention": needs_attention
    }


# ============== TEAM INVITES ==============

@router.post("/council-rooms/{room_id}/teams/{team_id}/invite")
async def create_team_invite(
    room_id: str,
    team_id: str,
    invite_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Generate an invite link for a team"""
    import secrets
    
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "teams": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get team
    team = next((t for t in room.get("teams", []) if t.get("id") == team_id), None)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # Check permissions
    can_invite = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
                 (team.get("lead") == current_user["id"])
    
    if not can_invite:
        raise HTTPException(status_code=403, detail="Not authorized to invite members to this team")
    
    # Generate invite code
    expires_in_hours = invite_data.get("expires_in_hours", 72)
    invite_code = secrets.token_urlsafe(16)
    
    return {
        "invite_code": invite_code,
        "team_id": team_id,
        "team_name": team.get("name"),
        "expires_in_hours": expires_in_hours,
        "join_url": f"/join-team?code={invite_code}"
    }


# ============== TEAM MILESTONES ==============

@router.post("/council-rooms/{room_id}/teams/{team_id}/milestones")
async def create_team_milestone(
    room_id: str,
    team_id: str,
    milestone_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a milestone for a team"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "teams": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get team
    team = next((t for t in room.get("teams", []) if t.get("id") == team_id), None)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # Check permissions
    can_add = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
              (team.get("lead") == current_user["id"])
    
    if not can_add:
        raise HTTPException(status_code=403, detail="Not authorized to add milestones to this team")
    
    milestone_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    milestone = {
        "id": milestone_id,
        "title": milestone_data.get("title"),
        "description": milestone_data.get("description", ""),
        "target_date": milestone_data.get("target_date"),
        "status": "pending",
        "completed_at": None,
        "created_by": current_user["id"],
        "created_at": now
    }
    
    # Add milestone to team
    await db.council_rooms.update_one(
        {"id": room_id, "teams.id": team_id},
        {"$push": {"teams.$.milestones": milestone}}
    )
    
    return {k: v for k, v in milestone.items() if k != "_id"}


@router.patch("/council-rooms/{room_id}/teams/{team_id}/milestones/{milestone_id}")
async def update_team_milestone(
    room_id: str,
    team_id: str,
    milestone_id: str,
    update_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update a team's milestone"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "teams": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get team
    team = next((t for t in room.get("teams", []) if t.get("id") == team_id), None)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # Find milestone
    milestone = next((m for m in team.get("milestones", []) if m.get("id") == milestone_id), None)
    if not milestone:
        raise HTTPException(status_code=404, detail="Milestone not found")
    
    # Check permissions
    can_update = (current_member and current_member["role"] in ["leader", "facilitator"]) or \
                 (team.get("lead") == current_user["id"])
    
    if not can_update:
        raise HTTPException(status_code=403, detail="Not authorized to update this milestone")
    
    # Build update fields
    update_fields = {}
    allowed_fields = ["title", "description", "target_date", "status"]
    for field in allowed_fields:
        if field in update_data:
            update_fields[f"teams.$.milestones.$.{field}"] = update_data[field]
    
    # Handle completion
    if update_data.get("status") == "completed" and milestone.get("status") != "completed":
        update_fields["teams.$.milestones.$.completed_at"] = datetime.now(timezone.utc).isoformat()
        # Award points
        await award_points(current_user["id"], "team_milestone_completed", 25)
    
    if update_fields:
        await db.council_rooms.update_one(
            {"id": room_id, "teams.id": team_id, "teams.milestones.id": milestone_id},
            {"$set": update_fields}
        )
    
    return {"message": "Milestone updated"}
