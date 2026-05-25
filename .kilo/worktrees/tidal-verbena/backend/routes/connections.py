"""
Connections Routes for GCN Backend
Handles networking connections between users
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from datetime import datetime, timezone
import uuid

from core.database import db, SECTORS
from core.auth import get_current_user
from core.notifications import create_notification
from core.gamification import award_points
from core.ai_service import get_ai_suggestions, generate_smart_intro, find_experts_for_challenge, generate_content_recommendations
from routes.push import send_push_notification_to_user
from models.schemas import ConnectionRequest

router = APIRouter(prefix="/connections", tags=["Connections"])


@router.post("/request")
async def send_connection_request(request: ConnectionRequest, current_user: dict = Depends(get_current_user)):
    """Send a connection request to another user"""
    target = await db.users.find_one({"id": request.target_user_id})
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if connection already exists
    existing = await db.connections.find_one({
        "$or": [
            {"requester_id": current_user["id"], "target_id": request.target_user_id},
            {"requester_id": request.target_user_id, "target_id": current_user["id"]}
        ]
    })
    if existing:
        raise HTTPException(status_code=400, detail="Connection already exists or pending")
    
    connection_doc = {
        "id": str(uuid.uuid4()),
        "requester_id": current_user["id"],
        "target_id": request.target_user_id,
        "message": request.message,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.connections.insert_one(connection_doc)
    
    # Create notification for the target user
    await create_notification(
        user_id=request.target_user_id,
        notif_type="connection_request",
        title="New Connection Request",
        message=f"{current_user['full_name']} wants to connect with you",
        link="/network",
        related_id=connection_doc["id"]
    )
    
    # Send push notification for connection request
    target_user = await db.users.find_one({"id": request.target_user_id}, {"_id": 0})
    if target_user:
        await send_push_notification_to_user(
            user_id=request.target_user_id,
            title="New Connection Request",
            body=f"{current_user['full_name']} wants to connect with you",
            data={"type": "connection_request", "connectionId": connection_doc["id"]},
            tag="connection_request"
        )

    return {"message": "Connection request sent", "connection": {k: v for k, v in connection_doc.items() if k != "_id"}}


@router.post("/{connection_id}/accept")
async def accept_connection(connection_id: str, current_user: dict = Depends(get_current_user)):
    """Accept a connection request"""
    connection = await db.connections.find_one({"id": connection_id, "target_id": current_user["id"]})
    if not connection:
        raise HTTPException(status_code=404, detail="Connection request not found")
    
    await db.connections.update_one(
        {"id": connection_id},
        {"$set": {"status": "accepted", "accepted_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Update connection counts
    await db.users.update_one({"id": connection["requester_id"]}, {"$inc": {"connections_count": 1}})
    await db.users.update_one({"id": connection["target_id"]}, {"$inc": {"connections_count": 1}})
    
    # Award points
    await award_points(current_user["id"], "connection_made", 10)
    await award_points(connection["requester_id"], "connection_made", 10)
    
    # Notify the requester that their connection was accepted
    requester = await db.users.find_one({"id": connection["requester_id"]}, {"_id": 0})
    if requester:
        await create_notification(
            user_id=connection["requester_id"],
            notif_type="connection_accepted",
            title="Connection Accepted!",
            message=f"{current_user['full_name']} accepted your connection request",
            link="/connections",
            related_id=connection["id"]
        )
    
    return {"message": "Connection accepted"}


@router.post("/{connection_id}/decline")
async def decline_connection(connection_id: str, current_user: dict = Depends(get_current_user)):
    """Decline a connection request"""
    connection = await db.connections.find_one({"id": connection_id, "target_id": current_user["id"]})
    if not connection:
        raise HTTPException(status_code=404, detail="Connection request not found")
    
    await db.connections.delete_one({"id": connection_id})
    
    return {"message": "Connection declined"}


@router.delete("/{connection_id}")
async def remove_connection(connection_id: str, current_user: dict = Depends(get_current_user)):
    """Remove an existing connection (unconnect)"""
    connection = await db.connections.find_one({
        "id": connection_id,
        "$or": [
            {"requester_id": current_user["id"]},
            {"target_id": current_user["id"]}
        ]
    })
    if not connection:
        raise HTTPException(status_code=404, detail="Connection not found")
    
    # Update connection counts
    other_id = connection["target_id"] if connection["requester_id"] == current_user["id"] else connection["requester_id"]
    await db.users.update_one({"id": current_user["id"]}, {"$inc": {"connections_count": -1}})
    await db.users.update_one({"id": other_id}, {"$inc": {"connections_count": -1}})
    
    await db.connections.delete_one({"id": connection_id})
    
    return {"message": "Connection removed"}


@router.get("")
async def get_connections(
    page: int = 1,
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """Get accepted connections with pagination"""
    skip = (page - 1) * limit
    
    # Get total count for pagination
    total = await db.connections.count_documents({
        "$or": [
            {"requester_id": current_user["id"], "status": "accepted"},
            {"target_id": current_user["id"], "status": "accepted"}
        ]
    })
    
    connections = await db.connections.find({
        "$or": [
            {"requester_id": current_user["id"], "status": "accepted"},
            {"target_id": current_user["id"], "status": "accepted"}
        ]
    }, {"_id": 0}).skip(skip).limit(limit).to_list(limit)
    
    # Bulk fetch user details (optimized - avoids N+1 queries)
    other_ids = [
        conn["target_id"] if conn["requester_id"] == current_user["id"] else conn["requester_id"]
        for conn in connections
    ]
    
    if other_ids:
        users = await db.users.find(
            {"id": {"$in": other_ids}},
            {"_id": 0, "password_hash": 0}
        ).to_list(len(other_ids))
        user_map = {u["id"]: u for u in users}
    else:
        user_map = {}
    
    connection_users = []
    for conn in connections:
        other_id = conn["target_id"] if conn["requester_id"] == current_user["id"] else conn["requester_id"]
        user = user_map.get(other_id)
        if user:
            connection_users.append({"connection": conn, "user": user})
    
    return {
        "connections": connection_users,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit
        }
    }


@router.get("/status/{user_id}")
async def get_connection_status(user_id: str, current_user: dict = Depends(get_current_user)):
    """Check connection status with another user"""
    # Check for any connection between the users
    connection = await db.connections.find_one({
        "$or": [
            {"requester_id": current_user["id"], "target_id": user_id},
            {"requester_id": user_id, "target_id": current_user["id"]}
        ]
    }, {"_id": 0})
    
    if not connection:
        return {"status": "none", "connection": None}
    
    if connection["status"] == "accepted":
        return {"status": "connected", "connection": connection}
    elif connection["status"] == "pending":
        # Check who sent the request
        if connection["requester_id"] == current_user["id"]:
            return {"status": "pending", "connection": connection}
        else:
            return {"status": "received", "connection": connection}
    
    return {"status": connection["status"], "connection": connection}


@router.get("/pending")
async def get_pending_connections(current_user: dict = Depends(get_current_user)):
    """Get pending connection requests"""
    pending = await db.connections.find({
        "target_id": current_user["id"],
        "status": "pending"
    }, {"_id": 0}).to_list(100)
    
    # Bulk fetch requester details (optimized - avoids N+1 queries)
    requester_ids = [conn["requester_id"] for conn in pending]
    
    if requester_ids:
        users = await db.users.find(
            {"id": {"$in": requester_ids}},
            {"_id": 0, "password_hash": 0}
        ).to_list(len(requester_ids))
        user_map = {u["id"]: u for u in users}
    else:
        user_map = {}
    
    for conn in pending:
        conn["requester"] = user_map.get(conn["requester_id"])
    
    return {"pending": pending}


@router.get("/suggestions")
async def get_connection_suggestions(current_user: dict = Depends(get_current_user)):
    """AI-powered connection suggestions"""
    # Get users from complementary sectors
    sector_pairs = {'A': ['B', 'C'], 'B': ['A', 'G'], 'C': ['A', 'F'], 'D': ['E', 'F'], 'E': ['D', 'G'], 'F': ['C', 'D'], 'G': ['B', 'E']}
    complementary = sector_pairs.get(current_user.get("sector", "B"), ["A", "G"])
    
    # Get existing connections
    existing_connections = await db.connections.find({
        "$or": [
            {"requester_id": current_user["id"]},
            {"target_id": current_user["id"]}
        ]
    }).to_list(500)
    
    connected_ids = set()
    for conn in existing_connections:
        connected_ids.add(conn["requester_id"])
        connected_ids.add(conn["target_id"])
    connected_ids.add(current_user["id"])
    
    # Find suggestions
    suggestions = await db.users.find({
        "id": {"$nin": list(connected_ids)},
        "sector": {"$in": complementary}
    }, {"_id": 0, "password_hash": 0}).limit(10).to_list(10)
    
    # Get AI reasoning for suggestions
    if suggestions:
        context = f"Current user: {current_user['full_name']} in {SECTORS.get(current_user.get('sector', 'B'), {}).get('name', 'Business')}. Suggest why they should connect with leaders in {', '.join([SECTORS.get(s, {}).get('name', s) for s in complementary])} sectors for global impact."
        ai_reasoning = await get_ai_suggestions(context, "match")
        
        return {"suggestions": suggestions, "ai_reasoning": ai_reasoning}
    
    return {"suggestions": [], "ai_reasoning": "Build your network by connecting with leaders from complementary sectors."}


# ==================== AI NETWORKING FEATURES ====================


@router.get("/smart-intro/{target_user_id}")
async def get_smart_intro(
    target_user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Generate AI-powered smart introduction message for connection request"""
    target = await db.users.find_one({"id": target_user_id}, {"_id": 0, "password_hash": 0})
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    
    sender_name = current_user.get("full_name", "A leader")
    sender_sector = current_user.get("sector", "B")
    sender_background = current_user.get("headline", "GCN member")
    
    recipient_name = target.get("full_name", "Leader")
    recipient_sector = target.get("sector", "B")
    recipient_background = target.get("headline", "GCN member")
    
    # Find shared interests (basic matching on sector)
    shared_interests = [SECTORS.get(sender_sector, {}).get("name", "Leadership")]
    if sender_sector != recipient_sector:
        shared_interests.append(SECTORS.get(recipient_sector, {}).get("name", ""))
    
    intro_message = await generate_smart_intro(
        sender_name=sender_name,
        sender_sector=sender_sector,
        sender_background=sender_background,
        recipient_name=recipient_name,
        recipient_sector=recipient_sector,
        recipient_background=recipient_background,
        shared_interests=shared_interests
    )
    
    return {
        "intro_message": intro_message,
        "target_user": {
            "id": target["id"],
            "name": target.get("full_name"),
            "sector": target.get("sector")
        }
    }


