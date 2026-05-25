"""
Council Rooms Action Plan Builder Routes
Extended action plan management with drag-and-drop, dependencies, and templates
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional, List
import uuid

from core.database import db
from core.auth import get_current_user
from core.gamification import award_points

router = APIRouter(tags=["Council Rooms Action Plans"])


# ============== TASK MANAGEMENT ==============

@router.post("/council-rooms/{room_id}/action-plan/tasks")
async def create_task(
    room_id: str,
    task_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a new task in the action plan"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Check permission - leader/facilitator or assigned user can create
    can_create = current_member and current_member["role"] in ["leader", "facilitator", "expert"]
    if not can_create:
        raise HTTPException(status_code=403, detail="Not authorized to create tasks")
    
    task_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    task = {
        "id": task_id,
        "title": task_data.get("title"),
        "description": task_data.get("description", ""),
        "priority": task_data.get("priority", "medium"),  # low, medium, high, critical
        "due_date": task_data.get("due_date"),
        "assigned_to": task_data.get("assigned_to"),
        "status": "pending",
        "dependencies": task_data.get("dependencies", []),  # List of task IDs this depends on
        "categories": task_data.get("categories", []),
        "created_by": current_user["id"],
        "created_at": now,
        "updated_at": now,
        "completed_at": None,
        "completed_by": None,
        "order": task_data.get("order", 999),  # For sorting
        "phase_id": task_data.get("phase_id")  # Which phase to add to
    }
    
    # Add task to the appropriate phase or as standalone
    phase_id = task_data.get("phase_id")
    
    if phase_id:
        # Add to specific phase
        await db.council_rooms.update_one(
            {"id": room_id, "action_plan.phases.id": phase_id},
            {"$push": {"action_plan.$.phases.$.tasks": task}}
        )
    else:
        # Add to first phase or create a general phase
        room_data = await db.council_rooms.find_one(
            {"id": room_id},
            {"_id": 0, "action_plan.phases": 1}
        )
        
        if room_data and room_data.get("action_plan", {}).get("phases"):
            first_phase_id = room_data["action_plan"]["phases"][0]["id"]
            await db.council_rooms.update_one(
                {"id": room_id, "action_plan.phases.id": first_phase_id},
                {"$push": {"action_plan.$.phases.$.tasks": task}}
            )
        else:
            # Create a default phase
            default_phase = {
                "id": str(uuid.uuid4()),
                "name": "General Tasks",
                "order": 0,
                "status": "in_progress",
                "tasks": [task]
            }
            await db.council_rooms.update_one(
                {"id": room_id},
                {"$set": {"action_plan.phases": [default_phase]}}
            )
    
    # Award points
    await award_points(current_user["id"], "task_created", 5)
    
    return {k: v for k, v in task.items() if k != "_id"}


@router.patch("/council-rooms/{room_id}/action-plan/tasks/{task_id}")
async def update_task(
    room_id: str,
    task_id: str,
    task_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update task details"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Build update fields
    allowed_fields = ["title", "description", "priority", "due_date", "assigned_to", 
                      "status", "dependencies", "categories", "order"]
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    # Handle completed status change
    if task_data.get("completed") is not None:
        if task_data["completed"]:
            task_data["status"] = "completed"
            update_fields["completed_at"] = datetime.now(timezone.utc).isoformat()
            update_fields["completed_by"] = current_user["id"]
        else:
            task_data["status"] = "pending"
            update_fields["completed_at"] = None
            update_fields["completed_by"] = None
    
    for field in allowed_fields:
        if field in task_data:
            if field == "completed":
                continue  # Handle separately above
            update_fields[f"action_plan.phases.$[].tasks.$[t].{field}"] = task_data[field]
    
    # Update using array filter
    await db.council_rooms.update_one(
        {"id": room_id, "action_plan.phases.tasks.id": task_id},
        {"$set": update_fields},
        array_filters=[{"t.id": task_id}]
    )
    
    # If marked completed, award points
    if task_data.get("completed"):
        # Find task to get creator
        room_data = await db.council_rooms.find_one(
            {"id": room_id},
            {"_id": 0, "action_plan.phases.tasks": 1}
        )
        if room_data and room_data.get("action_plan", {}).get("phases"):
            for phase in room_data["action_plan"]["phases"]:
                task = next((t for t in phase.get("tasks", []) if t.get("id") == task_id), None)
                if task and task.get("assigned_to"):
                    await award_points(task["assigned_to"], "task_completed", 10)
    
    return {"message": "Task updated"}


@router.delete("/council-rooms/{room_id}/action-plan/tasks/{task_id}")
async def delete_task(
    room_id: str,
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a task"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete tasks")
    
    # Remove from all phases
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$pull": {"action_plan.phases.$[].tasks": {"id": task_id}}}
    )
    
    # Also remove from dependencies
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$pull": {"action_plan.phases.$[].tasks.$[].dependencies": task_id}}
    )
    
    return {"message": "Task deleted"}


@router.post("/council-rooms/{room_id}/action-plan/tasks/reorder")
async def reorder_tasks(
    room_id: str,
    reorder_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Reorder tasks - move between phases or within phase"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Not authorized to reorder tasks")
    
    task_id = reorder_data.get("task_id")
    new_phase_id = reorder_data.get("new_phase_id")
    new_order = reorder_data.get("new_order", 0)
    
    # First, get the task from its current phase
    room_data = await db.council_rooms.find_one(
        {"id": room_id},
        {"_id": 0, "action_plan.phases": 1}
    )
    
    if not room_data or not room_data.get("action_plan", {}).get("phases"):
        raise HTTPException(status_code=404, detail="No action plan found")
    
    # Find and remove task from current phase
    task = None
    current_phase_id = None
    
    for phase in room_data["action_plan"]["phases"]:
        for t in phase.get("tasks", []):
            if t.get("id") == task_id:
                task = t
                current_phase_id = phase["id"]
                break
        if task:
            break
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Remove from current phase
    await db.council_rooms.update_one(
        {"id": room_id, "action_plan.phases.id": current_phase_id},
        {"$pull": {"action_plan.$.phases.$.tasks": {"id": task_id}}}
    )
    
    # Add to new phase
    if new_phase_id:
        # Set the order
        task["order"] = new_order
        
        await db.council_rooms.update_one(
            {"id": room_id, "action_plan.phases.id": new_phase_id},
            {"$push": {"action_plan.$.phases.$.tasks": task}}
        )
    
    return {"message": "Task reordered"}


# ============== PHASE MANAGEMENT ==============

@router.post("/council-rooms/{room_id}/action-plan/phases")
async def create_phase(
    room_id: str,
    phase_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a new phase in the action plan"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Not authorized to create phases")
    
    phase_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Get current phase count for order
    room_data = await db.council_rooms.find_one(
        {"id": room_id},
        {"_id": 0, "action_plan.phases": 1}
    )
    phase_count = len(room_data.get("action_plan", {}).get("phases", [])) if room_data else 0
    
    phase = {
        "id": phase_id,
        "name": phase_data.get("name"),
        "description": phase_data.get("description", ""),
        "order": phase_count,
        "status": "pending",
        "duration_days": phase_data.get("duration_days", 30),
        "start_date": None,
        "end_date": None,
        "tasks": [],
        "milestone_id": phase_data.get("milestone_id")  # Optional link to milestone
    }
    
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$push": {"action_plan.phases": phase}}
    )
    
    return {k: v for k, v in phase.items() if k != "_id"}


@router.patch("/council-rooms/{room_id}/action-plan/phases/{phase_id}")
async def update_phase(
    room_id: str,
    phase_id: str,
    phase_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update phase details"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Not authorized to update phases")
    
    # Build update fields
    allowed_fields = ["name", "description", "status", "duration_days", "start_date", "end_date", "order", "milestone_id"]
    update_fields = {}
    
    for field in allowed_fields:
        if field in phase_data:
            update_fields[f"action_plan.phases.$[p].{field}"] = phase_data[field]
    
    await db.council_rooms.update_one(
        {"id": room_id, "action_plan.phases.id": phase_id},
        {"$set": update_fields},
        array_filters=[{"p.id": phase_id}]
    )
    
    return {"message": "Phase updated"}


@router.delete("/council-rooms/{room_id}/action-plan/phases/{phase_id}")
async def delete_phase(
    room_id: str,
    phase_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a phase (only if no tasks)"""
    # Verify membership
    room = await db.council_rooms.find_one(
        {"id": room_id, "action_plan.phases.id": phase_id},
        {"_id": 0, "members": 1, "action_plan.phases.$": 1}
    )
    if not room:
        raise HTTPException(status_code=404, detail="Phase not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete phases")
    
    phase = room.get("action_plan", {}).get("phases", [{}])[0]
    
    # Check if phase has tasks
    if phase.get("tasks"):
        raise HTTPException(status_code=400, detail="Cannot delete phase with tasks. Move or delete tasks first.")
    
    # Remove phase
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$pull": {"action_plan.phases": {"id": phase_id}}}
    )
    
    return {"message": "Phase deleted"}


