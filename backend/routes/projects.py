"""
Project Collaboration and Tracking System for GCN
Tracks collaborative projects, contributions, and user activity streams
Links with problems, solutions, council rooms, and events
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional, List
import uuid

from core.database import db, SECTORS
from core.auth import get_current_user
from core.notifications import create_notification
from core.gamification import award_points

router = APIRouter(prefix="/projects", tags=["Project Collaboration"])

# Project status
PROJECT_STATUS = ["planning", "active", "on_hold", "completed", "cancelled"]


@router.get("")
async def get_projects(
    status: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """Get all projects user has access to"""
    query = {}
    
    if status:
        query["status"] = status
    if search:
        # Security: Sanitize search to prevent NoSQL injection
        import re
        sanitized = re.sub(r'[\$\{\}\[\]]', '', search)
        query["$or"] = [
            {"title": {"$regex": sanitized, "$options": "i"}},
            {"description": {"$regex": sanitized, "$options": "i"}}
        ]
    
    # Get projects user is member of or public
    query["$or"] = [
        {"members.user_id": current_user["id"]},
        {"is_public": True}
    ]
    
    projects = await db.projects.find(query, {"_id": 0}).sort("updated_at", -1).limit(limit).to_list(limit)
    
    # Get user's role in each project
    for project in projects:
        for member in project.get("members", []):
            if member["user_id"] == current_user["id"]:
                project["user_role"] = member.get("role", "viewer")
                break
    
    return {"projects": projects}


@router.post("")
async def create_project(
    title: str,
    description: str,
    sector: str,
    is_public: bool = True,
    linked_problem_id: Optional[str] = None,
    linked_solution_id: Optional[str] = None,
    linked_council_room_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Create a new collaborative project"""
    project_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    project = {
        "id": project_id,
        "title": title,
        "description": description,
        "sector": sector,
        "is_public": is_public,
        "status": "planning",
        "created_by": current_user["id"],
        "creator_name": current_user["full_name"],
        "created_at": now,
        "updated_at": now,
        "members": [
            {
                "user_id": current_user["id"],
                "role": "owner",
                "joined_at": now
            }
        ],
        "linked_items": {
            "problem_id": linked_problem_id,
            "solution_id": linked_solution_id,
            "council_room_id": linked_council_room_id,
            "event_ids": []
        },
        "contribution_count": 0,
        "task_count": 0,
        "completed_task_count": 0
    }
    
    await db.projects.insert_one(project)
    
    # Log creation activity
    await log_activity(
        project_id=project_id,
        user_id=current_user["id"],
        activity_type="project_created",
        description=f"Created project: {title}"
    )
    
    # Award points
    await award_points(current_user["id"], 25, "project_created", title)
    
    # Link to problem if specified
    if linked_problem_id:
        await db.problems.update_one(
            {"id": linked_problem_id},
            {"$set": {"linked_project_id": project_id}}
        )
    
    return {"project": {k: v for k, v in project.items() if k != "_id"}}


