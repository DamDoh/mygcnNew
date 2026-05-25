from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header, Request, WebSocket, WebSocketDisconnect
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import sys
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import jwt
import bcrypt
import asyncio
from bson import ObjectId
import json

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Add backend directory to Python path for module imports
sys.path.insert(0, str(ROOT_DIR))

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Config
JWT_SECRET = os.environ.get('JWT_SECRET', 'gcn_secret_key')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# ============== WEBSOCKET CONNECTION MANAGER ==============

class ConnectionManager:
    """Manages WebSocket connections for real-time features"""
    
    def __init__(self):
        # Map of user_id -> list of active WebSocket connections
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # Map of war_room_id -> set of user_ids subscribed
        self.war_room_subscriptions: Dict[str, set] = {}
        # Map of solution_id -> set of user_ids watching consensus
        self.solution_subscriptions: Dict[str, set] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        logger.info(f"WebSocket connected for user {user_id}")
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        # Clean up subscriptions
        for room_id, users in self.war_room_subscriptions.items():
            users.discard(user_id)
        for sol_id, users in self.solution_subscriptions.items():
            users.discard(user_id)
        logger.info(f"WebSocket disconnected for user {user_id}")
    
    async def send_personal(self, user_id: str, message: dict):
        """Send message to a specific user's all connected devices"""
        if user_id in self.active_connections:
            disconnected = []
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Failed to send to {user_id}: {e}")
                    disconnected.append(connection)
            # Clean up dead connections
            for conn in disconnected:
                self.active_connections[user_id].remove(conn)
    
    async def broadcast_to_war_room(self, war_room_id: str, message: dict, exclude_user: str = None):
        """Broadcast message to all users subscribed to a war room"""
        if war_room_id in self.war_room_subscriptions:
            for user_id in self.war_room_subscriptions[war_room_id]:
                if user_id != exclude_user:
                    await self.send_personal(user_id, message)
    
    async def broadcast_consensus_update(self, solution_id: str, message: dict):
        """Broadcast consensus update to users watching a solution"""
        if solution_id in self.solution_subscriptions:
            for user_id in self.solution_subscriptions[solution_id]:
                await self.send_personal(user_id, message)
    
    def subscribe_war_room(self, user_id: str, war_room_id: str):
        if war_room_id not in self.war_room_subscriptions:
            self.war_room_subscriptions[war_room_id] = set()
        self.war_room_subscriptions[war_room_id].add(user_id)
    
    def subscribe_solution(self, user_id: str, solution_id: str):
        if solution_id not in self.solution_subscriptions:
            self.solution_subscriptions[solution_id] = set()
        self.solution_subscriptions[solution_id].add(user_id)
    
    def unsubscribe_war_room(self, user_id: str, war_room_id: str):
        if war_room_id in self.war_room_subscriptions:
            self.war_room_subscriptions[war_room_id].discard(user_id)
    
    def unsubscribe_solution(self, user_id: str, solution_id: str):
        if solution_id in self.solution_subscriptions:
            self.solution_subscriptions[solution_id].discard(user_id)

# Global connection manager instance
ws_manager = ConnectionManager()

# Create the main app
app = FastAPI(title="GCN - Global Council of Nations API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============== IMPORT MODULAR ROUTES ==============
# Routes are being gradually extracted from this monolith
# Import new modular routes here as they are created
try:
    from routes.auth import router as auth_router
    from routes.profiles import router as profiles_router
    from routes.connections import router as connections_router
    from routes.solutions import router as solutions_router
    from routes.events import router as events_router
    from routes.war_rooms import router as war_rooms_router
    from routes.admin import router as admin_router
    from routes.moderation import router as moderation_router
    MODULAR_ROUTES_AVAILABLE = True
    logger.info("All modular routes loaded successfully")
except ImportError as e:
    MODULAR_ROUTES_AVAILABLE = False
    logger.warning(f"Modular routes not available: {e}")

# ============== MODELS ==============

# Sector definitions
SECTORS = {
    'A': {'name': 'Arts & Entertainment', 'color': '#6B4C9A'},
    'B': {'name': 'Business & Commerce', 'color': '#2A4B7C'},
    'C': {'name': 'Church & Spirituality', 'color': '#B8860B'},
    'D': {'name': 'Doctors & Healthcare', 'color': '#2E8B57'},
    'E': {'name': 'Education & Academia', 'color': '#B05B3B'},
    'F': {'name': 'Family & Community', 'color': '#9F5F80'},
    'G': {'name': 'Government & Law', 'color': '#4A5568'}
}

# Metric categories
METRIC_CATEGORIES = ['spiritual', 'political', 'intellectual', 'economic', 'social']

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    sector: str = Field(..., pattern='^[A-G]$')
    headline: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserProfile(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    email: str
    full_name: str
    headline: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    sector: str
    country: Optional[str] = None
    city: Optional[str] = None
    trust_score: int = 0
    membership_tier: str = "observer"
    is_verified: bool = False
    is_admin: bool = False
    impact_points: int = 0
    profile_completeness: int = 0
    linkedin_url: Optional[str] = None
    website_url: Optional[str] = None
    created_at: str
    badges: List[str] = []
    connections_count: int = 0
    solutions_count: int = 0
    events_attended: int = 0

class ProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    headline: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    sector: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    linkedin_url: Optional[str] = None
    website_url: Optional[str] = None

class SolutionCreate(BaseModel):
    title: str
    body: str
    sector_tags: List[str]
    metric_category: str
    
class SolutionUpdate(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None
    sector_tags: Optional[List[str]] = None
    metric_category: Optional[str] = None

class EventCreate(BaseModel):
    title: str
    description: str
    event_type: str = "sector_collision"
    format: str = "virtual"
    sector_requirements: List[str] = []
    metric_focus: str
    max_attendees: int = 100
    location_name: Optional[str] = None
    virtual_room_url: Optional[str] = None
    starts_at: str
    ends_at: str
    is_invitation_only: bool = False

class TicketTierCreate(BaseModel):
    event_id: str
    name: str
    description: str
    price: float
    quantity_available: int
    sector_restrictions: List[str] = []
    includes_bounty_contribution: bool = False
    bounty_percentage: float = 0.0
    access_level: str = "participant"

class VoteCreate(BaseModel):
    solution_id: str
    vote_type: str  # AGREE, DISAGREE, ABSTAIN, AMEND
    amendment_text: Optional[str] = None

class ConnectionRequest(BaseModel):
    target_user_id: str
    message: Optional[str] = None

class WarRoomCreate(BaseModel):
    title: str
    event_id: Optional[str] = None
    solution_id: Optional[str] = None

class MilestoneCreate(BaseModel):
    war_room_id: str
    title: str
    description: str
    assigned_to: Optional[str] = None
    due_date: str

class FeedPostCreate(BaseModel):
    content: str
    post_type: str = "update"  # update, solution_share, event_share, achievement

# ============== AUTH HELPERS ==============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())

def create_token(user_id: str) -> str:
    payload = {
        "user_id": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(authorization: str = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = await db.users.find_one({"id": payload["user_id"]}, {"_id": 0, "password_hash": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def calculate_trust_score(user: dict) -> int:
    """Calculate trust score based on activity"""
    score = 0
    score += user.get('vouches_received', 0) * 10
    score += user.get('events_attended', 0) * 3
    score += user.get('solutions_count', 0) * 8
    score += user.get('milestones_completed', 0) * 5
    score += user.get('mentorship_count', 0) * 7
    if user.get('is_verified'):
        score = int(score * 1.5)
    return score

def get_trust_tier(score: int) -> str:
    if score >= 500:
        return "council"
    elif score >= 200:
        return "gold"
    elif score >= 100:
        return "silver"
    return "bronze"

# ============== AI SERVICE ==============

async def get_ai_suggestions(context: str, suggestion_type: str) -> str:
    """Get AI-powered suggestions using OpenAI GPT-5.2"""
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            return "AI suggestions temporarily unavailable"
        
        system_messages = {
            "match": "You are an AI assistant for GCN (Global Council of Nations). Suggest potential connections between global leaders based on their sectors, interests, and complementary skills. Be concise.",
            "pulse": "You are the Pulse AI for GCN. Analyze global trends and issues, categorize by sector (A-G) and metric (spiritual, political, intellectual, economic, social). Provide brief, actionable insights.",
            "quest": "You are the Impact Quest generator for GCN. Create personalized action items for leaders to contribute to global solutions. Keep suggestions specific and achievable.",
            "summary": "You are a content summarizer for GCN. Summarize discussions and solutions concisely for busy global leaders."
        }
        
        chat = LlmChat(
            api_key=api_key,
            session_id=f"gcn_{suggestion_type}_{uuid.uuid4()}",
            system_message=system_messages.get(suggestion_type, system_messages["summary"])
        )
        chat.with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=context)
        response = await chat.send_message(user_message)
        return response
    except Exception as e:
        logger.error(f"AI service error: {e}")
        return "AI suggestions temporarily unavailable"

# ============== AUTH ROUTES ==============

@api_router.post("/auth/register")
async def register(user_data: UserCreate):
    # Check if email exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    user_doc = {
        "id": user_id,
        "email": user_data.email,
        "password_hash": hash_password(user_data.password),
        "full_name": user_data.full_name,
        "sector": user_data.sector,
        "headline": user_data.headline,
        "country": user_data.country,
        "city": user_data.city,
        "bio": None,
        "avatar_url": None,
        "trust_score": 0,
        "membership_tier": "observer",
        "is_verified": False,
        "impact_points": 0,
        "profile_completeness": 30,
        "linkedin_url": None,
        "website_url": None,
        "created_at": now,
        "email_verified": False,
        "badges": ["newcomer"],
        "connections_count": 0,
        "solutions_count": 0,
        "events_attended": 0,
        "vouches_received": 0,
        "milestones_completed": 0,
        "mentorship_count": 0,
        "onboarding_day": 1
    }
    
    await db.users.insert_one(user_doc)
    
    # Award registration points
    await award_points(user_id, "registration", 50)
    
    token = create_token(user_id)
    
    return {
        "token": token,
        "user": {k: v for k, v in user_doc.items() if k not in ['password_hash', '_id']}
    }

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email})
    if not user or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Update last login
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {"last_login": datetime.now(timezone.utc).isoformat()}}
    )
    
    token = create_token(user["id"])
    user_data = {k: v for k, v in user.items() if k not in ['password_hash', '_id']}
    
    return {"token": token, "user": user_data}

@api_router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return current_user

# ============== PROFILE ROUTES ==============

@api_router.get("/profiles/{user_id}")
async def get_profile(user_id: str):
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@api_router.patch("/profiles/{user_id}")
async def update_profile(user_id: str, update_data: ProfileUpdate, current_user: dict = Depends(get_current_user)):
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    if update_dict:
        await db.users.update_one({"id": user_id}, {"$set": update_dict})
        
        # Recalculate profile completeness
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        completeness = 30  # Base
        if user.get('headline'): completeness += 10
        if user.get('bio'): completeness += 15
        if user.get('avatar_url'): completeness += 15
        if user.get('linkedin_url'): completeness += 10
        if user.get('website_url'): completeness += 10
        if user.get('country'): completeness += 5
        if user.get('city'): completeness += 5
        
        await db.users.update_one({"id": user_id}, {"$set": {"profile_completeness": min(completeness, 100)}})
    
    return await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})