@router.post("/expert-finder")
async def find_experts(
    challenge: str,
    current_user: dict = Depends(get_current_user)
):
    """Find experts for a specific challenge"""
    # Get current team sectors from connections
    connections = await db.connections.find({
        "$or": [
            {"requester_id": current_user["id"], "status": "accepted"},
            {"target_id": current_user["id"], "status": "accepted"}
        ]
    }).to_list(100)
    
    team_sectors = set([current_user.get("sector", "B")])
    for conn in connections:
        other_id = conn["target_id"] if conn["requester_id"] == current_user["id"] else conn["requester_id"]
        other = await db.users.find_one({"id": other_id}, {"sector": 1})
        if other and other.get("sector"):
            team_sectors.add(other["sector"])
    
    result = await find_experts_for_challenge(
        challenge_description=challenge,
        current_sectors=list(team_sectors)
    )
    
    # Find users in suggested sectors
    suggested_users = []
    for sector in result.get("suggested_sectors", ["B", "D", "G"]):
        if sector in team_sectors:
            continue  # Skip already connected sectors
        users = await db.users.find(
            {"sector": sector, "id": {"$ne": current_user["id"]}},
            {"_id": 0, "password_hash": 0}
        ).limit(3).to_list(3)
        suggested_users.extend(users)
    
    return {
        "challenge": challenge,
        "current_sectors": list(team_sectors),
        "suggested_sectors": result.get("suggested_sectors", []),
        "expertise_needed": result.get("expertise_needed", ""),
        "reasoning": result.get("reasoning", ""),
        "recommended_experts": suggested_users
    }