# ============== TEMPLATES ==============

@router.get("/council-rooms/templates")
async def get_action_plan_templates(current_user: dict = Depends(get_current_user)):
    """Get all available action plan templates"""
    from routes.council_rooms import ACTION_PLAN_TEMPLATES
    
    # Return templates with additional metadata
    templates = []
    for key, template in ACTION_PLAN_TEMPLATES.items():
        templates.append({
            "id": key,
            "name": template.get("name"),
            "description": template.get("description"),
            "sector": template.get("sector"),
            "icon": template.get("icon"),
            "phase_count": len(template.get("phases", [])),
            "total_tasks": sum(len(phase.get("tasks", [])) for phase in template.get("phases", []))
        })
    
    return {"templates": templates}


@router.post("/council-rooms/{room_id}/action-plan/apply-template")
async def apply_template(
    room_id: str,
    template_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Apply an action plan template to a council room"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Not authorized to apply templates")
    
    from routes.council_rooms import ACTION_PLAN_TEMPLATES
    
    template_id = template_data.get("template_id")
    template = ACTION_PLAN_TEMPLATES.get(template_id)
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Build action plan from template
    action_plan = {
        "template_id": template_id,
        "template_name": template.get("name"),
        "phases": []
    }
    
    current_date = datetime.now(timezone.utc)
    
    for i, phase_template in enumerate(template.get("phases", [])):
        phase_id = str(uuid.uuid4())
        phase = {
            "id": phase_id,
            "name": phase_template.get("name"),
            "description": "",
            "order": i,
            "status": "pending" if i > 0 else "in_progress",
            "duration_days": phase_template.get("duration_days", 30),
            "start_date": current_date.isoformat() if i == 0 else None,
            "end_date": None,
            "tasks": []
        }
        
        # Add tasks
        for task_title in phase_template.get("tasks", []):
            task_id = str(uuid.uuid4())
            phase["tasks"].append({
                "id": task_id,
                "title": task_title,
                "description": "",
                "priority": "medium",
                "due_date": None,
                "assigned_to": None,
                "status": "pending",
                "dependencies": [],
                "categories": [],
                "created_by": current_user["id"],
                "created_at": current_date.isoformat(),
                "updated_at": current_date.isoformat(),
                "completed_at": None,
                "order": phase["tasks"].__len__()
            })
        
        action_plan["phases"].append(phase)
    
    # Update room with new action plan
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$set": {"action_plan": action_plan}}
    )
    
    # Award points
    await award_points(current_user["id"], "template_applied", 25)
    
    return {"message": "Template applied", "action_plan": action_plan}