@api_router.get("/profiles")
async def search_profiles(
    sector: Optional[str] = None,
    country: Optional[str] = None,
    q: Optional[str] = None,
    skip: int = 0,
    limit: int = 20
):
    query = {}
    if sector:
        query["sector"] = sector
    if country:
        query["country"] = {"$regex": country, "$options": "i"}
    if q:
        query["$or"] = [
            {"full_name": {"$regex": q, "$options": "i"}},
            {"headline": {"$regex": q, "$options": "i"}},
            {"bio": {"$regex": q, "$options": "i"}}
        ]
    
    users = await db.users.find(query, {"_id": 0, "password_hash": 0}).skip(skip).limit(limit).to_list(limit)
    total = await db.users.count_documents(query)
    
    return {"users": users, "total": total}

@api_router.get("/profiles/{user_id}/impact-dashboard")
async def get_impact_dashboard(user_id: str):
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get solutions by this user
    solutions = await db.solutions.find({"created_by": user_id}, {"_id": 0}).to_list(100)
    
    # Get events attended
    tickets = await db.event_tickets.find({"holder_id": user_id, "status": "used"}, {"_id": 0}).to_list(100)
    
    # Get milestones completed
    milestones = await db.milestones.find({"assigned_to": user_id, "status": "completed"}, {"_id": 0}).to_list(100)
    
    # Calculate impact metrics
    impact_metrics = {
        "solutions_authored": len(solutions),
        "events_attended": len(tickets),
        "milestones_completed": len(milestones),
        "trust_score": user.get("trust_score", 0),
        "impact_points": user.get("impact_points", 0),
        "connections": user.get("connections_count", 0),
        "badges": user.get("badges", [])
    }
    
    # Get points history
    points_history = await db.impact_points_log.find(
        {"profile_id": user_id}, 
        {"_id": 0}
    ).sort("earned_at", -1).limit(20).to_list(20)
    
    return {
        "user": {k: v for k, v in user.items() if k != "password_hash"},
        "impact_metrics": impact_metrics,
        "points_history": points_history
    }

# ============== CONNECTIONS ROUTES ==============

@api_router.post("/connections/request")
async def send_connection_request(request: ConnectionRequest, current_user: dict = Depends(get_current_user)):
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
        link=f"/network",
        related_id=connection_doc["id"]
    )
    
    return {"message": "Connection request sent", "connection": {k: v for k, v in connection_doc.items() if k != "_id"}}

@api_router.post("/connections/{connection_id}/accept")
async def accept_connection(connection_id: str, current_user: dict = Depends(get_current_user)):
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
    
    return {"message": "Connection accepted"}

@api_router.post("/connections/{connection_id}/decline")
async def decline_connection(connection_id: str, current_user: dict = Depends(get_current_user)):
    connection = await db.connections.find_one({"id": connection_id, "target_id": current_user["id"]})
    if not connection:
        raise HTTPException(status_code=404, detail="Connection request not found")
    
    await db.connections.delete_one({"id": connection_id})
    
    return {"message": "Connection declined"}

@api_router.get("/connections")
async def get_connections(current_user: dict = Depends(get_current_user)):
    connections = await db.connections.find({
        "$or": [
            {"requester_id": current_user["id"], "status": "accepted"},
            {"target_id": current_user["id"], "status": "accepted"}
        ]
    }, {"_id": 0}).to_list(500)
    
    # Get user details for each connection
    connection_users = []
    for conn in connections:
        other_id = conn["target_id"] if conn["requester_id"] == current_user["id"] else conn["requester_id"]
        user = await db.users.find_one({"id": other_id}, {"_id": 0, "password_hash": 0})
        if user:
            connection_users.append({"connection": conn, "user": user})
    
    return {"connections": connection_users}

@api_router.get("/connections/pending")
async def get_pending_connections(current_user: dict = Depends(get_current_user)):
    pending = await db.connections.find({
        "target_id": current_user["id"],
        "status": "pending"
    }, {"_id": 0}).to_list(100)
    
    # Get requester details
    for conn in pending:
        user = await db.users.find_one({"id": conn["requester_id"]}, {"_id": 0, "password_hash": 0})
        conn["requester"] = user
    
    return {"pending": pending}

@api_router.get("/connections/suggestions")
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

# ============== SOLUTIONS ROUTES ==============

@api_router.post("/solutions")
async def create_solution(solution: SolutionCreate, current_user: dict = Depends(get_current_user)):
    solution_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    solution_doc = {
        "id": solution_id,
        "title": solution.title,
        "body": solution.body,
        "sector_tags": solution.sector_tags,
        "metric_category": solution.metric_category,
        "status": "active",
        "consensus_score": 0.0,
        "votes": {"agree": 0, "disagree": 0, "abstain": 0},
        "sector_votes": {s: {"agree": 0, "disagree": 0, "abstain": 0} for s in SECTORS.keys()},
        "created_by": current_user["id"],
        "created_by_name": current_user["full_name"],
        "created_by_sector": current_user.get("sector"),
        "created_at": now,
        "updated_at": now,
        "collaborators": [current_user["id"]],
        "pledges": [],
        "fork_of": None,
        "view_count": 0,
        "comments": []
    }
    
    await db.solutions.insert_one(solution_doc)
    
    # Update user solutions count and award points
    await db.users.update_one({"id": current_user["id"]}, {"$inc": {"solutions_count": 1}})
    await award_points(current_user["id"], "solution_authored", 50)
    
    return {k: v for k, v in solution_doc.items() if k != "_id"}

@api_router.get("/solutions")
async def get_solutions(
    sector: Optional[str] = None,
    metric: Optional[str] = None,
    status: Optional[str] = "active",
    skip: int = 0,
    limit: int = 20
):
    query = {}
    if sector:
        query["sector_tags"] = sector
    if metric:
        query["metric_category"] = metric
    if status:
        query["status"] = status
    
    solutions = await db.solutions.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    total = await db.solutions.count_documents(query)
    
    return {"solutions": solutions, "total": total}

@api_router.get("/solutions/{solution_id}")
async def get_solution(solution_id: str):
    solution = await db.solutions.find_one({"id": solution_id}, {"_id": 0})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Increment view count
    await db.solutions.update_one({"id": solution_id}, {"$inc": {"view_count": 1}})
    
    # Get collaborators details
    collaborator_ids = solution.get("collaborators", [])
    collaborators = await db.users.find(
        {"id": {"$in": collaborator_ids}},
        {"_id": 0, "password_hash": 0}
    ).to_list(100)
    # Extract only needed fields for collaborators
    solution["collaborators_details"] = [
        {"id": c.get("id"), "full_name": c.get("full_name"), "avatar_url": c.get("avatar_url"), "sector": c.get("sector")}
        for c in collaborators
    ]
    
    return solution