@router.get("/{project_id}")
async def get_project(project_id: str, current_user: dict = Depends(get_current_user)):
    """Get project details with contributions and activity"""
    project = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check access
    is_member = any(m["user_id"] == current_user["id"] for m in project.get("members", []))
    if not is_member and not project.get("is_public"):
        raise HTTPException(status_code=403, detail="No access to this project")
    
    # Get contributions
    contributions = await db.contributions.find(
        {"project_id": project_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    
    # Enrich with user info
    user_ids = list(set(c["user_id"] for c in contributions))
    users = await db.users.find(
        {"id": {"$in": user_ids}},
        {"_id": 0, "password_hash": 0}
    ).to_list(len(user_ids))
    user_map = {u["id"]: u for u in users}
    
    for contribution in contributions:
        contribution["user"] = user_map.get(contribution["user_id"], {})
    
    # Get recent activity
    activity = await db.activity_logs.find(
        {"project_id": project_id},
        {"_id": 0}
    ).sort("created_at", -1).limit(20).to_list(20)
    
    return {
        "project": project,
        "contributions": contributions,
        "recent_activity": activity
    }


@router.post("/{project_id}/join")
async def join_project(project_id: str, current_user: dict = Depends(get_current_user)):
    """Join a project as contributor"""
    project = await db.projects.find_one({"id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if already member
    for member in project.get("members", []):
        if member["user_id"] == current_user["id"]:
            raise HTTPException(status_code=400, detail="Already a member")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Add member
    await db.projects.update_one(
        {"id": project_id},
        {
            "$push": {
                "members": {
                    "user_id": current_user["id"],
                    "role": "contributor",
                    "joined_at": now
                }
            },
            "$set": {"updated_at": now}
        }
    )
    
    # Log activity
    await log_activity(
        project_id=project_id,
        user_id=current_user["id"],
        activity_type="member_joined",
        description=f"{current_user['full_name']} joined the project"
    )
    
    # Notify project owner
    await create_notification(
        user_id=project["created_by"],
        notif_type="new_project_member",
        title="New Project Member",
        message=f"{current_user['full_name']} joined your project: {project['title']}",
        link=f"/projects/{project_id}"
    )
    
    return {"message": "Joined project successfully"}


@router.post("/{project_id}/contribute")
async def add_contribution(
    project_id: str,
    contribution_type: str,  # "task", "discussion", "file", "decision", "milestone"
    title: str,
    description: str,
    current_user: dict = Depends(get_current_user)
):
    """Add contribution to project"""
    project = await db.projects.find_one({"id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check membership
    is_member = any(m["user_id"] == current_user["id"] for m in project.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Must be a project member")
    
    contribution_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    contribution = {
        "id": contribution_id,
        "project_id": project_id,
        "type": contribution_type,
        "title": title,
        "description": description,
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "status": "pending",  # pending, in_progress, completed
        "created_at": now,
        "updated_at": now,
        "votes": 0,
        "comments": 0
    }
    
    await db.contributions.insert_one(contribution)
    
    # Update project counts
    update_field = "task_count" if contribution_type == "task" else "contribution_count"
    await db.projects.update_one(
        {"id": project_id},
        {
            "$inc": {update_field: 1, "contribution_count": 1},
            "$set": {"updated_at": now}
        }
    )
    
    # Log activity
    await log_activity(
        project_id=project_id,
        user_id=current_user["id"],
        activity_type=f"contribution_{contribution_type}",
        description=f"{current_user['full_name']} added {contribution_type}: {title}"
    )
    
    # Award points
    points = 10 if contribution_type == "discussion" else 15
    await award_points(current_user["id"], points, f"project_contribution", title)
    
    return {"contribution": {k: v for k, v in contribution.items() if k != "_id"}}


@router.post("/{project_id}/contributions/{contribution_id}/complete")
async def complete_contribution(
    project_id: str,
    contribution_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Mark contribution as complete"""
    project = await db.projects.find_one({"id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    contribution = await db.contributions.find_one({"id": contribution_id, "project_id": project_id})
    if not contribution:
        raise HTTPException(status_code=404, detail="Contribution not found")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Update contribution
    await db.contributions.update_one(
        {"id": contribution_id},
        {"$set": {"status": "completed", "completed_at": now, "updated_at": now}}
    )
    
    # Update project task count if task
    if contribution["type"] == "task":
        await db.projects.update_one(
            {"id": project_id},
            {"$inc": {"completed_task_count": 1}, "$set": {"updated_at": now}}
        )
    
    # Log activity
    await log_activity(
        project_id=project_id,
        user_id=current_user["id"],
        activity_type="contribution_completed",
        description=f"{current_user['full_name']} completed: {contribution['title']}"
    )
    
    return {"message": "Contribution completed"}


@router.get("/{project_id}/timeline")
async def get_project_timeline(
    project_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get project timeline with all activities"""
    project = await db.projects.find_one({"id": project_id})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check access
    is_member = any(m["user_id"] == current_user["id"] for m in project.get("members", []))
    if not is_member and not project.get("is_public"):
        raise HTTPException(status_code=403, detail="No access")
    
    # Get all activity logs
    activities = await db.activity_logs.find(
        {"project_id": project_id},
        {"_id": 0}
    ).sort("created_at", -1).limit(100).to_list(100)
    
    # Get user details for activities
    user_ids = list(set(a["user_id"] for a in activities))
    users = await db.users.find(
        {"id": {"$in": user_ids}},
        {"_id": 0, "password_hash": 0}
    ).to_list(len(user_ids))
    user_map = {u["id"]: u for u in users}
    
    for activity in activities:
        activity["user"] = user_map.get(activity["user_id"], {})
    
    return {"timeline": activities}


@router.get("/my")
async def get_my_projects(current_user: dict = Depends(get_current_user)):
    """Get projects user is participating in"""
    projects = await db.projects.find(
        {"members.user_id": current_user["id"]},
        {"_id": 0}
    ).sort("updated_at", -1).to_list(20)
    
    for project in projects:
        for member in project.get("members", []):
            if member["user_id"] == current_user["id"]:
                project["user_role"] = member.get("role", "viewer")
                break
    
    return {"projects": projects}


# ==================== ACTIVITY LOGGING ====================

async def log_activity(
    project_id: str,
    user_id: str,
    activity_type: str,
    description: str,
    metadata: dict = None
):
    """Log activity to project activity stream"""
    log = {
        "id": str(uuid.uuid4()),
        "project_id": project_id,
        "user_id": user_id,
        "activity_type": activity_type,
        "description": description,
        "metadata": metadata or {},
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.activity_logs.insert_one(log)
    return log


@router.get("/activity/stream")
async def get_activity_stream(
    days: int = 7,
    current_user: dict = Depends(get_current_user)
):
    """Get user's personal activity stream across all projects"""
    from datetime import timedelta
    
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    
    # Get user's projects
    user_projects = await db.projects.find(
        {"members.user_id": current_user["id"]}
    ).to_list(100)
    
    project_ids = [p["id"] for p in user_projects]
    
    if not project_ids:
        return {"activities": []}
    
    # Get activities from those projects
    activities = await db.activity_logs.find(
        {
            "project_id": {"$in": project_ids},
            "created_at": {"$gte": start_date.isoformat()}
        },
        {"_id": 0}
    ).sort("created_at", -1).limit(50).to_list(50)
    
    # Enrich with project info
    project_map = {p["id"]: p for p in user_projects}
    for activity in activities:
        activity["project"] = project_map.get(activity["project_id"], {})
    
    return {"activities": activities}


@router.get("/activity/contributions")
async def get_contribution_summary(
    days: int = 30,
    current_user: dict = Depends(get_current_user)
):
    """Get contribution summary across all projects"""
    from datetime import timedelta
    
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    
    # Get user's projects
    user_projects = await db.projects.find(
        {"members.user_id": current_user["id"]}
    ).to_list(100)
    
    project_ids = [p["id"] for p in user_projects]
    
    if not project_ids:
        return {"summary": {}}
    
    # Count contributions by type
    pipeline = [
        {
            "$match": {
                "project_id": {"$in": project_ids},
                "created_at": {"$gte": start_date.isoformat()}
            }
        },
        {"$group": {
            "_id": {"type": "$type", "status": "$status"},
            "count": {"$sum": 1}
        }}
    ]
    
    results = await db.contributions.aggregate(pipeline).to_list(50)
    
    summary = {
        "total": 0,
        "by_type": {},
        "by_status": {}
    }
    
    for r in results:
        summary["total"] += r["count"]
        t = r["_id"]["type"]
        s = r["_id"]["status"]
        summary["by_type"][t] = summary["by_type"].get(t, 0) + r["count"]
        summary["by_status"][s] = summary["by_status"].get(s, 0) + r["count"]
    
    return {"summary": summary, "period_days": days}