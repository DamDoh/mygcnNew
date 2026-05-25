"""
Council Rooms Routes for GCN Backend
Enhanced collaboration spaces with Action Plans, Roles, Decisions, Impact Metrics, and Cross-Chamber Links
Renamed from War Rooms to Council Rooms for more collaborative tone
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional, List
import uuid
import asyncio
import secrets

from core.database import db
from core.auth import get_current_user
from core.gamification import award_points
from core.websocket import ws_manager

from core.notifications import create_notification
from core.realtime_manager import realtime_manager, EventType
router = APIRouter(tags=["Council Rooms"])


# ============== ACTION PLAN TEMPLATES ==============
# Templates aligned with GCN's 7 Sectors (A-G)

ACTION_PLAN_TEMPLATES = {
    "arts_entertainment": {
        "name": "Arts & Entertainment Initiative",
        "description": "Cultural programs and creative industry development",
        "sector": "A",
        "icon": "palette",
        "phases": [
            {"name": "Creative Vision", "duration_days": 14, "tasks": [
                "Define artistic vision and cultural goals",
                "Identify key artists and creative leaders",
                "Survey community cultural needs",
                "Map existing arts infrastructure"
            ]},
            {"name": "Program Development", "duration_days": 30, "tasks": [
                "Design cultural programming",
                "Secure venues and partnerships",
                "Plan outreach to diverse communities",
                "Develop funding strategy"
            ]},
            {"name": "Creative Launch", "duration_days": 45, "tasks": [
                "Execute opening events and exhibitions",
                "Engage media and public relations",
                "Monitor audience engagement",
                "Document artistic outcomes"
            ]},
            {"name": "Cultural Impact", "duration_days": 60, "tasks": [
                "Measure cultural influence and reach",
                "Expand successful programs",
                "Build sustainable arts ecosystem",
                "Share learnings with global arts community"
            ]}
        ]
    },
    "business_commerce": {
        "name": "Business & Commerce Initiative",
        "description": "Economic development and sustainable business growth",
        "sector": "B",
        "icon": "chart-line",
        "phases": [
            {"name": "Market Analysis", "duration_days": 21, "tasks": [
                "Assess economic landscape and opportunities",
                "Identify key business stakeholders",
                "Map supply chains and market gaps",
                "Define measurable business outcomes"
            ]},
            {"name": "Strategy & Partnerships", "duration_days": 30, "tasks": [
                "Develop business framework",
                "Build industry coalitions",
                "Secure investment commitments",
                "Create market entry plans"
            ]},
            {"name": "Implementation", "duration_days": 60, "tasks": [
                "Launch business initiatives",
                "Support entrepreneurship programs",
                "Create job opportunities",
                "Monitor economic indicators"
            ]},
            {"name": "Sustainable Growth", "duration_days": 90, "tasks": [
                "Scale successful ventures",
                "Attract continued investment",
                "Build resilient business systems",
                "Measure community economic impact"
            ]}
        ]
    },
    "church_spirituality": {
        "name": "Church & Spirituality Initiative",
        "description": "Faith-based community development and spiritual outreach",
        "sector": "C",
        "icon": "church",
        "phases": [
            {"name": "Community Discernment", "duration_days": 14, "tasks": [
                "Assess spiritual needs of community",
                "Identify faith leaders and partners",
                "Map existing ministries and services",
                "Define mission and vision"
            ]},
            {"name": "Ministry Development", "duration_days": 30, "tasks": [
                "Design outreach programs",
                "Train volunteers and leaders",
                "Build interfaith partnerships",
                "Plan community events"
            ]},
            {"name": "Active Ministry", "duration_days": 60, "tasks": [
                "Execute community programs",
                "Provide pastoral care services",
                "Coordinate relief and support",
                "Document transformed lives"
            ]},
            {"name": "Kingdom Impact", "duration_days": 90, "tasks": [
                "Measure spiritual and social impact",
                "Expand successful ministries",
                "Build lasting faith communities",
                "Share testimony globally"
            ]}
        ]
    },
    "healthcare_medical": {
        "name": "Healthcare & Medical Initiative",
        "description": "Health systems improvement and medical intervention",
        "sector": "D",
        "icon": "heartbeat",
        "phases": [
            {"name": "Health Assessment", "duration_days": 14, "tasks": [
                "Assess healthcare needs and gaps",
                "Identify medical professionals and facilities",
                "Map disease patterns and risks",
                "Define health outcome targets"
            ]},
            {"name": "Resource Mobilization", "duration_days": 21, "tasks": [
                "Secure medical supplies and equipment",
                "Deploy healthcare teams",
                "Establish treatment protocols",
                "Build referral networks"
            ]},
            {"name": "Active Care", "duration_days": 60, "tasks": [
                "Execute medical interventions",
                "Monitor patient outcomes",
                "Train local healthcare workers",
                "Adapt to emerging health needs"
            ]},
            {"name": "Health Systems", "duration_days": 90, "tasks": [
                "Build sustainable health infrastructure",
                "Implement prevention programs",
                "Measure population health impact",
                "Share medical innovations globally"
            ]}
        ]
    },
    "education_academia": {
        "name": "Education & Academia Initiative",
        "description": "Educational transformation and academic excellence",
        "sector": "E",
        "icon": "graduation-cap",
        "phases": [
            {"name": "Educational Assessment", "duration_days": 21, "tasks": [
                "Evaluate current education gaps",
                "Gather input from educators and students",
                "Benchmark against global standards",
                "Define learning objectives"
            ]},
            {"name": "Curriculum Development", "duration_days": 45, "tasks": [
                "Design innovative curriculum",
                "Integrate technology and digital tools",
                "Train teachers and facilitators",
                "Develop assessment frameworks"
            ]},
            {"name": "Pilot Programs", "duration_days": 60, "tasks": [
                "Launch in selected institutions",
                "Monitor student outcomes and engagement",
                "Gather educator feedback",
                "Refine teaching approaches"
            ]},
            {"name": "Educational Scale", "duration_days": 120, "tasks": [
                "Expand successful programs nationally",
                "Build educator support networks",
                "Measure long-term learning impact",
                "Share with global education community"
            ]}
        ]
    },
    "family_community": {
        "name": "Family & Community Initiative",
        "description": "Strengthening families and building community bonds",
        "sector": "F",
        "icon": "users",
        "phases": [
            {"name": "Community Needs", "duration_days": 14, "tasks": [
                "Assess family and community needs",
                "Identify local leaders and champions",
                "Map existing support services",
                "Define family wellness goals"
            ]},
            {"name": "Program Design", "duration_days": 30, "tasks": [
                "Design family support programs",
                "Create parenting resources",
                "Build community partnerships",
                "Plan intergenerational activities"
            ]},
            {"name": "Community Engagement", "duration_days": 60, "tasks": [
                "Execute family programs",
                "Host community gatherings",
                "Provide counseling and support",
                "Document family transformations"
            ]},
            {"name": "Thriving Communities", "duration_days": 90, "tasks": [
                "Build sustainable family support systems",
                "Create self-sustaining community networks",
                "Measure family wellness indicators",
                "Share community models globally"
            ]}
        ]
    },
    "government_law": {
        "name": "Government & Law Initiative",
        "description": "Policy development and governance improvement",
        "sector": "G",
        "icon": "landmark",
        "phases": [
            {"name": "Policy Analysis", "duration_days": 21, "tasks": [
                "Assess current policy landscape",
                "Identify governance gaps and opportunities",
                "Engage government stakeholders",
                "Define policy objectives"
            ]},
            {"name": "Policy Development", "duration_days": 45, "tasks": [
                "Draft policy recommendations",
                "Build coalition support",
                "Conduct stakeholder consultations",
                "Prepare legislative frameworks"
            ]},
            {"name": "Implementation", "duration_days": 60, "tasks": [
                "Pilot policy initiatives",
                "Monitor compliance and outcomes",
                "Train government personnel",
                "Adjust based on feedback"
            ]},
            {"name": "Governance Impact", "duration_days": 120, "tasks": [
                "Scale successful policies nationally",
                "Build institutional capacity",
                "Measure governance improvements",
                "Share policy innovations globally"
            ]}
        ]
    },
    "custom": {
        "name": "Custom Action Plan",
        "description": "Create your own action plan structure",
        "sector": None,
        "icon": "puzzle-piece",
        "phases": []
    }
}

# ============== MEMBER ROLES ==============

MEMBER_ROLES = {
    "leader": {
        "name": "Chamber Leader",
        "description": "Guides the chamber, makes final decisions, manages members",
        "permissions": ["manage_members", "create_decisions", "vote", "message", "edit_plan", "close_chamber", "link_chambers"],
        "color": "#D4AF37",  # Gold
        "icon": "crown"
    },
    "facilitator": {
        "name": "Facilitator",
        "description": "Moderates discussions, ensures progress, keeps momentum",
        "permissions": ["create_decisions", "vote", "message", "edit_plan"],
        "color": "#8B5CF6",  # Purple
        "icon": "users-cog"
    },
    "expert": {
        "name": "Subject Expert",
        "description": "Provides domain expertise and technical guidance",
        "permissions": ["vote", "message", "add_insights"],
        "color": "#3B82F6",  # Blue
        "icon": "lightbulb"
    },
    "contributor": {
        "name": "Contributor",
        "description": "Active participant in discussions and tasks",
        "permissions": ["vote", "message"],
        "color": "#10B981",  # Green
        "icon": "hand-paper"
    },
    "observer": {
        "name": "Observer",
        "description": "Watches proceedings, learns, may be invited to contribute",
        "permissions": ["message"],
        "color": "#6B7280",  # Gray
        "icon": "eye"
    }
}


# ============== COUNCIL ROOMS CRUD ==============

@router.get("/council-rooms/templates")
async def get_action_plan_templates():
    """Get available action plan templates"""
    return {"templates": ACTION_PLAN_TEMPLATES}


@router.get("/council-rooms/roles")
async def get_member_roles():
    """Get available member roles"""
    return {"roles": MEMBER_ROLES}


@router.post("/council-rooms")
async def create_council_room(room_data: dict, current_user: dict = Depends(get_current_user)):
    """Create a new Council Room with optional action plan template"""
    room_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Generate encryption key
    encryption_key = secrets.token_urlsafe(32)
    
    # Get template if specified
    template_id = room_data.get("template_id", "custom")
    template = ACTION_PLAN_TEMPLATES.get(template_id, ACTION_PLAN_TEMPLATES["custom"])
    
    # Build action plan from template
    action_plan = None
    if template_id != "custom" and template.get("phases"):
        action_plan = {
            "template_id": template_id,
            "template_name": template["name"],
            "phases": []
        }
        
        current_date = datetime.now(timezone.utc)
        for i, phase in enumerate(template["phases"]):
            phase_id = str(uuid.uuid4())
            action_plan["phases"].append({
                "id": phase_id,
                "name": phase["name"],
                "order": i,
                "status": "pending" if i > 0 else "in_progress",
                "duration_days": phase["duration_days"],
                "tasks": [
                    {
                        "id": str(uuid.uuid4()),
                        "title": task,
                        "completed": False,
                        "assigned_to": None
                    } for task in phase["tasks"]
                ]
            })
    
    room_doc = {
        "id": room_id,
        "title": room_data.get("title"),
        "description": room_data.get("description", ""),
        "objective": room_data.get("objective", ""),
        "event_id": room_data.get("event_id"),
        "solution_id": room_data.get("solution_id"),
        "room_type": room_data.get("room_type", "standard"),
        "urgency": room_data.get("urgency"),
        "status": "active",
        "created_by": current_user["id"],
        "created_at": now,
        "members": [{
            "user_id": current_user["id"],
            "role": "leader",
            "joined_at": now
        }],
        "messages": [],
        "action_plan": action_plan,
        "decisions": [],
        "impact_metrics": {
            "people_reached": 0,
            "funds_mobilized": 0,
            "tasks_completed": 0,
            "decisions_made": 0,
            "sectors_engaged": [current_user.get("sector", "B")],
            "milestones_achieved": 0,
            "custom_metrics": []
        },
        "linked_chambers": [],
        "teams": room_data.get("initial_teams", []),  # Initial teams for the room
        "encryption_key": encryption_key,
        "visibility": room_data.get("visibility", "members_only"),  # members_only, council_visible, public
        "tags": room_data.get("tags", [])
    }
    
    await db.council_rooms.insert_one(room_doc)
    
    # Log activity - room created
    await log_room_activity(
        room_id=room_id,
        activity_type="room_created",
        description=f"{current_user.get('full_name', 'A leader')} created this council room",
        user_id=current_user["id"],
        metadata={"template": template_id}
    )
    
    # Award points for creating a council room
    await award_points(current_user["id"], "council_room_created", 50)
    
    return {k: v for k, v in room_doc.items() if k != "_id"}


@router.get("/council-rooms")
async def get_council_rooms(
    current_user: dict = Depends(get_current_user),
    status: str = None,
    search: str = None,
    limit: int = 50,
    skip: int = 0
):
    """Get user's council rooms with optional search and filtering"""
    query = {"members.user_id": current_user["id"]}
    
    # Apply status filter
    if status and status != "all":
        query["status"] = status
    
    # Apply search filter (search title, description, objective)
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"objective": {"$regex": search, "$options": "i"}}
        ]
    
    # Get total count for pagination
    total = await db.council_rooms.count_documents(query)
    
    rooms = await db.council_rooms.find(
        query,
        {"_id": 0, "messages": 0}
    ).skip(skip).limit(limit).to_list(limit)
    
    # Also check legacy war_rooms collection
    legacy_query = {"members.user_id": current_user["id"]}
    if status:
        legacy_query["status"] = status
    if search:
        legacy_query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}}
        ]
    
    legacy_rooms = await db.war_rooms.find(
        legacy_query,
        {"_id": 0, "messages": 0}
    ).skip(skip).limit(limit).to_list(limit)
    
    # Mark legacy rooms
    for room in legacy_rooms:
        room["is_legacy"] = True
    
    all_rooms = rooms + legacy_rooms
    
    return {
        "council_rooms": all_rooms,
        "total": total + await db.war_rooms.count_documents(legacy_query),
        "limit": limit,
        "skip": skip
    }