# ============== TASK DEPENDENCIES ==============

@router.get("/council-rooms/{room_id}/action-plan/dependencies")
async def get_task_dependencies(
    room_id: str,
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get dependencies for a task (what it depends on and what depends on it)"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "action_plan.phases.tasks": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Find the task and its dependencies
    depends_on = []  # Tasks this task depends on
    required_by = []  # Tasks that depend on this task
    
    if room.get("action_plan", {}).get("phases"):
        for phase in room["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                if task.get("id") == task_id:
                    # Get what this task depends on
                    for dep_id in task.get("dependencies", []):
                        depends_on.append({
                            "id": dep_id,
                            "task_title": next((t.get("title") for p in room["action_plan"]["phases"] 
                                             for t in p.get("tasks", []) if t.get("id") == dep_id), "Unknown")
                        })
                elif task_id in task.get("dependencies", []):
                    # This task is a dependency for another
                    required_by.append({
                        "id": task.get("id"),
                        "task_title": task.get("title")
                    })
    
    return {
        "task_id": task_id,
        "depends_on": depends_on,
        "required_by": required_by
    }


@router.post("/council-rooms/{room_id}/action-plan/tasks/{task_id}/dependencies")
async def add_task_dependency(
    room_id: str,
    task_id: str,
    dependency_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a dependency to a task"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Not authorized to manage dependencies")
    
    dependency_id = dependency_data.get("dependency_id")
    
    # Prevent circular dependency
    if dependency_id == task_id:
        raise HTTPException(status_code=400, detail="Cannot depend on self")
    
    # Add dependency
    await db.council_rooms.update_one(
        {"id": room_id, "action_plan.phases.tasks.id": task_id},
        {"$addToSet": {"action_plan.phases.$[].tasks.$[t].dependencies": dependency_id}},
        array_filters=[{"t.id": task_id}]
    )
    
    return {"message": "Dependency added"}


@router.delete("/council-rooms/{room_id}/action-plan/tasks/{task_id}/dependencies/{dependency_id}")
async def remove_task_dependency(
    room_id: str,
    task_id: str,
    dependency_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a dependency from a task"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Not authorized to manage dependencies")
    
    # Remove dependency
    await db.council_rooms.update_one(
        {"id": room_id, "action_plan.phases.tasks.id": task_id},
        {"$pull": {"action_plan.phases.$[].tasks.$[t].dependencies": dependency_id}},
        array_filters=[{"t.id": task_id}]
    )
    
    return {"message": "Dependency removed"}


# ============== PROGRESS & ANALYTICS ==============

@router.get("/council-rooms/{room_id}/action-plan/progress")
async def get_action_plan_progress(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get detailed progress information for the action plan"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "action_plan": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    action_plan = room.get("action_plan", {})
    
    # Calculate progress by phase
    phases_progress = []
    total_tasks = 0
    completed_tasks = 0
    
    now = datetime.now(timezone.utc)
    
    for phase in action_plan.get("phases", []):
        phase_tasks = phase.get("tasks", [])
        phase_completed = sum(1 for t in phase_tasks if t.get("completed"))
        phase_total = len(phase_tasks)
        
        total_tasks += phase_total
        completed_tasks += phase_completed
        
        # Calculate overdue tasks
        overdue = 0
        for task in phase_tasks:
            if not task.get("completed") and task.get("due_date"):
                due_date = datetime.fromisoformat(task["due_date"].replace("Z", "+00:00"))
                if due_date < now:
                    overdue += 1
        
        phases_progress.append({
            "phase_id": phase.get("id"),
            "phase_name": phase.get("name"),
            "status": phase.get("status"),
            "total_tasks": phase_total,
            "completed_tasks": phase_completed,
            "progress_percentage": round((phase_completed / phase_total * 100), 1) if phase_total > 0 else 0,
            "overdue_tasks": overdue,
            "is_blocked": phase.get("status") == "blocked"
        })
    
    # Find bottlenecks (phases with most blocked/overdue tasks)
    bottlenecks = [p for p in phases_progress if p.get("overdue_tasks") > 0 or p.get("is_blocked")]
    bottlenecks.sort(key=lambda x: (x.get("overdue_tasks", 0), not x.get("progress_percentage")), reverse=True)
    
    return {
        "room_id": room_id,
        "overall_progress": round((completed_tasks / total_tasks * 100), 1) if total_tasks > 0 else 0,
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": total_tasks - completed_tasks,
        "phases": phases_progress,
        "bottlenecks": bottlenecks[:3]
    }


@router.get("/council-rooms/{room_id}/action-plan/board")
async def get_task_board_view(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get Kanban-style board view of tasks grouped by status"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "action_plan": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Group tasks by status
    board = {
        "pending": [],
        "in_progress": [],
        "completed": [],
        "blocked": []
    }
    
    if room.get("action_plan", {}).get("phases"):
        for phase in room["action_plan"]["phases"]:
            for task in phase.get("tasks", []):
                status = task.get("status", "pending")
                if status not in board:
                    status = "pending"
                
                # Enrich with user details
                task_view = {
                    "id": task.get("id"),
                    "title": task.get("title"),
                    "priority": task.get("priority"),
                    "due_date": task.get("due_date"),
                    "phase_name": phase.get("name"),
                    "assigned_to": None
                }
                
                if task.get("assigned_to"):
                    user = await db.users.find_one(
                        {"id": task["assigned_to"]},
                        {"_id": 0, "full_name": 1, "avatar_url": 1}
                    )
                    if user:
                        task_view["assigned_to"] = {
                            "user_id": user["id"],
                            "full_name": user.get("full_name"),
                            "avatar_url": user.get("avatar_url")
                        }
                
                board[status].append(task_view)
    
    return {"board": board}