@router.get("/recommendations")
async def get_personalized_recommendations(current_user: dict = Depends(get_current_user)):
    """Get personalized content recommendations"""
    user_interests = current_user.get("interests", [])
    user_sector = current_user.get("sector", "B")
    
    recommendations = await generate_content_recommendations(
        user_interests=user_interests,
        user_sector=user_sector,
        limit=5
    )
    
    return {
        "recommendations": recommendations,
        "based_on": {
            "sector": user_sector,
            "interests": user_interests
        }
    }


@router.get("/recent")
async def get_recent_users(
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """Get recently joined users for network discovery"""
    # Get users who joined recently, excluding the current user and existing connections
    existing_connections = await db.connections.find({
        "$or": [
            {"requester_id": current_user["id"]},
            {"target_id": current_user["id"]}
        ]
    }).to_list(500)
    
    connected_ids = {current_user["id"]}
    for conn in existing_connections:
        connected_ids.add(conn["requester_id"])
        connected_ids.add(conn["target_id"])
    
    recent_users = await db.users.find(
        {
            "id": {"$nin": list(connected_ids)}
        },
        {"_id": 0, "password_hash": 0}
    ).sort("created_at", -1).limit(limit).to_list(limit)
    
    return {"users": recent_users}


# ============== BLOCK USER (C11) ==============


class BlockUserRequest(BaseModel):
    target_user_id: str


@router.post("/block")
async def block_user(
    request: BlockUserRequest,
    current_user: dict = Depends(get_current_user)
):
    """Block a user from contacting you"""
    # Add to blocked list in privacy_settings
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$addToSet": {"blocked_users": request.target_user_id}},
        upsert=True
    )
    # Also remove any existing connection
    await db.connections.delete_many({
        "$or": [
            {"requester_id": current_user["id"], "target_id": request.target_user_id},
            {"requester_id": request.target_user_id, "target_id": current_user["id"]}
        ]
    })
    return {"message": "User blocked"}