@router.get("/council-rooms/{room_id}")
async def get_council_room(room_id: str, current_user: dict = Depends(get_current_user)):
    """Get a specific council room with full details"""
    # Try new collection first
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    
    # Fall back to legacy war_rooms
    if not room:
        room = await db.war_rooms.find_one({"id": room_id}, {"_id": 0})
        if room:
            room["is_legacy"] = True
    
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check membership
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member of this council room")
    
    # Get member details
    member_ids = [m["user_id"] for m in room.get("members", [])]
    members = await db.users.find(
        {"id": {"$in": member_ids}},
        {"_id": 0, "password_hash": 0}
    ).to_list(100)
    room["members_details"] = members
    
    # Ensure encryption key exists
    if not room.get("encryption_key"):
        encryption_key = secrets.token_urlsafe(32)
        collection = db.council_rooms if not room.get("is_legacy") else db.war_rooms
        await collection.update_one(
            {"id": room_id},
            {"$set": {"encryption_key": encryption_key}}
        )
        room["encryption_key"] = encryption_key
    
    return room


# ============== MEMBER MANAGEMENT ==============

@router.post("/council-rooms/{room_id}/members")
async def add_member(room_id: str, member_data: dict, current_user: dict = Depends(get_current_user)):
    """Add a member to the council room with a specific role"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check if current user is leader or facilitator
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can add members")
    
    user_id = member_data.get("user_id")
    role = member_data.get("role", "contributor")
    
    if role not in MEMBER_ROLES:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    # Check if already a member
    is_member = any(m["user_id"] == user_id for m in room.get("members", []))
    if is_member:
        raise HTTPException(status_code=400, detail="User is already a member")
    
    # Get user info
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    member = {
        "user_id": user_id,
        "role": role,
        "joined_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.council_rooms.update_one(
        {"id": room_id},
        {
            "$push": {"members": member},
            "$addToSet": {"impact_metrics.sectors_engaged": user.get("sector", "B")}
        }
    )
    
    # Log activity - member joined
    await log_room_activity(
        room_id=room_id,
        activity_type="member_joined",
        description=f"{user.get('full_name', 'A new member')} joined as {role}",
        user_id=user_id,
        metadata={"role": role}
    )
    
    return {"message": "Member added", "member": member}


@router.patch("/council-rooms/{room_id}/members/{user_id}/role")
async def update_member_role(room_id: str, user_id: str, role_data: dict, current_user: dict = Depends(get_current_user)):
    """Update a member's role"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Only leader can change roles
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] != "leader":
        raise HTTPException(status_code=403, detail="Only the leader can change member roles")
    
    new_role = role_data.get("role")
    if new_role not in MEMBER_ROLES:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    await db.council_rooms.update_one(
        {"id": room_id, "members.user_id": user_id},
        {"$set": {"members.$.role": new_role}}
    )
    
    return {"message": "Role updated"}