@api_router.patch("/solutions/{solution_id}")
async def update_solution(solution_id: str, update_data: SolutionUpdate, current_user: dict = Depends(get_current_user)):
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    if current_user["id"] not in solution.get("collaborators", []) and solution["created_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.solutions.update_one({"id": solution_id}, {"$set": update_dict})
    return await db.solutions.find_one({"id": solution_id}, {"_id": 0})

@api_router.post("/solutions/{solution_id}/fork")
async def fork_solution(solution_id: str, current_user: dict = Depends(get_current_user)):
    original = await db.solutions.find_one({"id": solution_id}, {"_id": 0})
    if not original:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    new_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    forked = {
        **original,
        "id": new_id,
        "title": f"[Fork] {original['title']}",
        "fork_of": solution_id,
        "created_by": current_user["id"],
        "created_by_name": current_user["full_name"],
        "created_by_sector": current_user.get("sector"),
        "created_at": now,
        "updated_at": now,
        "collaborators": [current_user["id"]],
        "consensus_score": 0.0,
        "votes": {"agree": 0, "disagree": 0, "abstain": 0},
        "sector_votes": {s: {"agree": 0, "disagree": 0, "abstain": 0} for s in SECTORS.keys()},
        "view_count": 0
    }
    
    await db.solutions.insert_one(forked)
    await award_points(current_user["id"], "solution_forked", 20)
    
    return {k: v for k, v in forked.items() if k != "_id"}

@api_router.post("/solutions/{solution_id}/pledge")
async def pledge_to_solution(solution_id: str, pledge_data: dict, current_user: dict = Depends(get_current_user)):
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    pledge = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "resource_type": pledge_data.get("resource_type", "time"),
        "amount": pledge_data.get("amount"),
        "description": pledge_data.get("description"),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.solutions.update_one({"id": solution_id}, {"$push": {"pledges": pledge}})
    await award_points(current_user["id"], "pledge_made", 15)
    
    return {"message": "Pledge added", "pledge": pledge}

# ============== COLLABORATOR INVITATIONS ==============

class CollaboratorInvite(BaseModel):
    user_id: str
    message: Optional[str] = None

@api_router.post("/solutions/{solution_id}/collaborators/invite")
async def invite_collaborator(solution_id: str, invite: CollaboratorInvite, current_user: dict = Depends(get_current_user)):
    """Invite a user to collaborate on a solution"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Check if current user is author or existing collaborator
    if current_user["id"] not in solution.get("collaborators", []) and solution["created_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only authors and collaborators can invite others")
    
    # Check if user is already a collaborator
    if invite.user_id in solution.get("collaborators", []):
        raise HTTPException(status_code=400, detail="User is already a collaborator")
    
    # Check if target user exists
    target_user = await db.users.find_one({"id": invite.user_id})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check for existing pending invitation
    existing_invite = await db.collaborator_invites.find_one({
        "solution_id": solution_id,
        "invitee_id": invite.user_id,
        "status": "pending"
    })
    if existing_invite:
        raise HTTPException(status_code=400, detail="Invitation already pending")
    
    # Create invitation
    invite_doc = {
        "id": str(uuid.uuid4()),
        "solution_id": solution_id,
        "solution_title": solution["title"],
        "inviter_id": current_user["id"],
        "inviter_name": current_user["full_name"],
        "invitee_id": invite.user_id,
        "message": invite.message,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.collaborator_invites.insert_one(invite_doc)
    
    # Create notification for invitee
    await create_notification(
        user_id=invite.user_id,
        notif_type="collaboration_invite",
        title="Collaboration Invitation",
        message=f"{current_user['full_name']} invited you to collaborate on '{solution['title']}'",
        link=f"/solutions/{solution_id}",
        related_id=invite_doc["id"]
    )
    
    return {"message": "Invitation sent", "invitation": {k: v for k, v in invite_doc.items() if k != "_id"}}

@api_router.get("/solutions/{solution_id}/collaborators/invites")
async def get_solution_invites(solution_id: str, current_user: dict = Depends(get_current_user)):
    """Get pending invitations for a solution (for authors to see who's been invited)"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    invites = await db.collaborator_invites.find(
        {"solution_id": solution_id},
        {"_id": 0}
    ).to_list(100)
    
    return {"invites": invites}

@api_router.get("/collaborator-invites/pending")
async def get_my_pending_invites(current_user: dict = Depends(get_current_user)):
    """Get pending collaboration invitations for current user"""
    invites = await db.collaborator_invites.find(
        {"invitee_id": current_user["id"], "status": "pending"},
        {"_id": 0}
    ).to_list(100)
    
    return {"invites": invites}

@api_router.post("/collaborator-invites/{invite_id}/accept")
async def accept_collaboration_invite(invite_id: str, current_user: dict = Depends(get_current_user)):
    """Accept a collaboration invitation"""
    invite = await db.collaborator_invites.find_one({"id": invite_id, "invitee_id": current_user["id"]})
    if not invite:
        raise HTTPException(status_code=404, detail="Invitation not found")
    
    if invite["status"] != "pending":
        raise HTTPException(status_code=400, detail="Invitation is no longer pending")
    
    # Add user to collaborators
    await db.solutions.update_one(
        {"id": invite["solution_id"]},
        {"$addToSet": {"collaborators": current_user["id"]}}
    )
    
    # Update invitation status
    await db.collaborator_invites.update_one(
        {"id": invite_id},
        {"$set": {"status": "accepted", "responded_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Notify inviter
    await create_notification(
        user_id=invite["inviter_id"],
        notif_type="collaboration_accepted",
        title="Collaboration Accepted",
        message=f"{current_user['full_name']} accepted your invitation to collaborate on '{invite['solution_title']}'",
        link=f"/solutions/{invite['solution_id']}",
        related_id=invite_id
    )
    
    await award_points(current_user["id"], "collaboration_joined", 25)
    
    return {"message": "Invitation accepted"}

@api_router.post("/collaborator-invites/{invite_id}/decline")
async def decline_collaboration_invite(invite_id: str, current_user: dict = Depends(get_current_user)):
    """Decline a collaboration invitation"""
    invite = await db.collaborator_invites.find_one({"id": invite_id, "invitee_id": current_user["id"]})
    if not invite:
        raise HTTPException(status_code=404, detail="Invitation not found")
    
    if invite["status"] != "pending":
        raise HTTPException(status_code=400, detail="Invitation is no longer pending")
    
    # Update invitation status
    await db.collaborator_invites.update_one(
        {"id": invite_id},
        {"$set": {"status": "declined", "responded_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Invitation declined"}

@api_router.delete("/solutions/{solution_id}/collaborators/{user_id}")
async def remove_collaborator(solution_id: str, user_id: str, current_user: dict = Depends(get_current_user)):
    """Remove a collaborator from a solution (only original author can do this)"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    if solution["created_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only the original author can remove collaborators")
    
    if user_id == solution["created_by"]:
        raise HTTPException(status_code=400, detail="Cannot remove the original author")
    
    await db.solutions.update_one(
        {"id": solution_id},
        {"$pull": {"collaborators": user_id}}
    )
    
    return {"message": "Collaborator removed"}

# ============== CONSENSUS ENGINE ==============

@api_router.post("/consensus/vote")
async def cast_vote(vote: VoteCreate, current_user: dict = Depends(get_current_user)):
    solution = await db.solutions.find_one({"id": vote.solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    user_sector = current_user.get("sector", "B")
    
    # Check if user already voted
    existing_vote = await db.votes.find_one({
        "solution_id": vote.solution_id,
        "user_id": current_user["id"]
    })
    
    if existing_vote:
        # Update existing vote
        old_type = existing_vote["vote_type"].lower()
        new_type = vote.vote_type.lower()
        
        await db.votes.update_one(
            {"id": existing_vote["id"]},
            {"$set": {"vote_type": vote.vote_type, "amendment_text": vote.amendment_text, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Update vote counts
        if old_type in ["agree", "disagree", "abstain"]:
            await db.solutions.update_one({"id": vote.solution_id}, {"$inc": {f"votes.{old_type}": -1, f"sector_votes.{user_sector}.{old_type}": -1}})
        if new_type in ["agree", "disagree", "abstain"]:
            await db.solutions.update_one({"id": vote.solution_id}, {"$inc": {f"votes.{new_type}": 1, f"sector_votes.{user_sector}.{new_type}": 1}})
    else:
        # Create new vote
        vote_doc = {
            "id": str(uuid.uuid4()),
            "solution_id": vote.solution_id,
            "user_id": current_user["id"],
            "user_sector": user_sector,
            "vote_type": vote.vote_type,
            "amendment_text": vote.amendment_text,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.votes.insert_one(vote_doc)
        
        new_type = vote.vote_type.lower()
        if new_type in ["agree", "disagree", "abstain"]:
            await db.solutions.update_one({"id": vote.solution_id}, {"$inc": {f"votes.{new_type}": 1, f"sector_votes.{user_sector}.{new_type}": 1}})
        
        await award_points(current_user["id"], "vote_cast", 5)
    
    # Recalculate consensus score (sector-weighted)
    updated_solution = await db.solutions.find_one({"id": vote.solution_id}, {"_id": 0})
    votes_data = updated_solution.get("votes", {})
    total_non_abstain = votes_data.get("agree", 0) + votes_data.get("disagree", 0)
    
    if total_non_abstain > 0:
        consensus_score = (votes_data.get("agree", 0) / total_non_abstain) * 100
    else:
        consensus_score = 0
    
    await db.solutions.update_one({"id": vote.solution_id}, {"$set": {"consensus_score": round(consensus_score, 2)}})
    
    # Broadcast consensus update to watchers
    asyncio.create_task(broadcast_consensus_change(vote.solution_id, {
        "consensus_score": round(consensus_score, 2),
        "votes": updated_solution["votes"],
        "sector_votes": updated_solution.get("sector_votes", {})
    }))
    
    return {"message": "Vote recorded", "consensus_score": consensus_score, "votes": updated_solution["votes"]}

@api_router.get("/consensus/{solution_id}")
async def get_consensus_state(solution_id: str):
    solution = await db.solutions.find_one({"id": solution_id}, {"_id": 0})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    return {
        "solution_id": solution_id,
        "consensus_score": solution.get("consensus_score", 0),
        "votes": solution.get("votes", {}),
        "sector_votes": solution.get("sector_votes", {}),
        "threshold": 70  # 70% required for action
    }

# ============== EVENTS ROUTES ==============

@api_router.post("/events")
async def create_event(event: EventCreate, current_user: dict = Depends(get_current_user)):
    event_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    event_doc = {
        "id": event_id,
        "title": event.title,
        "description": event.description,
        "event_type": event.event_type,
        "format": event.format,
        "status": "planning",
        "sector_requirements": event.sector_requirements,
        "metric_focus": event.metric_focus,
        "max_attendees": event.max_attendees,
        "location_name": event.location_name,
        "virtual_room_url": event.virtual_room_url,
        "starts_at": event.starts_at,
        "ends_at": event.ends_at,
        "organizer_id": current_user["id"],
        "organizer_name": current_user["full_name"],
        "bounty_fund_amount": 0.0,
        "currency": "USD",
        "is_invitation_only": event.is_invitation_only,
        "agenda": [],
        "created_at": now,
        "attendees_count": 0
    }
    
    await db.events.insert_one(event_doc)
    await award_points(current_user["id"], "event_created", 30)
    
    return {k: v for k, v in event_doc.items() if k != "_id"}

@api_router.get("/events")
async def get_events(
    event_type: Optional[str] = None,
    format: Optional[str] = None,
    sector: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 20
):
    query = {}
    if event_type:
        query["event_type"] = event_type
    if format:
        query["format"] = format
    if sector:
        query["sector_requirements"] = sector
    if status:
        query["status"] = status
    
    events = await db.events.find(query, {"_id": 0}).sort("starts_at", 1).skip(skip).limit(limit).to_list(limit)
    total = await db.events.count_documents(query)
    
    return {"events": events, "total": total}

@api_router.get("/events/map")
async def get_events_map():
    """Get events with location for map view"""
    events = await db.events.find(
        {"location_name": {"$ne": None}, "status": {"$in": ["planning", "open"]}},
        {"_id": 0}
    ).to_list(100)
    return {"events": events}

@api_router.get("/events/{event_id}")
async def get_event(event_id: str):
    event = await db.events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Get ticket tiers
    tiers = await db.ticket_tiers.find({"event_id": event_id}, {"_id": 0}).to_list(10)
    event["ticket_tiers"] = tiers
    
    return event

# ============== TICKETS ROUTES ==============

@api_router.post("/tickets/tiers")
async def create_ticket_tier(tier: TicketTierCreate, current_user: dict = Depends(get_current_user)):
    event = await db.events.find_one({"id": tier.event_id})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if event["organizer_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    tier_id = str(uuid.uuid4())
    tier_doc = {
        "id": tier_id,
        "event_id": tier.event_id,
        "name": tier.name,
        "description": tier.description,
        "price": tier.price,
        "currency": "USD",
        "quantity_available": tier.quantity_available,
        "quantity_sold": 0,
        "sector_restrictions": tier.sector_restrictions,
        "includes_bounty_contribution": tier.includes_bounty_contribution,
        "bounty_percentage": tier.bounty_percentage,
        "is_transferable": False,
        "access_level": tier.access_level,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.ticket_tiers.insert_one(tier_doc)
    return {k: v for k, v in tier_doc.items() if k != "_id"}

@api_router.get("/events/{event_id}/tickets")
async def get_event_tickets(event_id: str):
    tiers = await db.ticket_tiers.find({"event_id": event_id}, {"_id": 0}).to_list(10)
    return {"tiers": tiers}

# ============== STRIPE PAYMENT ROUTES ==============

@api_router.post("/payments/checkout/session")
async def create_checkout_session(request: Request, checkout_data: dict, current_user: dict = Depends(get_current_user)):
    """Create Stripe checkout session for ticket purchase"""
    from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionRequest
    
    api_key = os.environ.get('STRIPE_API_KEY')
    if not api_key:
        raise HTTPException(status_code=500, detail="Payment service not configured")
    
    tier_id = checkout_data.get("tier_id")
    event_id = checkout_data.get("event_id")
    origin_url = checkout_data.get("origin_url")
    
    if not tier_id or not event_id or not origin_url:
        raise HTTPException(status_code=400, detail="Missing required fields")
    
    # Get ticket tier
    tier = await db.ticket_tiers.find_one({"id": tier_id})
    if not tier:
        raise HTTPException(status_code=404, detail="Ticket tier not found")
    
    if tier["quantity_sold"] >= tier["quantity_available"]:
        raise HTTPException(status_code=400, detail="Tickets sold out")
    
    # Check sector restrictions
    if tier.get("sector_restrictions") and current_user.get("sector") not in tier["sector_restrictions"]:
        raise HTTPException(status_code=403, detail="Your sector is not eligible for this ticket")
    
    host_url = str(request.base_url).rstrip('/')
    webhook_url = f"{host_url}/api/webhook/stripe"
    
    stripe_checkout = StripeCheckout(api_key=api_key, webhook_url=webhook_url)
    
    success_url = f"{origin_url}/events/{event_id}/success?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin_url}/events/{event_id}"
    
    checkout_request = CheckoutSessionRequest(
        amount=float(tier["price"]),
        currency="usd",
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            "user_id": current_user["id"],
            "event_id": event_id,
            "tier_id": tier_id,
            "tier_name": tier["name"]
        }
    )
    
    session = await stripe_checkout.create_checkout_session(checkout_request)
    
    # Create pending transaction
    transaction_doc = {
        "id": str(uuid.uuid4()),
        "session_id": session.session_id,
        "user_id": current_user["id"],
        "event_id": event_id,
        "tier_id": tier_id,
        "amount": float(tier["price"]),
        "currency": "USD",
        "payment_status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.payment_transactions.insert_one(transaction_doc)
    
    return {"url": session.url, "session_id": session.session_id}

@api_router.get("/payments/checkout/status/{session_id}")
async def get_checkout_status(session_id: str, current_user: dict = Depends(get_current_user)):
    """Check payment status and create ticket if paid"""
    from emergentintegrations.payments.stripe.checkout import StripeCheckout
    
    api_key = os.environ.get('STRIPE_API_KEY')
    stripe_checkout = StripeCheckout(api_key=api_key, webhook_url="")
    
    status = await stripe_checkout.get_checkout_status(session_id)
    
    # Update transaction status
    transaction = await db.payment_transactions.find_one({"session_id": session_id})
    if transaction and transaction["payment_status"] != "paid" and status.payment_status == "paid":
        await db.payment_transactions.update_one(
            {"session_id": session_id},
            {"$set": {"payment_status": "paid", "paid_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Create ticket
        ticket_doc = {
            "id": str(uuid.uuid4()),
            "event_id": transaction["event_id"],
            "tier_id": transaction["tier_id"],
            "holder_id": transaction["user_id"],
            "qr_code_hash": str(uuid.uuid4()),
            "purchase_price": transaction["amount"],
            "escrow_released": False,
            "impact_receipt": {},
            "purchased_at": datetime.now(timezone.utc).isoformat(),
            "status": "active"
        }
        await db.event_tickets.insert_one(ticket_doc)
        
        # Update tier sold count
        await db.ticket_tiers.update_one({"id": transaction["tier_id"]}, {"$inc": {"quantity_sold": 1}})
        
        # Update event attendees count
        await db.events.update_one({"id": transaction["event_id"]}, {"$inc": {"attendees_count": 1}})
        
        # Award points
        await award_points(transaction["user_id"], "ticket_purchased", 20)
    
    return {
        "status": status.status,
        "payment_status": status.payment_status,
        "amount_total": status.amount_total,
        "currency": status.currency
    }

@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    """Handle Stripe webhooks"""
    from emergentintegrations.payments.stripe.checkout import StripeCheckout
    
    api_key = os.environ.get('STRIPE_API_KEY')
    stripe_checkout = StripeCheckout(api_key=api_key, webhook_url="")
    
    body = await request.body()
    signature = request.headers.get("Stripe-Signature")
    
    try:
        webhook_response = await stripe_checkout.handle_webhook(body, signature)
        
        if webhook_response.payment_status == "paid":
            session_id = webhook_response.session_id
            await db.payment_transactions.update_one(
                {"session_id": session_id},
                {"$set": {"payment_status": "paid"}}
            )
        
        return {"status": "received"}
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"status": "error"}

# ============== WAR ROOMS ROUTES ==============

@api_router.post("/war-rooms")
async def create_war_room(room: WarRoomCreate, current_user: dict = Depends(get_current_user)):
    room_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Generate a room encryption key (base64 encoded random bytes)
    import secrets
    encryption_key = secrets.token_urlsafe(32)  # 256-bit key
    
    room_doc = {
        "id": room_id,
        "title": room.title,
        "event_id": room.event_id,
        "solution_id": room.solution_id,
        "status": "active",
        "created_by": current_user["id"],
        "created_at": now,
        "members": [{"user_id": current_user["id"], "role": "lead", "joined_at": now}],
        "messages": [],
        "milestones": [],
        "encryption_key": encryption_key  # Shared room key for E2E encryption
    }
    
    await db.war_rooms.insert_one(room_doc)
    return {k: v for k, v in room_doc.items() if k != "_id"}

@api_router.get("/war-rooms")
async def get_war_rooms(current_user: dict = Depends(get_current_user)):
    rooms = await db.war_rooms.find(
        {"members.user_id": current_user["id"]},
        {"_id": 0}
    ).to_list(50)
    return {"war_rooms": rooms}

@api_router.get("/war-rooms/{room_id}")
async def get_war_room(room_id: str, current_user: dict = Depends(get_current_user)):
    room = await db.war_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        raise HTTPException(status_code=404, detail="War room not found")
    
    # Check membership
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member of this war room")
    
    # Get member details
    member_ids = [m["user_id"] for m in room.get("members", [])]
    members = await db.users.find(
        {"id": {"$in": member_ids}},
        {"_id": 0, "password_hash": 0}
    ).to_list(100)
    room["members_details"] = members
    
    # Generate encryption key if room doesn't have one (for existing rooms)
    if not room.get("encryption_key"):
        import secrets
        encryption_key = secrets.token_urlsafe(32)
        await db.war_rooms.update_one(
            {"id": room_id},
            {"$set": {"encryption_key": encryption_key}}
        )
        room["encryption_key"] = encryption_key
    
    return room

@api_router.post("/war-rooms/{room_id}/messages")
async def post_war_room_message(room_id: str, message_data: dict, current_user: dict = Depends(get_current_user)):
    room = await db.war_rooms.find_one({"id": room_id})
    if not room:
        raise HTTPException(status_code=404, detail="War room not found")
    
    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")
    
    message = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "user_name": current_user["full_name"],
        "content": message_data.get("content"),
        "encrypted": message_data.get("encrypted", False),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.war_rooms.update_one({"id": room_id}, {"$push": {"messages": message}})
    
    # Broadcast to WebSocket subscribers
    asyncio.create_task(broadcast_war_room_message(room_id, message, current_user["id"]))
    
    return {"message": message}

# ============== MILESTONES ROUTES ==============

@api_router.post("/milestones")
async def create_milestone(milestone: MilestoneCreate, current_user: dict = Depends(get_current_user)):
    room = await db.war_rooms.find_one({"id": milestone.war_room_id})
    if not room:
        raise HTTPException(status_code=404, detail="War room not found")
    
    milestone_id = str(uuid.uuid4())
    milestone_doc = {
        "id": milestone_id,
        "war_room_id": milestone.war_room_id,
        "title": milestone.title,
        "description": milestone.description,
        "assigned_to": milestone.assigned_to,
        "due_date": milestone.due_date,
        "status": "pending",
        "created_by": current_user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.milestones.insert_one(milestone_doc)
    return {k: v for k, v in milestone_doc.items() if k != "_id"}

@api_router.get("/war-rooms/{room_id}/milestones")
async def get_room_milestones(room_id: str):
    milestones = await db.milestones.find({"war_room_id": room_id}, {"_id": 0}).to_list(100)
    return {"milestones": milestones}

@api_router.patch("/milestones/{milestone_id}")
async def update_milestone(milestone_id: str, update_data: dict, current_user: dict = Depends(get_current_user)):
    milestone = await db.milestones.find_one({"id": milestone_id})
    if not milestone:
        raise HTTPException(status_code=404, detail="Milestone not found")
    
    update_dict = {k: v for k, v in update_data.items() if k in ["title", "description", "status", "assigned_to", "due_date"]}
    
    if update_dict.get("status") == "completed" and milestone.get("status") != "completed":
        update_dict["completed_at"] = datetime.now(timezone.utc).isoformat()
        if milestone.get("assigned_to"):
            await db.users.update_one({"id": milestone["assigned_to"]}, {"$inc": {"milestones_completed": 1}})
            await award_points(milestone["assigned_to"], "milestone_completed", 25)
    
    await db.milestones.update_one({"id": milestone_id}, {"$set": update_dict})
    return await db.milestones.find_one({"id": milestone_id}, {"_id": 0})

# ============== FEED ROUTES ==============

@api_router.post("/feed/posts")
async def create_feed_post(post: FeedPostCreate, current_user: dict = Depends(get_current_user)):
    post_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    post_doc = {
        "id": post_id,
        "author_id": current_user["id"],
        "author_name": current_user["full_name"],
        "author_avatar": current_user.get("avatar_url"),
        "author_sector": current_user.get("sector"),
        "author_headline": current_user.get("headline"),
        "content": post.content,
        "post_type": post.post_type,
        "likes": [],
        "comments": [],
        "created_at": now
    }
    
    await db.feed_posts.insert_one(post_doc)
    await award_points(current_user["id"], "post_created", 5)
    
    return {k: v for k, v in post_doc.items() if k != "_id"}

@api_router.get("/feed")
async def get_feed(current_user: dict = Depends(get_current_user), skip: int = 0, limit: int = 20):
    # Get user's connections
    connections = await db.connections.find({
        "$or": [
            {"requester_id": current_user["id"], "status": "accepted"},
            {"target_id": current_user["id"], "status": "accepted"}
        ]
    }).to_list(500)
    
    connected_ids = set([current_user["id"]])
    for conn in connections:
        connected_ids.add(conn["requester_id"])
        connected_ids.add(conn["target_id"])
    
    # Get posts from connections and same sector
    posts = await db.feed_posts.find({
        "$or": [
            {"author_id": {"$in": list(connected_ids)}},
            {"author_sector": current_user.get("sector")}
        ]
    }, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    return {"posts": posts}

@api_router.post("/feed/posts/{post_id}/like")
async def like_post(post_id: str, current_user: dict = Depends(get_current_user)):
    post = await db.feed_posts.find_one({"id": post_id})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    if current_user["id"] in post.get("likes", []):
        await db.feed_posts.update_one({"id": post_id}, {"$pull": {"likes": current_user["id"]}})
        return {"liked": False, "likes_count": len(post.get("likes", [])) - 1}
    else:
        await db.feed_posts.update_one({"id": post_id}, {"$push": {"likes": current_user["id"]}})
        return {"liked": True, "likes_count": len(post.get("likes", [])) + 1}

@api_router.post("/feed/posts/{post_id}/comment")
async def comment_on_post(post_id: str, comment_data: dict, current_user: dict = Depends(get_current_user)):
    post = await db.feed_posts.find_one({"id": post_id})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    comment = {
        "id": str(uuid.uuid4()),
        "author_id": current_user["id"],
        "author_name": current_user["full_name"],
        "author_avatar": current_user.get("avatar_url"),
        "content": comment_data.get("content"),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.feed_posts.update_one({"id": post_id}, {"$push": {"comments": comment}})
    return {"comment": comment}

# ============== GAMIFICATION ROUTES ==============

async def award_points(user_id: str, action_type: str, points: int, reference_id: str = None):
    """Award impact points to a user"""
    log_doc = {
        "id": str(uuid.uuid4()),
        "profile_id": user_id,
        "action_type": action_type,
        "points_earned": points,
        "reference_id": reference_id,
        "earned_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.impact_points_log.insert_one(log_doc)
    await db.users.update_one({"id": user_id}, {"$inc": {"impact_points": points}})
    
    # Check for badge awards
    user = await db.users.find_one({"id": user_id})
    if user:
        new_badges = []
        current_badges = user.get("badges", [])
        
        # Badge criteria
        if user.get("impact_points", 0) >= 100 and "centurion" not in current_badges:
            new_badges.append("centurion")
        if user.get("solutions_count", 0) >= 5 and "thought_leader" not in current_badges:
            new_badges.append("thought_leader")
        if user.get("events_attended", 0) >= 3 and "networker" not in current_badges:
            new_badges.append("networker")
        if user.get("connections_count", 0) >= 10 and "connector" not in current_badges:
            new_badges.append("connector")
        
        if new_badges:
            await db.users.update_one(
                {"id": user_id},
                {"$push": {"badges": {"$each": new_badges}}}
            )
        
        # Update trust score
        new_trust_score = calculate_trust_score(user)
        new_tier = get_trust_tier(new_trust_score)
        await db.users.update_one(
            {"id": user_id},
            {"$set": {"trust_score": new_trust_score, "membership_tier": new_tier}}
        )

@api_router.get("/leaderboard")
async def get_leaderboard(sector: Optional[str] = None, limit: int = 20):
    query = {}
    if sector:
        query["sector"] = sector
    
    leaders = await db.users.find(
        query,
        {"_id": 0, "password_hash": 0}
    ).sort("impact_points", -1).limit(limit).to_list(limit)
    
    return {"leaderboard": leaders}

@api_router.get("/badges")
async def get_all_badges():
    """Get all available badges"""
    badges = [
        {"id": "newcomer", "name": "Newcomer", "description": "Welcome to GCN!", "icon": "star"},
        {"id": "centurion", "name": "Centurion", "description": "Earned 100+ impact points", "icon": "trophy"},
        {"id": "thought_leader", "name": "Thought Leader", "description": "Authored 5+ Living Solutions", "icon": "lightbulb"},
        {"id": "networker", "name": "Networker", "description": "Attended 3+ events", "icon": "users"},
        {"id": "connector", "name": "Connector", "description": "Made 10+ connections", "icon": "link"},
        {"id": "council_member", "name": "Council Member", "description": "Reached Council tier trust score", "icon": "crown"},
        {"id": "mentor", "name": "Mentor", "description": "Part of Shadow Cabinet mentorship", "icon": "graduation-cap"},
        {"id": "crisis_responder", "name": "Crisis Responder", "description": "Participated in Flash Strategy event", "icon": "alert-triangle"}
    ]
    return {"badges": badges}

# ============== AI PULSE ROUTES ==============

@api_router.get("/pulse/alerts")
async def get_pulse_alerts(current_user: dict = Depends(get_current_user)):
    """Get AI-generated pulse alerts for current issues"""
    user_sector = current_user.get("sector", "B")
    sector_name = SECTORS.get(user_sector, {}).get("name", "Business")
    
    context = f"Generate 3 brief, actionable global issue alerts relevant to the {sector_name} sector. Focus on current challenges that require cross-sector collaboration. Format as JSON array with fields: title, description, severity (high/medium/low), metrics_category, recommended_sectors (list of sector letters A-G)."
    
    ai_response = await get_ai_suggestions(context, "pulse")
    
    # Also get recent solutions that might be relevant
    recent_solutions = await db.solutions.find(
        {"sector_tags": user_sector, "status": "active"},
        {"_id": 0}
    ).sort("created_at", -1).limit(3).to_list(3)
    
    return {
        "ai_alerts": ai_response,
        "trending_solutions": recent_solutions
    }

@api_router.get("/pulse/quests")
async def get_impact_quests(current_user: dict = Depends(get_current_user)):
    """Get personalized impact quests"""
    user = current_user
    sector_name = SECTORS.get(user.get("sector", "B"), {}).get("name", "Business")
    
    context = f"Generate 3 personalized impact quests for a {sector_name} leader with {user.get('impact_points', 0)} impact points. Quests should be specific, achievable actions that contribute to global solutions. Format each quest with: title, description, points_reward (10-50), estimated_time, category (connect/create/collaborate)."
    
    ai_response = await get_ai_suggestions(context, "quest")
    
    return {"quests": ai_response}

# ============== ONBOARDING ROUTES ==============

@api_router.get("/onboarding/status")
async def get_onboarding_status(current_user: dict = Depends(get_current_user)):
    """Get current onboarding day and tasks"""
    day = current_user.get("onboarding_day", 1)
    
    onboarding_tasks = {
        1: {"title": "Complete Your Profile", "description": "Add your headline, bio, and photo", "action": "profile"},
        2: {"title": "AI Briefing", "description": "Get your personalized pulse on global issues", "action": "pulse"},
        3: {"title": "First Connection", "description": "Connect with a leader from another sector", "action": "connect"},
        4: {"title": "Join a War Room", "description": "Observe a strategy discussion", "action": "war-room"},
        5: {"title": "Shadow Cabinet", "description": "Find a mentor or mentee", "action": "mentorship"},
        6: {"title": "Your First Event", "description": "RSVP to an upcoming gathering", "action": "events"},
        7: {"title": "Legacy Dashboard", "description": "See your initial impact metrics", "action": "dashboard"}
    }
    
    return {
        "current_day": day,
        "task": onboarding_tasks.get(day, onboarding_tasks[7]),
        "completed_days": list(range(1, day))
    }

@api_router.post("/onboarding/advance")
async def advance_onboarding(current_user: dict = Depends(get_current_user)):
    """Advance to the next onboarding day"""
    current_day = current_user.get("onboarding_day", 1)
    if current_day < 7:
        new_day = current_day + 1
        await db.users.update_one({"id": current_user["id"]}, {"$set": {"onboarding_day": new_day}})
        await award_points(current_user["id"], "onboarding_day_completed", 10)
        return {"new_day": new_day, "message": "Onboarding advanced!"}
    return {"new_day": 7, "message": "Onboarding complete!"}

# ============== NOTIFICATIONS ==============

class NotificationCreate(BaseModel):
    user_id: str
    type: str  # connection_request, vouch, event_invite, milestone_assigned, solution_comment
    title: str
    message: str
    link: Optional[str] = None
    related_id: Optional[str] = None

@api_router.get("/notifications")
async def get_notifications(current_user: dict = Depends(get_current_user), skip: int = 0, limit: int = 20):
    notifications = await db.notifications.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    unread_count = await db.notifications.count_documents({
        "user_id": current_user["id"],
        "read": False
    })
    
    return {"notifications": notifications, "unread_count": unread_count}

@api_router.post("/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.notifications.update_one(
        {"id": notification_id, "user_id": current_user["id"]},
        {"$set": {"read": True}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"message": "Notification marked as read"}

@api_router.post("/notifications/mark-all-read")
async def mark_all_notifications_read(current_user: dict = Depends(get_current_user)):
    await db.notifications.update_many(
        {"user_id": current_user["id"], "read": False},
        {"$set": {"read": True}}
    )
    return {"message": "All notifications marked as read"}

async def create_notification(user_id: str, notif_type: str, title: str, message: str, link: str = None, related_id: str = None):
    """Helper function to create notifications"""
    notif_doc = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "type": notif_type,
        "title": title,
        "message": message,
        "link": link,
        "related_id": related_id,
        "read": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.notifications.insert_one(notif_doc)
    
    # Broadcast real-time notification via WebSocket
    asyncio.create_task(broadcast_notification(user_id, {
        "id": notif_doc["id"],
        "type": notif_type,
        "title": title,
        "message": message,
        "link": link,
        "created_at": notif_doc["created_at"]
    }))
    
    return notif_doc

# ============== ADMIN / GOD'S EYE DASHBOARD ==============

# Helper function to verify admin access
async def verify_admin(user: dict):
    """Check if user has admin privileges"""
    # Check is_admin flag in the user document
    user_doc = await db.users.find_one({"id": user["id"]}, {"is_admin": 1})
    if user_doc and user_doc.get("is_admin"):
        return True
    # Also allow council-tier users (trust score >= 500) to access admin dashboard
    if user.get("trust_score", 0) >= 500:
        return True
    return False

@api_router.get("/admin/stats")
async def get_admin_stats(user: dict = Depends(get_current_user)):
    """Get platform-wide statistics for God's Eye dashboard"""
    # Verify admin access
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Get counts
    total_users = await db.users.count_documents({})
    total_solutions = await db.solutions.count_documents({})
    total_events = await db.events.count_documents({})
    total_war_rooms = await db.war_rooms.count_documents({})
    total_connections = await db.connections.count_documents({"status": "accepted"})
    
    # Get sector distribution
    sector_pipeline = [
        {"$group": {"_id": "$sector", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    sector_data = await db.users.aggregate(sector_pipeline).to_list(None)
    sectors = {item["_id"]: item["count"] for item in sector_data if item["_id"]}
    
    # Get recent activity (last 24 hours)
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    new_users_24h = await db.users.count_documents({"created_at": {"$gte": yesterday.isoformat()}})
    new_solutions_24h = await db.solutions.count_documents({"created_at": {"$gte": yesterday.isoformat()}})
    
    # Get trust score distribution
    trust_pipeline = [
        {"$bucket": {
            "groupBy": "$trust_score",
            "boundaries": [0, 100, 200, 500, 1000],
            "default": "council",
            "output": {"count": {"$sum": 1}}
        }}
    ]
    trust_data = await db.users.aggregate(trust_pipeline).to_list(None)
    trust_tiers = {"bronze": 0, "silver": 0, "gold": 0, "council": 0}
    for item in trust_data:
        if item["_id"] == 0:
            trust_tiers["bronze"] = item["count"]
        elif item["_id"] == 100:
            trust_tiers["silver"] = item["count"]
        elif item["_id"] == 200:
            trust_tiers["gold"] = item["count"]
        elif item["_id"] == "council" or item["_id"] == 500:
            trust_tiers["council"] = item["count"]
    
    # Get top contributors
    top_contributors = await db.users.find(
        {},
        {"_id": 0, "id": 1, "full_name": 1, "sector": 1, "trust_score": 1, "impact_points": 1}
    ).sort("impact_points", -1).limit(10).to_list(None)
    
    return {
        "totals": {
            "users": total_users,
            "solutions": total_solutions,
            "events": total_events,
            "war_rooms": total_war_rooms,
            "connections": total_connections
        },
        "sectors": sectors,
        "activity_24h": {
            "new_users": new_users_24h,
            "new_solutions": new_solutions_24h
        },
        "trust_tiers": trust_tiers,
        "top_contributors": top_contributors
    }

@api_router.get("/admin/activity-feed")
async def get_admin_activity(
    limit: int = 50,
    user: dict = Depends(get_current_user)
):
    """Get recent platform activity for real-time visualization"""
    # Verify admin access
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    activities = []
    
    # Get recent posts
    posts = await db.posts.find({}).sort("created_at", -1).limit(limit // 3).to_list(None)
    for post in posts:
        activities.append({
            "type": "post",
            "user_id": post.get("author_id"),
            "timestamp": post.get("created_at"),
            "data": {"content_preview": post.get("content", "")[:50]}
        })
    
    # Get recent solutions
    solutions = await db.solutions.find({}).sort("created_at", -1).limit(limit // 3).to_list(None)
    for sol in solutions:
        activities.append({
            "type": "solution",
            "user_id": sol.get("author_id"),
            "timestamp": sol.get("created_at"),
            "data": {"title": sol.get("title"), "sector_tags": sol.get("sector_tags", [])}
        })
    
    # Get recent connections
    connections = await db.connections.find({"status": "accepted"}).sort("updated_at", -1).limit(limit // 3).to_list(None)
    for conn in connections:
        activities.append({
            "type": "connection",
            "user_id": conn.get("requester_id"),
            "timestamp": conn.get("updated_at"),
            "data": {"target_id": conn.get("target_id")}
        })
    
    # Sort all by timestamp
    activities.sort(key=lambda x: x.get("timestamp") or "", reverse=True)
    
    return {"activities": activities[:limit]}

@api_router.get("/admin/network-graph")
async def get_network_graph(user: dict = Depends(get_current_user)):
    """Get user connection network for 3D visualization"""
    # Verify admin access
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Get all users with basic info
    users = await db.users.find(
        {},
        {"_id": 0, "id": 1, "full_name": 1, "sector": 1, "trust_score": 1, "impact_points": 1}
    ).limit(100).to_list(None)
    
    # Get all accepted connections
    connections = await db.connections.find(
        {"status": "accepted"},
        {"_id": 0, "requester_id": 1, "target_id": 1}
    ).to_list(None)
    
    # Build nodes and edges
    nodes = []
    for u in users:
        nodes.append({
            "id": u["id"],
            "name": u.get("full_name", "Unknown"),
            "sector": u.get("sector", "B"),
            "trust_score": u.get("trust_score", 0),
            "impact_points": u.get("impact_points", 0)
        })
    
    edges = []
    for c in connections:
        edges.append({
            "source": c["requester_id"],
            "target": c["target_id"]
        })
    
    return {"nodes": nodes, "edges": edges}

@api_router.get("/admin/check")
async def check_admin_status(user: dict = Depends(get_current_user)):
    """Check if current user has admin access"""
    is_admin = await verify_admin(user)
    return {
        "is_admin": is_admin,
        "user_id": user["id"],
        "reason": "is_admin_flag" if is_admin else "insufficient_privileges"
    }

@api_router.post("/admin/grant/{user_id}")
async def grant_admin(user_id: str, user: dict = Depends(get_current_user)):
    """Grant admin privileges to a user (requires existing admin)"""
    # Check if current user is admin
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Update target user
    result = await db.users.update_one(
        {"id": user_id},
        {"$set": {"is_admin": True}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": f"Admin privileges granted to user {user_id}"}

@api_router.post("/admin/revoke/{user_id}")
async def revoke_admin(user_id: str, user: dict = Depends(get_current_user)):
    """Revoke admin privileges from a user (requires existing admin)"""
    # Check if current user is admin
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Prevent self-revocation
    if user_id == user["id"]:
        raise HTTPException(status_code=400, detail="Cannot revoke your own admin privileges")
    
    # Update target user
    result = await db.users.update_one(
        {"id": user_id},
        {"$set": {"is_admin": False}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": f"Admin privileges revoked from user {user_id}"}

@api_router.get("/admin/users")
async def get_admin_users(
    page: int = 1,
    limit: int = 20,
    search: Optional[str] = None,
    sector: Optional[str] = None,
    is_admin_filter: Optional[bool] = None,
    is_verified_filter: Optional[bool] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    user: dict = Depends(get_current_user)
):
    """Get paginated list of users for admin panel"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Build query
    query = {}
    if search:
        query["$or"] = [
            {"full_name": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}}
        ]
    if sector:
        query["sector"] = sector
    if is_admin_filter is not None:
        query["is_admin"] = is_admin_filter
    if is_verified_filter is not None:
        query["is_verified"] = is_verified_filter
    
    # Count total
    total = await db.users.count_documents(query)
    
    # Sort
    sort_direction = -1 if sort_order == "desc" else 1
    sort_field = sort_by if sort_by in ["created_at", "trust_score", "impact_points", "full_name"] else "created_at"
    
    # Fetch users
    skip = (page - 1) * limit
    users = await db.users.find(
        query,
        {"_id": 0, "password_hash": 0}
    ).sort(sort_field, sort_direction).skip(skip).limit(limit).to_list(None)
    
    return {
        "users": users,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit
    }

@api_router.get("/admin/users/{user_id}")
async def get_admin_user_detail(user_id: str, user: dict = Depends(get_current_user)):
    """Get detailed user info for admin panel"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    target_user = await db.users.find_one({"id": user_id}, {"_id": 0, "password_hash": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get user's activity stats
    posts_count = await db.posts.count_documents({"author_id": user_id})
    solutions_count = await db.solutions.count_documents({"author_id": user_id})
    connections_count = await db.connections.count_documents({
        "$or": [{"requester_id": user_id}, {"target_id": user_id}],
        "status": "accepted"
    })
    
    target_user["activity"] = {
        "posts": posts_count,
        "solutions": solutions_count,
        "connections": connections_count
    }
    
    return target_user

@api_router.put("/admin/users/{user_id}")
async def update_admin_user(user_id: str, updates: dict, user: dict = Depends(get_current_user)):
    """Update user properties (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Allowed fields to update
    allowed_fields = ["is_verified", "is_admin", "is_banned", "trust_score", "membership_tier", "sector"]
    
    # Filter updates to only allowed fields
    safe_updates = {k: v for k, v in updates.items() if k in allowed_fields}
    
    if not safe_updates:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    # Prevent self-demotion
    if user_id == user["id"] and safe_updates.get("is_admin") is False:
        raise HTTPException(status_code=400, detail="Cannot remove your own admin privileges")
    
    result = await db.users.update_one(
        {"id": user_id},
        {"$set": safe_updates}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": "User updated", "updated_fields": list(safe_updates.keys())}

@api_router.delete("/admin/users/{user_id}")
async def delete_admin_user(user_id: str, user: dict = Depends(get_current_user)):
    """Soft delete a user (ban) - admin only"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Prevent self-deletion
    if user_id == user["id"]:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    
    # Soft delete by setting is_banned and clearing sensitive data
    result = await db.users.update_one(
        {"id": user_id},
        {
            "$set": {
                "is_banned": True,
                "banned_at": datetime.now(timezone.utc).isoformat(),
                "banned_by": user["id"]
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": f"User {user_id} has been banned"}

@api_router.post("/admin/users/{user_id}/unban")
async def unban_admin_user(user_id: str, user: dict = Depends(get_current_user)):
    """Unban a user - admin only"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.users.update_one(
        {"id": user_id},
        {
            "$set": {"is_banned": False},
            "$unset": {"banned_at": "", "banned_by": ""}
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": f"User {user_id} has been unbanned"}

# ============== CONTENT MODERATION ==============

class ReportCreate(BaseModel):
    content_type: str  # 'post', 'solution', 'user', 'comment'
    content_id: str
    reason: str  # 'spam', 'harassment', 'misinformation', 'inappropriate', 'other'
    description: Optional[str] = None

# ============== EMAIL NOTIFICATION HELPER ==============
# Mock email system - logs to database and console
# Can be upgraded to real Resend emails by adding RESEND_API_KEY

REASON_LABELS = {
    'spam': 'Spam',
    'harassment': 'Harassment', 
    'misinformation': 'Misinformation',
    'inappropriate': 'Inappropriate Content',
    'other': 'Other'
}

async def notify_admins_new_report(report_doc: dict, content_preview: str = None):
    """
    Send notification to all admin users when a new report is submitted.
    Currently logs to database (mock). Upgrade to Resend for real emails.
    """
    try:
        # Get all admin users
        admins = await db.users.find({"is_admin": True}, {"_id": 0, "id": 1, "email": 1, "full_name": 1}).to_list(None)
        
        if not admins:
            print("[EMAIL] No admin users found to notify")
            return
        
        reason_label = REASON_LABELS.get(report_doc['reason'], report_doc['reason'])
        now = datetime.now(timezone.utc).isoformat()
        
        # Create email notification record for each admin
        for admin in admins:
            email_log = {
                "id": str(uuid.uuid4()),
                "type": "moderation_alert",
                "recipient_id": admin["id"],
                "recipient_email": admin["email"],
                "recipient_name": admin.get("full_name", "Admin"),
                "subject": f"[GCN Moderation] New {report_doc['content_type']} reported for {reason_label}",
                "html_content": f"""
                    <h2>New Content Report</h2>
                    <p><strong>Type:</strong> {report_doc['content_type'].capitalize()}</p>
                    <p><strong>Reason:</strong> {reason_label}</p>
                    <p><strong>Reported by:</strong> {report_doc['reporter_name']}</p>
                    <p><strong>Description:</strong> {report_doc.get('description') or 'No description provided'}</p>
                    {f'<p><strong>Content Preview:</strong> {content_preview[:200]}...</p>' if content_preview else ''}
                    <hr>
                    <p>Please review this report in the <a href="/admin">God's Eye Dashboard</a>.</p>
                """,
                "status": "logged",  # 'logged' for mock, 'sent' for real emails
                "report_id": report_doc["id"],
                "created_at": now
            }
            
            # Store in database for audit trail
            await db.email_logs.insert_one(email_log)
            
            # Log to console (visible in backend logs)
            print(f"[EMAIL NOTIFICATION] To: {admin['email']}")
            print(f"  Subject: {email_log['subject']}")
            print(f"  Report ID: {report_doc['id']}")
            
            # Also create an in-app notification for the admin
            notification_doc = {
                "id": str(uuid.uuid4()),
                "user_id": admin["id"],
                "type": "moderation_alert",
                "title": "New Content Report",
                "message": f"A {report_doc['content_type']} has been reported for {reason_label.lower()}",
                "link": "/admin",
                "read": False,
                "created_at": now
            }
            await db.notifications.insert_one(notification_doc)
        
        print(f"[EMAIL] Notified {len(admins)} admin(s) about report {report_doc['id']}")
        
    except Exception as e:
        # Don't fail the report creation if notification fails
        print(f"[EMAIL ERROR] Failed to notify admins: {str(e)}")

@api_router.post("/reports")
async def create_report(report: ReportCreate, user: dict = Depends(get_current_user)):
    """Submit a content report"""
    report_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Validate content exists and get preview
    content = None
    content_preview = None
    if report.content_type == 'post':
        content = await db.feed_posts.find_one({"id": report.content_id})
        if content:
            content_preview = content.get("content", "")[:200]
    elif report.content_type == 'solution':
        content = await db.solutions.find_one({"id": report.content_id})
        if content:
            content_preview = content.get("title", "") + " - " + content.get("description", "")[:150]
    elif report.content_type == 'user':
        content = await db.users.find_one({"id": report.content_id})
        if content:
            content_preview = f"User: {content.get('full_name', 'Unknown')}"
    
    if not content and report.content_type != 'comment':
        raise HTTPException(status_code=404, detail="Content not found")
    
    report_doc = {
        "id": report_id,
        "content_type": report.content_type,
        "content_id": report.content_id,
        "reason": report.reason,
        "description": report.description,
        "reported_by": user["id"],
        "reporter_name": user["full_name"],
        "status": "pending",  # pending, reviewed, actioned, dismissed
        "created_at": now,
        "reviewed_at": None,
        "reviewed_by": None,
        "action_taken": None
    }
    
    await db.reports.insert_one(report_doc)
    
    # Notify all admin users about the new report (async, non-blocking)
    asyncio.create_task(notify_admins_new_report(report_doc, content_preview))
    
    return {"message": "Report submitted", "report_id": report_id}

@api_router.get("/admin/moderation/queue")
async def get_moderation_queue(
    page: int = 1,
    limit: int = 20,
    content_type: Optional[str] = None,
    status: str = "pending",
    reason: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get content moderation queue"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Build query
    query = {}
    if status:
        query["status"] = status
    if content_type:
        query["content_type"] = content_type
    if reason:
        query["reason"] = reason
    
    # Count total
    total = await db.reports.count_documents(query)
    
    # Fetch reports
    skip = (page - 1) * limit
    reports = await db.reports.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(None)
    
    # Enrich with content details
    enriched_reports = []
    for report in reports:
        enriched = {**report}
        
        # Get content preview
        if report["content_type"] == "post":
            post = await db.feed_posts.find_one({"id": report["content_id"]}, {"_id": 0, "content": 1, "author_id": 1})
            if post:
                enriched["content_preview"] = post.get("content", "")[:200]
                author = await db.users.find_one({"id": post.get("author_id")}, {"_id": 0, "full_name": 1})
                enriched["content_author"] = author.get("full_name") if author else "Unknown"
        elif report["content_type"] == "solution":
            solution = await db.solutions.find_one({"id": report["content_id"]}, {"_id": 0, "title": 1, "body": 1, "author_id": 1})
            if solution:
                enriched["content_preview"] = f"{solution.get('title', '')}: {solution.get('body', '')[:150]}"
                author = await db.users.find_one({"id": solution.get("author_id")}, {"_id": 0, "full_name": 1})
                enriched["content_author"] = author.get("full_name") if author else "Unknown"
        elif report["content_type"] == "user":
            reported_user = await db.users.find_one({"id": report["content_id"]}, {"_id": 0, "full_name": 1, "email": 1})
            if reported_user:
                enriched["content_preview"] = f"{reported_user.get('full_name')} ({reported_user.get('email')})"
                enriched["content_author"] = reported_user.get("full_name")
        
        enriched_reports.append(enriched)
    
    return {
        "reports": enriched_reports,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit
    }

@api_router.get("/admin/moderation/stats")
async def get_moderation_stats(user: dict = Depends(get_current_user)):
    """Get moderation statistics"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Count by status
    pending = await db.reports.count_documents({"status": "pending"})
    reviewed = await db.reports.count_documents({"status": "reviewed"})
    actioned = await db.reports.count_documents({"status": "actioned"})
    dismissed = await db.reports.count_documents({"status": "dismissed"})
    
    # Count by reason
    reason_pipeline = [
        {"$group": {"_id": "$reason", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    reason_stats = await db.reports.aggregate(reason_pipeline).to_list(None)
    
    # Count by content type
    type_pipeline = [
        {"$group": {"_id": "$content_type", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    type_stats = await db.reports.aggregate(type_pipeline).to_list(None)
    
    return {
        "by_status": {
            "pending": pending,
            "reviewed": reviewed,
            "actioned": actioned,
            "dismissed": dismissed
        },
        "by_reason": {item["_id"]: item["count"] for item in reason_stats if item["_id"]},
        "by_type": {item["_id"]: item["count"] for item in type_stats if item["_id"]},
        "total": pending + reviewed + actioned + dismissed
    }

@api_router.get("/admin/email-logs")
async def get_email_logs(
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(get_current_user)
):
    """Get email notification logs (for admin debugging)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    skip = (page - 1) * limit
    total = await db.email_logs.count_documents({})
    logs = await db.email_logs.find({}, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(None)
    
    return {
        "logs": logs,
        "total": total,
        "page": page,
        "pages": (total + limit - 1) // limit if total > 0 else 0
    }

@api_router.put("/admin/moderation/{report_id}")
async def review_report(
    report_id: str,
    action_data: dict,
    user: dict = Depends(get_current_user)
):
    """Review and take action on a report"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Get report
    report = await db.reports.find_one({"id": report_id})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    action = action_data.get("action")  # 'approve', 'reject', 'dismiss', 'ban_user', 'delete_content'
    notes = action_data.get("notes", "")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Update report status
    update_data = {
        "status": "actioned" if action in ["approve", "ban_user", "delete_content"] else "dismissed" if action == "dismiss" else "reviewed",
        "reviewed_at": now,
        "reviewed_by": user["id"],
        "reviewer_name": user["full_name"],
        "action_taken": action,
        "review_notes": notes
    }
    
    await db.reports.update_one({"id": report_id}, {"$set": update_data})
    
    # Take action based on decision
    if action == "delete_content":
        if report["content_type"] == "post":
            await db.feed_posts.update_one(
                {"id": report["content_id"]},
                {"$set": {"is_deleted": True, "deleted_at": now, "deleted_by": user["id"]}}
            )
        elif report["content_type"] == "solution":
            await db.solutions.update_one(
                {"id": report["content_id"]},
                {"$set": {"is_deleted": True, "deleted_at": now, "deleted_by": user["id"]}}
            )
    elif action == "ban_user":
        # Get content author
        author_id = None
        if report["content_type"] == "post":
            post = await db.feed_posts.find_one({"id": report["content_id"]})
            author_id = post.get("author_id") if post else None
        elif report["content_type"] == "solution":
            solution = await db.solutions.find_one({"id": report["content_id"]})
            author_id = solution.get("author_id") if solution else None
        elif report["content_type"] == "user":
            author_id = report["content_id"]
        
        if author_id:
            await db.users.update_one(
                {"id": author_id},
                {"$set": {"is_banned": True, "banned_at": now, "banned_by": user["id"], "ban_reason": "Moderation action"}}
            )
    
    return {"message": f"Report {action}ed", "report_id": report_id}

@api_router.get("/admin/moderation/{report_id}")
async def get_report_detail(report_id: str, user: dict = Depends(get_current_user)):
    """Get detailed report information"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    report = await db.reports.find_one({"id": report_id}, {"_id": 0})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Get full content
    if report["content_type"] == "post":
        content = await db.feed_posts.find_one({"id": report["content_id"]}, {"_id": 0})
        if content:
            author = await db.users.find_one({"id": content.get("author_id")}, {"_id": 0, "full_name": 1, "email": 1, "sector": 1})
            report["content"] = content
            report["content_author_details"] = author
    elif report["content_type"] == "solution":
        content = await db.solutions.find_one({"id": report["content_id"]}, {"_id": 0})
        if content:
            author = await db.users.find_one({"id": content.get("author_id")}, {"_id": 0, "full_name": 1, "email": 1, "sector": 1})
            report["content"] = content
            report["content_author_details"] = author
    elif report["content_type"] == "user":
        content = await db.users.find_one({"id": report["content_id"]}, {"_id": 0, "password_hash": 0})
        report["content"] = content
    
    # Get reporter details
    reporter = await db.users.find_one({"id": report["reported_by"]}, {"_id": 0, "full_name": 1, "email": 1})
    report["reporter_details"] = reporter
    
    # Get other reports for same content
    similar_reports = await db.reports.count_documents({
        "content_id": report["content_id"],
        "id": {"$ne": report_id}
    })
    report["similar_reports_count"] = similar_reports
    
    return report

# ============== SECTORS INFO ==============

@api_router.get("/sectors")
async def get_sectors():
    return {"sectors": SECTORS}

@api_router.get("/metrics")
async def get_metrics():
    return {"metrics": METRIC_CATEGORIES}

# ============== ROOT ROUTE ==============

@api_router.get("/")
async def root():
    return {"message": "GCN - Global Council of Nations API", "version": "1.0.0"}

# Include the router in the main app
app.include_router(api_router)

# Include modular routes (gradually replacing routes from api_router)
# These routes are mounted with /api prefix to match the legacy api_router
if MODULAR_ROUTES_AVAILABLE:
    app.include_router(auth_router, prefix="/api", tags=["Authentication (Modular)"])
    app.include_router(profiles_router, prefix="/api", tags=["Profiles (Modular)"])
    app.include_router(connections_router, prefix="/api", tags=["Connections (Modular)"])
    app.include_router(solutions_router, prefix="/api", tags=["Solutions (Modular)"])
    app.include_router(events_router, prefix="/api", tags=["Events (Modular)"])
    app.include_router(war_rooms_router, prefix="/api", tags=["War Rooms (Modular)"])
    app.include_router(admin_router, prefix="/api", tags=["Admin (Modular)"])
    app.include_router(moderation_router, prefix="/api", tags=["Moderation (Modular)"])
    logger.info("All 8 modular route modules mounted at /api prefix")

# ============== WEBSOCKET ENDPOINTS ==============

async def verify_ws_token(token: str) -> Optional[dict]:
    """Verify JWT token for WebSocket connection"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        if not user_id:
            return None
        user = await db.users.find_one({"id": user_id})
        return user
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

@app.websocket("/api/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    """Main WebSocket endpoint for real-time communication"""
    user = await verify_ws_token(token)
    if not user:
        await websocket.close(code=4001, reason="Invalid or expired token")
        return
    
    user_id = user["id"]
    await ws_manager.connect(websocket, user_id)
    
    try:
        while True:
            data = await websocket.receive_json()
            action = data.get("action")
            
            if action == "subscribe_war_room":
                room_id = data.get("room_id")
                if room_id:
                    ws_manager.subscribe_war_room(user_id, room_id)
                    await websocket.send_json({"type": "subscribed", "channel": "war_room", "id": room_id})
            
            elif action == "unsubscribe_war_room":
                room_id = data.get("room_id")
                if room_id:
                    ws_manager.unsubscribe_war_room(user_id, room_id)
                    await websocket.send_json({"type": "unsubscribed", "channel": "war_room", "id": room_id})
            
            elif action == "subscribe_solution":
                solution_id = data.get("solution_id")
                if solution_id:
                    ws_manager.subscribe_solution(user_id, solution_id)
                    await websocket.send_json({"type": "subscribed", "channel": "solution", "id": solution_id})
            
            elif action == "unsubscribe_solution":
                solution_id = data.get("solution_id")
                if solution_id:
                    ws_manager.unsubscribe_solution(user_id, solution_id)
                    await websocket.send_json({"type": "unsubscribed", "channel": "solution", "id": solution_id})
            
            elif action == "ping":
                await websocket.send_json({"type": "pong"})
            
            else:
                await websocket.send_json({"type": "error", "message": f"Unknown action: {action}"})
    
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id)
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
        ws_manager.disconnect(websocket, user_id)

# Helper function to broadcast real-time updates
async def broadcast_notification(user_id: str, notification: dict):
    """Send real-time notification to user"""
    await ws_manager.send_personal(user_id, {
        "type": "notification",
        "data": notification
    })

async def broadcast_war_room_message(war_room_id: str, message: dict, sender_id: str):
    """Broadcast new message to war room subscribers"""
    await ws_manager.broadcast_to_war_room(war_room_id, {
        "type": "war_room_message",
        "room_id": war_room_id,
        "data": message
    }, exclude_user=sender_id)

async def broadcast_consensus_change(solution_id: str, consensus_data: dict):
    """Broadcast consensus update to solution watchers"""
    await ws_manager.broadcast_consensus_update(solution_id, {
        "type": "consensus_update",
        "solution_id": solution_id,
        "data": consensus_data
    })

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