@router.post("/unblock")
async def unblock_user(
    request: BlockUserRequest,
    current_user: dict = Depends(get_current_user)
):
    """Unblock a previously blocked user"""
    await db.privacy_settings.update_one(
        {"user_id": current_user["id"]},
        {"$pull": {"blocked_users": request.target_user_id}}
    )
    return {"message": "User unblocked"}


# ============== MUTUAL CONNECTIONS (C12) ==============


@router.get("/mutual/{other_user_id}")
async def get_mutual_connections(
    other_user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get mutual connections with another user"""
    # Get current user's connections
    my_connections = await db.connections.distinct("connected_user_id", {
        "user_id": current_user["id"],
        "status": "accepted"
    })
    
    # Alternate field names - check both
    if not my_connections:
        my_connections = await db.connections.distinct("target_id", {"requester_id": current_user["id"], "status": "accepted"})
        my_alt = await db.connections.distinct("requester_id", {"target_id": current_user["id"], "status": "accepted"})
        my_connections = list(set(my_connections) | set(my_alt))
    
    # Get other user's connections
    their_connections = await db.connections.distinct("target_id", {"requester_id": other_user_id, "status": "accepted"})
    their_alt = await db.connections.distinct("requester_id", {"target_id": other_user_id, "status": "accepted"})
    their_connections = list(set(their_connections) | set(their_alt))
    
    # Find mutual connections
    mutual = list(set(my_connections) & set(their_connections))
    
    # Fetch user details for mutual connections
    mutual_users = []
    if mutual:
        users = await db.users.find(
            {"id": {"$in": mutual}},
            {"_id": 0, "full_name": 1, "avatar_url": 1, "headline": 1, "sector": 1}
        ).to_list(len(mutual))
        mutual_users = users
    
    return {
        "mutual_count": len(mutual_users),
        "mutual_connections": mutual_users
    }