@router.delete("/council-rooms/{room_id}/members/{user_id}")
async def remove_member(room_id: str, user_id: str, current_user: dict = Depends(get_current_user)):
    """Remove a member from the council room"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Only leader can remove members (or self)
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if user_id != current_user["id"] and (not current_member or current_member["role"] != "leader"):
        raise HTTPException(status_code=403, detail="Only the leader can remove members")
    
    # Prevent leader from leaving if other members exist
    target_member = next((m for m in room.get("members", []) if m["user_id"] == user_id), None)
    if target_member and target_member["role"] == "leader" and len(room.get("members", [])) > 1:
        raise HTTPException(status_code=400, detail="Transfer leadership before leaving")
    
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$pull": {"members": {"user_id": user_id}}}
    )
    
    return {"message": "Member removed"}


# ============== MESSAGING ==============

async def broadcast_council_room_message(room_id: str, message: dict, exclude_user: str = None):
    """Broadcast message to council room members via WebSocket"""
    await ws_manager.broadcast_to_war_room(room_id, {
        "type": "council_room_message",
        "room_id": room_id,
        "message": message
    }, exclude_user)


@router.post("/council-rooms/{room_id}/messages")
async def post_message(room_id: str, message_data: dict, current_user: dict = Depends(get_current_user)):
    """Post a message to the council room"""
    # Try new collection first
    room = await db.council_rooms.find_one({"id": room_id})
    collection = db.council_rooms
    
    if not room:
        room = await db.war_rooms.find_one({"id": room_id})
        collection = db.war_rooms
    
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    message = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "content": message_data.get("content"),
        "message_type": message_data.get("message_type", "text"),  # text, decision_ref, milestone_ref, insight
        "encrypted": message_data.get("encrypted", False),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await collection.update_one({"id": room_id}, {"$push": {"messages": message}})
    
    # Log activity
    await log_room_activity(
        room_id=room_id,
        activity_type="message",
        description=f"{current_user.get('full_name', 'A member')} posted a message",
        user_id=current_user["id"],
        metadata={"message_type": message.get("message_type")}
    )
    
    # Broadcast to WebSocket subscribers
    asyncio.create_task(broadcast_council_room_message(room_id, message, current_user["id"]))
    
    return {"message": message}


# ============== DECISIONS ==============

@router.post("/council-rooms/{room_id}/decisions")
async def create_decision(room_id: str, decision_data: dict, current_user: dict = Depends(get_current_user)):
    """Create a decision for voting"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check permissions
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can create decisions")
    
    decision_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    decision = {
        "id": decision_id,
        "title": decision_data.get("title"),
        "description": decision_data.get("description", ""),
        "decision_type": decision_data.get("decision_type", "approval"),  # approval, selection, priority
        "options": decision_data.get("options", ["Approve", "Reject", "Abstain"]),
        "status": "open",
        "created_by": current_user["id"],
        "created_at": now,
        "deadline": decision_data.get("deadline"),
        "votes": [],
        "result": None,
        "resolved_at": None
    }
    
    await db.council_rooms.update_one(
        {"id": room_id},
        {
            "$push": {"decisions": decision},
            "$inc": {"impact_metrics.decisions_made": 1}
        }
    )
    
    return {"decision": decision}


@router.post("/council-rooms/{room_id}/decisions/{decision_id}/vote")
async def vote_on_decision(room_id: str, decision_id: str, vote_data: dict, current_user: dict = Depends(get_current_user)):
    """Cast a vote on a decision"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check membership
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Check if role can vote
    role_permissions = MEMBER_ROLES.get(current_member["role"], {}).get("permissions", [])
    if "vote" not in role_permissions:
        raise HTTPException(status_code=403, detail="Your role cannot vote")
    
    # Find decision
    decision = next((d for d in room.get("decisions", []) if d["id"] == decision_id), None)
    if not decision:
        raise HTTPException(status_code=404, detail="Decision not found")
    
    if decision["status"] != "open":
        raise HTTPException(status_code=400, detail="Decision is no longer open for voting")
    
    # Check if already voted
    existing_vote = next((v for v in decision.get("votes", []) if v["user_id"] == current_user["id"]), None)
    
    vote = {
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "choice": vote_data.get("choice"),
        "comment": vote_data.get("comment", ""),
        "voted_at": datetime.now(timezone.utc).isoformat()
    }
    
    if existing_vote:
        # Update existing vote
        await db.council_rooms.update_one(
            {"id": room_id, "decisions.id": decision_id, "decisions.votes.user_id": current_user["id"]},
            {"$set": {"decisions.$.votes.$[v]": vote}},
            array_filters=[{"v.user_id": current_user["id"]}]
        )
    else:
        # Add new vote
        await db.council_rooms.update_one(
            {"id": room_id, "decisions.id": decision_id},
            {"$push": {"decisions.$.votes": vote}}
        )
    
    return {"vote": vote}


@router.patch("/council-rooms/{room_id}/decisions/{decision_id}/resolve")
async def resolve_decision(room_id: str, decision_id: str, resolve_data: dict, current_user: dict = Depends(get_current_user)):
    """Resolve a decision"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Only leader can resolve
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] != "leader":
        raise HTTPException(status_code=403, detail="Only the leader can resolve decisions")
    
    await db.council_rooms.update_one(
        {"id": room_id, "decisions.id": decision_id},
        {"$set": {
            "decisions.$.status": "resolved",
            "decisions.$.result": resolve_data.get("result"),
            "decisions.$.resolved_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "Decision resolved"}


# ============== ACTION PLAN MANAGEMENT ==============

@router.patch("/council-rooms/{room_id}/action-plan/tasks/{task_id}")
async def update_task(room_id: str, task_id: str, task_data: dict, current_user: dict = Depends(get_current_user)):
    """Update a task in the action plan"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Find and update the task
    action_plan = room.get("action_plan")
    if not action_plan:
        raise HTTPException(status_code=400, detail="No action plan exists")
    
    task_found = False
    for phase in action_plan.get("phases", []):
        for task in phase.get("tasks", []):
            if task["id"] == task_id:
                task_found = True
                if "completed" in task_data:
                    task["completed"] = task_data["completed"]
                    if task_data["completed"]:
                        task["completed_by"] = current_user["id"]
                        task["completed_at"] = datetime.now(timezone.utc).isoformat()
                if "assigned_to" in task_data:
                    task["assigned_to"] = task_data["assigned_to"]
                break
        if task_found:
            break
    
    if not task_found:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Update metrics if task completed
    update_query = {"$set": {"action_plan": action_plan}}
    if task_data.get("completed"):
        update_query["$inc"] = {"impact_metrics.tasks_completed": 1}
    
    await db.council_rooms.update_one({"id": room_id}, update_query)
    
    return {"message": "Task updated"}


@router.patch("/council-rooms/{room_id}/action-plan/phases/{phase_id}/status")
async def update_phase_status(room_id: str, phase_id: str, status_data: dict, current_user: dict = Depends(get_current_user)):
    """Update a phase status"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    action_plan = room.get("action_plan")
    if not action_plan:
        raise HTTPException(status_code=400, detail="No action plan exists")
    
    new_status = status_data.get("status")  # pending, in_progress, completed
    
    for phase in action_plan.get("phases", []):
        if phase["id"] == phase_id:
            phase["status"] = new_status
            if new_status == "completed":
                phase["completed_at"] = datetime.now(timezone.utc).isoformat()
            break
    
    update_query = {"$set": {"action_plan": action_plan}}
    if new_status == "completed":
        update_query["$inc"] = {"impact_metrics.milestones_achieved": 1}
    
    await db.council_rooms.update_one({"id": room_id}, update_query)
    
    return {"message": "Phase status updated"}


# ============== IMPACT METRICS ==============

@router.patch("/council-rooms/{room_id}/impact-metrics")
async def update_impact_metrics(room_id: str, metrics_data: dict, current_user: dict = Depends(get_current_user)):
    """Update impact metrics for the council room"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check permissions
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can update metrics")
    
    update_fields = {}
    if "people_reached" in metrics_data:
        update_fields["impact_metrics.people_reached"] = metrics_data["people_reached"]
    if "funds_mobilized" in metrics_data:
        update_fields["impact_metrics.funds_mobilized"] = metrics_data["funds_mobilized"]
    if "custom_metrics" in metrics_data:
        update_fields["impact_metrics.custom_metrics"] = metrics_data["custom_metrics"]
    
    if update_fields:
        await db.council_rooms.update_one({"id": room_id}, {"$set": update_fields})
    
    return {"message": "Metrics updated"}


@router.post("/council-rooms/{room_id}/impact-metrics/custom")
async def add_custom_metric(room_id: str, metric_data: dict, current_user: dict = Depends(get_current_user)):
    """Add a custom impact metric"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    metric = {
        "id": str(uuid.uuid4()),
        "name": metric_data.get("name"),
        "value": metric_data.get("value", 0),
        "unit": metric_data.get("unit", ""),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$push": {"impact_metrics.custom_metrics": metric}}
    )
    
    return {"metric": metric}


# ============== ACTIVITY LOG ==============

@router.get("/council-rooms/{room_id}/activity")
async def get_room_activity(room_id: str, limit: int = 20, current_user: dict = Depends(get_current_user)):
    """Get recent activity log for a council room"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        room = await db.war_rooms.find_one({"id": room_id})
    
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check membership
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member of this council room")
    
    # Get activity log from room document
    activity_log = room.get("activity_log", [])
    
    # Sort by timestamp (most recent first) and limit
    sorted_activity = sorted(
        activity_log, 
        key=lambda x: x.get("timestamp", ""), 
        reverse=True
    )[:limit]
    
    return {
        "activity": sorted_activity,
        "total": len(activity_log)
    }


async def log_room_activity(room_id: str, activity_type: str, description: str, user_id: str, metadata: dict = None):
    """Helper function to log activity in a council room"""
    activity = {
        "type": activity_type,
        "description": description,
        "user_id": user_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if metadata:
        activity["metadata"] = metadata
    
    # Try council_rooms first, then war_rooms
    result = await db.council_rooms.update_one(
        {"id": room_id},
        {"$push": {"activity_log": {"$each": [activity], "$position": 0}}}
    )
    
    if result.modified_count == 0:
        # Try war_rooms
        await db.war_rooms.update_one(
            {"id": room_id},
            {"$push": {"activity_log": {"$each": [activity], "$position": 0}}}
        )


# ============== CROSS-CHAMBER COLLABORATION ==============

@router.post("/council-rooms/{room_id}/link")
async def link_chambers(room_id: str, link_data: dict, current_user: dict = Depends(get_current_user)):
    """Link two council rooms for cross-collaboration"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check permissions
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] != "leader":
        raise HTTPException(status_code=403, detail="Only leaders can link chambers")
    
    target_room_id = link_data.get("target_room_id")
    link_type = link_data.get("link_type", "related")  # related, parent, child, partner
    
    target_room = await db.council_rooms.find_one({"id": target_room_id})
    if not target_room:
        raise HTTPException(status_code=404, detail="Target council room not found")
    
    link = {
        "room_id": target_room_id,
        "room_title": target_room.get("title"),
        "link_type": link_type,
        "linked_at": datetime.now(timezone.utc).isoformat(),
        "linked_by": current_user["id"]
    }
    
    # Add link to both rooms
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$push": {"linked_chambers": link}}
    )
    
    reverse_link = {
        "room_id": room_id,
        "room_title": room.get("title"),
        "link_type": "partner" if link_type == "partner" else ("child" if link_type == "parent" else ("parent" if link_type == "child" else "related")),
        "linked_at": datetime.now(timezone.utc).isoformat(),
        "linked_by": current_user["id"]
    }
    
    await db.council_rooms.update_one(
        {"id": target_room_id},
        {"$push": {"linked_chambers": reverse_link}}
    )
    
    return {"message": "Chambers linked", "link": link}


@router.delete("/council-rooms/{room_id}/link/{target_room_id}")
async def unlink_chambers(room_id: str, target_room_id: str, current_user: dict = Depends(get_current_user)):
    """Remove link between council rooms"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Check permissions
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] != "leader":
        raise HTTPException(status_code=403, detail="Only leaders can unlink chambers")
    
    # Remove from both rooms
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$pull": {"linked_chambers": {"room_id": target_room_id}}}
    )
    
    await db.council_rooms.update_one(
        {"id": target_room_id},
        {"$pull": {"linked_chambers": {"room_id": room_id}}}
    )
    
    return {"message": "Chambers unlinked"}


# ============== LEGACY SUPPORT ==============
# These endpoints maintain compatibility with existing war-rooms routes

@router.get("/war-rooms")
async def get_war_rooms_legacy(current_user: dict = Depends(get_current_user)):
    """Legacy endpoint - redirects to council rooms"""
    return await get_council_rooms(current_user)


@router.get("/war-rooms/{room_id}")
async def get_war_room_legacy(room_id: str, current_user: dict = Depends(get_current_user)):
    """Legacy endpoint - redirects to council rooms"""
    return await get_council_room(room_id, current_user)


@router.post("/war-rooms/{room_id}/messages")
async def post_war_room_message_legacy(room_id: str, message_data: dict, current_user: dict = Depends(get_current_user)):
    """Legacy endpoint - redirects to council rooms"""
    return await post_message(room_id, message_data, current_user)


# ============== MILESTONES (merged from War Rooms) ==============

@router.post("/council-rooms/{room_id}/milestones")
async def create_milestone(room_id: str, milestone_data: dict, current_user: dict = Depends(get_current_user)):
    """Create a milestone for a council room"""
    room = await db.council_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")

    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member of this room")

    milestone_id = str(uuid.uuid4())
    milestone_doc = {
        "id": milestone_id,
        "room_id": room_id,
        "title": milestone_data.get("title"),
        "description": milestone_data.get("description", ""),
        "assigned_to": milestone_data.get("assigned_to"),
        "due_date": milestone_data.get("due_date"),
        "status": "pending",
        "created_by": current_user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    await db.milestones.insert_one(milestone_doc)

    await log_room_activity(
        room_id=room_id,
        activity_type="milestone_created",
        description=f"{current_user.get('full_name', 'A leader')} created milestone: {milestone_doc['title']}",
        user_id=current_user["id"],
        metadata={"milestone_id": milestone_id}
    )

    return {k: v for k, v in milestone_doc.items() if k != "_id"}


@router.get("/council-rooms/{room_id}/milestones")
async def get_room_milestones(room_id: str, current_user: dict = Depends(get_current_user)):
    """Get milestones for a council room"""
    milestones = await db.milestones.find(
        {"room_id": room_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return {"milestones": milestones}


@router.patch("/council-rooms/{room_id}/milestones/{milestone_id}")
async def update_milestone(room_id: str, milestone_id: str, update_data: dict, current_user: dict = Depends(get_current_user)):
    """Update a milestone"""
    milestone = await db.milestones.find_one({"id": milestone_id, "room_id": room_id})
    if not milestone:
        raise HTTPException(status_code=404, detail="Milestone not found")

    allowed = {"title", "description", "status", "assigned_to", "due_date"}
    update_dict = {k: v for k, v in update_data.items() if k in allowed}

    if update_dict.get("status") == "completed" and milestone.get("status") != "completed":
        update_dict["completed_at"] = datetime.now(timezone.utc).isoformat()
        if milestone.get("assigned_to"):
            await db.users.update_one({"id": milestone["assigned_to"]}, {"$inc": {"milestones_completed": 1}})
            await award_points(milestone["assigned_to"], "milestone_completed", 25)

        await db.council_rooms.update_one(
            {"id": room_id},
            {"$inc": {"impact_metrics.milestones_achieved": 1}}
        )

    await db.milestones.update_one({"id": milestone_id}, {"$set": update_dict})
    return await db.milestones.find_one({"id": milestone_id}, {"_id": 0})


# ============== ROOM INVITE LINKS ==============

@router.post("/council-rooms/{room_id}/invite")
async def create_room_invite(
    room_id: str,
    invite_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Generate an invite link for a council room"""
    import secrets
    from datetime import timedelta
    
    # Verify room exists and user is leader/facilitator
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "title": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can create invite links")
    
    # Generate invite code
    expires_in_hours = invite_data.get("expires_in_hours", 72)
    max_uses = invite_data.get("max_uses", None)
    default_role = invite_data.get("default_role", "contributor")
    
    # Validate role
    valid_roles = ["leader", "facilitator", "expert", "contributor", "observer"]
    if default_role not in valid_roles:
        default_role = "contributor"
    
    invite_code = secrets.token_urlsafe(16)
    now = datetime.now(timezone.utc)
    expires_at = (now + timedelta(hours=expires_in_hours)).isoformat()
    
    invite = {
        "code": invite_code,
        "room_id": room_id,
        "room_name": room.get("title"),
        "created_by": current_user["id"],
        "created_at": now.isoformat(),
        "expires_at": expires_at,
        "max_uses": max_uses,
        "uses": 0,
        "default_role": default_role,
        "active": True
    }
    
    # Store invite in room
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$push": {"invites": invite}}
    )
    
    return {
        "invite_code": invite_code,
        "room_id": room_id,
        "room_name": room.get("title"),
        "expires_at": expires_at,
        "max_uses": max_uses,
        "default_role": default_role,
        "join_url": f"/join-council-room?code={invite_code}"
    }


@router.get("/council-rooms/{room_id}/invites")
async def get_room_invites(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get all invite links for a council room"""
    # Verify room exists and user is member
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "invites": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can view invites")
    
    invites = room.get("invites", [])
    
    # Filter out sensitive data and add status
    now = datetime.now(timezone.utc)
    result = []
    for invite in invites:
        expires = datetime.fromisoformat(invite.get("expires_at", now.isoformat()))
        is_expired = expires < now
        is_active = invite.get("active", True) and not is_expired
        
        # Check max uses
        if invite.get("max_uses") and invite.get("uses", 0) >= invite["max_uses"]:
            is_active = False
        
        result.append({
            "invite_code": invite.get("code"),
            "created_at": invite.get("created_at"),
            "expires_at": invite.get("expires_at"),
            "max_uses": invite.get("max_uses"),
            "uses": invite.get("uses", 0),
            "default_role": invite.get("default_role"),
            "active": is_active,
            "status": "active" if is_active else ("expired" if is_expired else "depleted")
        })
    
    return {"invites": result}


@router.delete("/council-rooms/{room_id}/invites/{invite_code}")
async def revoke_room_invite(
    room_id: str,
    invite_code: str,
    current_user: dict = Depends(get_current_user)
):
    """Revoke an invite link"""
    # Verify room exists and user is leader/facilitator
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can revoke invites")
    
    # Deactivate invite
    await db.council_rooms.update_one(
        {"id": room_id, "invites.code": invite_code},
        {"$set": {"invites.$.active": False}}
    )
    
    return {"message": "Invite revoked successfully"}


@router.post("/council-rooms/join")
async def join_via_invite(
    join_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Join a council room using an invite code"""
    invite_code = join_data.get("invite_code")
    if not invite_code:
        raise HTTPException(status_code=400, detail="Invite code required")
    
    # Find the room with this invite
    room = await db.council_rooms.find_one(
        {"invites": {"$elemMatch": {"code": invite_code, "active": True}}},
        {"_id": 0, "id": 1, "title": 1, "members": 1, "invites": 1}
    )
    
    if not room:
        raise HTTPException(status_code=404, detail="Invalid or expired invite code")
    
    invite = room.get("invites", [{}])[0]
    
    # Check expiration
    now = datetime.now(timezone.utc)
    expires = datetime.fromisoformat(invite.get("expires_at", now.isoformat()))
    if expires < now:
        raise HTTPException(status_code=400, detail="Invite code has expired")
    
    # Check max uses
    if invite.get("max_uses") and invite.get("uses", 0) >= invite["max_uses"]:
        raise HTTPException(status_code=400, detail="Invite code has reached maximum uses")
    
    # Check if already a member
    is_already_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if is_already_member:
        raise HTTPException(status_code=400, detail="You are already a member of this room")
    
    # Add user as member
    default_role = invite.get("default_role", "contributor")
    new_member = {
        "user_id": current_user["id"],
        "role": default_role,
        "joined_at": now.isoformat()
    }
    
    await db.council_rooms.update_one(
        {"id": room["id"]},
        {
            "$push": {"members": new_member},
            "$inc": {"invites.$.uses": 1}
        }
    )
    
    return {
        "message": "Successfully joined council room",
        "room_id": room["id"],
        "room_name": room.get("title"),
        "role": default_role
    }


# ============== ROOM SETTINGS ==============

@router.get("/council-rooms/{room_id}/settings")
async def get_room_settings(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get room settings (leaders/facilitators only)"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1, "settings": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Verify membership and role
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] not in ["leader", "facilitator"]:
        raise HTTPException(status_code=403, detail="Only leaders and facilitators can view settings")
    
    # Return settings with defaults
    settings = room.get("settings", {
        "visibility": "private",
        "allow_member_invites": True,
        "require_approval": False,
        "enable_chat": True,
        "enable_discussions": True,
        "enable_ai_tools": True,
        "allow_files": True,
        "max_file_size_mb": 10,
        "auto_close_days": None,
        "default_role": "contributor"
    })
    
    return {"settings": settings}


@router.patch("/council-rooms/{room_id}/settings")
async def update_room_settings(
    room_id: str,
    settings_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update room settings (leaders only)"""
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    # Verify leader role only
    current_member = next((m for m in room.get("members", []) if m["user_id"] == current_user["id"]), None)
    if not current_member or current_member["role"] != "leader":
        raise HTTPException(status_code=403, detail="Only room leaders can update settings")
    
    # Allowed settings fields
    allowed_settings = [
        "visibility", "allow_member_invites", "require_approval",
        "enable_chat", "enable_discussions", "enable_ai_tools",
        "allow_files", "max_file_size_mb", "auto_close_days", "default_role"
    ]
    
    # Filter to only allowed fields
    settings_update = {k: v for k, v in settings_data.items() if k in allowed_settings}
    
    if not settings_update:
        raise HTTPException(status_code=400, detail="No valid settings to update")
    
    # Validate visibility
    if "visibility" in settings_update and settings_update["visibility"] not in ["public", "private", "hidden"]:
        raise HTTPException(status_code=400, detail="Invalid visibility value")
    
    # Validate default role
    if "default_role" in settings_update and settings_update["default_role"] not in ["contributor", "expert", "observer"]:
        raise HTTPException(status_code=400, detail="Invalid default role")
    
    # Update settings
    await db.council_rooms.update_one(
        {"id": room_id},
        {"$set": {"settings": settings_update, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Settings updated successfully", "settings": settings_update}


# ============== NOTIFICATION PREFERENCES ==============

@router.get("/council-rooms/{room_id}/notifications")
async def get_room_notification_preferences(
    room_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get user's notification preferences for a room"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Get user's preferences for this room
    prefs = await db.user_room_notification_prefs.find_one({
        "user_id": current_user["id"],
        "room_id": room_id
    })
    
    # Default preferences
    default_prefs = {
        "room_id": room_id,
        "user_id": current_user["id"],
        "message_notifications": True,
        "mention_notifications": True,
        "decision_notifications": True,
        "milestone_notifications": True,
        "meeting_notifications": True,
        "digest_frequency": "daily",  # instant, daily, weekly, none
        "email_notifications": True,
        "push_notifications": True
    }
    
    if prefs:
        return {"preferences": {**default_prefs, **prefs}}
    
    return {"preferences": default_prefs}


@router.patch("/council-rooms/{room_id}/notifications")
async def update_room_notification_preferences(
    room_id: str,
    prefs_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update user's notification preferences for a room"""
    # Verify membership
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    # Allowed preference fields
    allowed_prefs = [
        "message_notifications", "mention_notifications", "decision_notifications",
        "milestone_notifications", "meeting_notifications", "digest_frequency",
        "email_notifications", "push_notifications"
    ]
    
    # Filter to only allowed fields
    prefs_update = {k: v for k, v in prefs_data.items() if k in allowed_prefs}
    
    if not prefs_update:
        raise HTTPException(status_code=400, detail="No valid preferences to update")
    
    # Validate digest frequency
    if "digest_frequency" in prefs_update and prefs_update["digest_frequency"] not in ["instant", "daily", "weekly", "none"]:
        raise HTTPException(status_code=400, detail="Invalid digest frequency")
    
    # Upsert preferences
    prefs_update["room_id"] = room_id
    prefs_update["user_id"] = current_user["id"]
    prefs_update["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.user_room_notification_prefs.update_one(
        {"user_id": current_user["id"], "room_id": room_id},
        {"$set": prefs_update},
        upsert=True
    )
    
    return {"message": "Notification preferences updated", "preferences": prefs_update}
