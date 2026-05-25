"""
GCN - Global Council of Nations API
Main FastAPI Application - Microservices Ready

This is the refactored, clean version of the server.
All routes have been extracted to modular files in /routes/
Includes Redis caching, distributed WebSocket, and rate limiting.
"""
from fastapi import FastAPI, APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from core.csrf_middleware import CSRFMiddleware
from contextlib import asynccontextmanager
import os
import sys
import logging
from pathlib import Path
from typing import Optional
import jwt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Add backend directory to Python path for module imports
sys.path.insert(0, str(ROOT_DIR))
from core.config import settings

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(
    mongo_url,
    maxPoolSize=100,
    minPoolSize=10
)
db = client[os.environ['DB_NAME']]

# JWT Config
JWT_SECRET = os.environ.get('JWT_SECRET', 'gcn_secret_key')
JWT_ALGORITHM = "HS256"

# Import microservices components
from core.cache import cache_manager
from core.distributed_websocket import distributed_ws_manager
from core.realtime_manager import realtime_manager
from core.indexes import create_indexes

# ============== WEBSOCKET CONNECTION MANAGER ==============

class ConnectionManager:
    """Manages WebSocket connections for real-time features"""
    
    MAX_CONNECTIONS_PER_USER = 5  # Prevent WS connection flooding
    
    def __init__(self):
        self.active_connections = {}
        self.war_room_subscriptions = {}
        self.solution_subscriptions = {}
        self.vr_room_subscriptions = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        # Enforce per-user connection limit
        if len(self.active_connections[user_id]) >= self.MAX_CONNECTIONS_PER_USER:
            # Close oldest connection
            oldest = self.active_connections[user_id].pop(0)
            try:
                await oldest.close(code=4002, reason="Too many connections")
            except Exception:
                pass
        self.active_connections[user_id].append(websocket)
        logger.info(f"WebSocket connected for user {user_id}")
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        for room_id, users in self.war_room_subscriptions.items():
            users.discard(user_id)
        for sol_id, users in self.solution_subscriptions.items():
            users.discard(user_id)
        for vr_id, users in self.vr_room_subscriptions.items():
            users.discard(user_id)
        logger.info(f"WebSocket disconnected for user {user_id}")
    
    async def send_personal(self, user_id: str, message: dict):
        if user_id in self.active_connections:
            disconnected = []
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Failed to send to {user_id}: {e}")
                    disconnected.append(connection)
            for conn in disconnected:
                self.active_connections[user_id].remove(conn)
    
    async def broadcast_to_war_room(self, war_room_id: str, message: dict, exclude_user: str = None):
        if war_room_id in self.war_room_subscriptions:
            for user_id in self.war_room_subscriptions[war_room_id]:
                if user_id != exclude_user:
                    await self.send_personal(user_id, message)
    
    async def broadcast_consensus_update(self, solution_id: str, message: dict):
        if solution_id in self.solution_subscriptions:
            for user_id in self.solution_subscriptions[solution_id]:
                await self.send_personal(user_id, message)
    
    async def broadcast_to_vr_room(self, vr_room_id: str, message: dict, exclude_user: str = None):
        """Broadcast message to all users subscribed to a VR room"""
        if vr_room_id in self.vr_room_subscriptions:
            for user_id in self.vr_room_subscriptions[vr_room_id]:
                if user_id != exclude_user:
                    await self.send_personal(user_id, message)
    
    def subscribe_war_room(self, user_id: str, war_room_id: str):
        if war_room_id not in self.war_room_subscriptions:
            self.war_room_subscriptions[war_room_id] = set()
        self.war_room_subscriptions[war_room_id].add(user_id)
    
    def subscribe_solution(self, user_id: str, solution_id: str):
        if solution_id not in self.solution_subscriptions:
            self.solution_subscriptions[solution_id] = set()
        self.solution_subscriptions[solution_id].add(user_id)
    
    def subscribe_vr_room(self, user_id: str, vr_room_id: str):
        """Subscribe user to VR room updates"""
        if vr_room_id not in self.vr_room_subscriptions:
            self.vr_room_subscriptions[vr_room_id] = set()
        self.vr_room_subscriptions[vr_room_id].add(user_id)
    
    def unsubscribe_war_room(self, user_id: str, war_room_id: str):
        if war_room_id in self.war_room_subscriptions:
            self.war_room_subscriptions[war_room_id].discard(user_id)
    
    def unsubscribe_solution(self, user_id: str, solution_id: str):
        if solution_id in self.solution_subscriptions:
            self.solution_subscriptions[solution_id].discard(user_id)
    
    def unsubscribe_vr_room(self, user_id: str, vr_room_id: str):
        """Unsubscribe user from VR room updates"""
        if vr_room_id in self.vr_room_subscriptions:
            self.vr_room_subscriptions[vr_room_id].discard(user_id)


# Global instances
ws_manager = ConnectionManager()

# ============== LIFESPAN CONTEXT MANAGER ==============

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events"""
    # Startup
    logger.info("Starting GCN API server...")
    
    # Initialize Redis cache
    try:
        await cache_manager.initialize()
        logger.info("Redis cache initialized")
    except Exception as e:
        logger.warning(f"Redis not available: {e}. Running without caching.")
    
    # Start distributed WebSocket manager
    await distributed_ws_manager.start()
    
    # Create MongoDB indexes
    try:
        await create_indexes(db)
        logger.info("MongoDB indexes verified")
    except Exception as e:
        logger.error(f"Failed to create indexes: {e}")
    
# Initialize RBAC system with default roles
    try:
        from core.rbac import rbac_manager
        await rbac_manager.initialize()
        logger.info("RBAC system initialized with default roles")
    except Exception as e:
        logger.critical(f"Failed to initialize RBAC: {e}")
        raise RuntimeError(
            "RBAC initialization failed — refusing to start without access control. "
            "Check rbac configuration and try again."
        )

    # Initialize OpenTelemetry tracing
    try:
        from core.tracing import init_tracing
        init_tracing(service_name="gcn-api", service_version="2.1.0")
        logger.info("OpenTelemetry tracing initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize OpenTelemetry tracing: {e}")

    # Initialize feature flags
    try:
        from core.feature_flags import feature_flags
        await feature_flags.initialize()
        logger.info("Feature flags initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize feature flags: {e}")

    # Initialize audit logging
    try:
        from core.audit_logger import audit_logger
        logger.info("Audit logging initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize audit logging: {e}")
    
    # Start event reminder scheduler
    try:
        from core.reminder_scheduler import start_reminder_scheduler
        start_reminder_scheduler()
        logger.info("Event reminder scheduler started")
    except Exception as e:
        logger.warning(f"Failed to start reminder scheduler: {e}")
    
    # Start impact report scheduler
    try:
        from core.impact_report_scheduler import start_impact_report_scheduler
        start_impact_report_scheduler()
        logger.info("Impact report scheduler started")
    except Exception as e:
        logger.warning(f"Failed to start impact report scheduler: {e}")
    
    # Start GDPR data export processor
    try:
        from core.data_export_processor import start_export_processor
        start_export_processor()
        logger.info("GDPR data export processor started")
    except Exception as e:
        logger.warning(f"Failed to start data export processor: {e}")
    
    # Start GDPR data deletion processor
    try:
        from core.data_deletion_processor import start_deletion_processor
        start_deletion_processor()
        logger.info("GDPR data deletion processor started")
    except Exception as e:
        logger.warning(f"Failed to start data deletion processor: {e}")
    
    
    # Initialize intelligent push scheduler
    try:
        from core.intelligent_push_scheduler import intelligent_push_scheduler
        await intelligent_push_scheduler.initialize(db)
        logger.info("Intelligent push scheduler initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize intelligent push scheduler: {e}")
    
    # Initialize enhanced notification triggers
    try:
        from core.enhanced_notification_triggers import initialize_enhanced_triggers
        await initialize_enhanced_triggers(db, intelligent_push_scheduler)
        logger.info("Enhanced notification triggers initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize enhanced notification triggers: {e}")
    
    # Initialize digest service
    try:
        from core.digest_notification_service import initialize_digest_service, start_digest_scheduler
        await initialize_digest_service(db, intelligent_push_scheduler)
        start_digest_scheduler()
        logger.info("Digest notification service initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize digest service: {e}")
    # Start scheduled push broadcasts loop
    try:
        from routes.push_schedule import start_scheduler as start_push_schedule
        start_push_schedule()
        logger.info("Scheduled push broadcast loop started")
    except Exception as e:
        logger.warning(f"Failed to start push schedule loop: {e}")

    # Start Pulse AI scheduler (proactive triggers & reminders)
    try:
        from services.pulse.scheduler import start_pulse_ai_scheduler
        start_pulse_ai_scheduler()
        logger.info("Pulse AI scheduler started")
    except Exception as e:
        logger.warning(f"Failed to start Pulse AI scheduler: {e}")

    # Start performance monitoring
    try:
        from core.performance_monitor import performance_monitor
        await performance_monitor.start_collection()
        logger.info("Performance monitoring started")
    except Exception as e:
        logger.warning(f"Failed to start performance monitoring: {e}")

    # Initialize push notification service
    try:
        from core.push_service import push_service
        await push_service.initialize()
        logger.info("Push notification service initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize push notification service: {e}")

    logger.info("GCN API server started successfully!")

    yield
    
    # Shutdown
    logger.info("Shutting down GCN API server...")
    try:
        from routes.push_schedule import stop_scheduler as stop_push_schedule
        stop_push_schedule()
    except Exception:
        pass
    # Stop performance monitoring
    try:
        from core.performance_monitor import performance_monitor
        await performance_monitor.stop_collection()
    except Exception as e:
        logger.warning(f"Error stopping performance monitoring: {e}")

    await distributed_ws_manager.stop()
    await cache_manager.close()
    client.close()
    logger.info("GCN API server shut down complete")

# ============== CREATE APP ==============

app = FastAPI(
    title="GCN - Global Council of Nations API",
    description="Backend API for the Global Council of Nations platform - Microservices Ready",
    version="2.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)


# ============== GLOBAL EXCEPTION HANDLER ==============
# Prevent stack traces from leaking in production
from fastapi.responses import JSONResponse

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Catch all unhandled exceptions - return safe error message"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    # In production, don't expose internal error details
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


# Create a router with the /api prefix for any remaining legacy routes
api_router = APIRouter(prefix="/api")

# ============== IMPORT MODULAR ROUTES ==============

try:
    from routes.auth import router as auth_router
    from routes.profiles import router as profiles_router
    from routes.connections import router as connections_router
    from routes.solutions import router as solutions_router
    from routes.events import router as events_router
    # War rooms merged into council rooms - legacy routes handled by council_rooms router
    # from routes.war_rooms import router as war_rooms_router
    from routes.admin import router as admin_router
    from routes.rbac import router as rbac_router
    from routes.rbac_permissions import router as rbac_permissions_router
    from routes.moderation import router as moderation_router
    from routes.feed import router as feed_router
    from routes.notifications import router as notifications_router
    from routes.notification_preferences_enhanced import router as notification_prefs_router
    from routes.push import router as push_router
    from routes.push_schedule import router as push_schedule_router, start_scheduler as start_push_scheduler, stop_scheduler as stop_push_scheduler
    from routes.gamification import router as gamification_router
    from routes.crypto import router as crypto_router
    from routes.vr_rooms import router as vr_rooms_router
    from routes.vr_rooms import set_ws_manager as set_vr_ws_manager
    from routes.health import router as health_router
    from routes.council_rooms import router as council_rooms_router
    from routes.council_rooms_ai import router as council_rooms_ai_router
    from routes.council_rooms_collaboration import router as council_rooms_collab_router
    from routes.council_rooms_meetings import router as council_rooms_meetings_router
    from routes.council_rooms_mentions import router as council_rooms_mentions_router
    from routes.council_rooms_digest import router as council_rooms_digest_router
    from routes.council_rooms_analytics import router as council_rooms_analytics_router
    from routes.council_rooms_subgroups import router as council_rooms_subgroups_router
    from routes.council_rooms_brainstorming import router as council_rooms_brainstorming_router
    from routes.council_rooms_discussions import router as council_rooms_discussions_router
    from routes.council_rooms_action_plan import router as council_rooms_action_plan_router
    from routes.analytics_events import router as analytics_events_router
    from routes.council_rooms_teams import router as council_rooms_teams_router
    from routes.digest_analytics import router as digest_analytics_router
    from routes.impact_reports import router as impact_reports_router
    from routes.api_config import router as api_config_router
    from routes.admin_analytics import router as admin_analytics_router
    from routes.experience_skills import router as experience_skills_router
    from routes.storage import router as storage_router
    from routes.compliance import router as compliance_router
    from routes.privacy import router as privacy_router
    from routes.messages import router as messages_router
    from routes.crisis import router as crisis_router
    
    # Mount health routes (with /api prefix for ingress compatibility)
    app.include_router(health_router, prefix="/api", tags=["Health & Metrics"])
    
    # Mount all modular routes
    app.include_router(auth_router, prefix="/api", tags=["Authentication"])
    app.include_router(profiles_router, prefix="/api", tags=["Profiles"])
    app.include_router(connections_router, prefix="/api", tags=["Connections"])
    app.include_router(solutions_router, prefix="/api", tags=["Solutions"])
    app.include_router(events_router, prefix="/api", tags=["Events"])
    app.include_router(council_rooms_router, prefix="/api", tags=["Council Rooms"])
    app.include_router(council_rooms_ai_router, prefix="/api", tags=["Council Rooms AI"])
    app.include_router(council_rooms_collab_router, prefix="/api", tags=["Council Rooms Collaboration"])
    app.include_router(council_rooms_meetings_router, prefix="/api", tags=["Council Rooms Meetings"])
    app.include_router(council_rooms_mentions_router, prefix="/api", tags=["Council Rooms Mentions"])
    app.include_router(council_rooms_digest_router, prefix="/api", tags=["Council Rooms Digest"])
    app.include_router(council_rooms_analytics_router, prefix="/api", tags=["Council Rooms Analytics"])
    app.include_router(council_rooms_subgroups_router, prefix="/api", tags=["Council Rooms Subgroups"])
    app.include_router(council_rooms_brainstorming_router, prefix="/api", tags=["Council Rooms Brainstorming"])
    app.include_router(council_rooms_discussions_router, prefix="/api", tags=["Council Rooms Discussions"])
    app.include_router(council_rooms_action_plan_router, prefix="/api", tags=["Council Rooms Action Plans"])
    app.include_router(council_rooms_teams_router, prefix="/api", tags=["Council Rooms Teams"])
    app.include_router(digest_analytics_router, prefix="/api", tags=["Digest Analytics"])
    app.include_router(analytics_events_router, prefix="/api", tags=["Analytics Events"])
    app.include_router(impact_reports_router, prefix="/api", tags=["Impact Reports"])
    # War rooms legacy routes now served by council_rooms router
    # app.include_router(war_rooms_router, prefix="/api", tags=["War Rooms (Legacy)"])
    app.include_router(admin_router, prefix="/api", tags=["Admin"])
    app.include_router(rbac_router, prefix="/api", tags=["RBAC"])
    app.include_router(rbac_permissions_router, prefix="/api", tags=["RBAC Permissions"])
    app.include_router(api_config_router, prefix="/api", tags=["Admin Config"])
    app.include_router(admin_analytics_router, prefix="/api", tags=["Admin Analytics"])
    app.include_router(moderation_router, prefix="/api", tags=["Moderation"])
    app.include_router(feed_router, prefix="/api", tags=["Feed"])
    app.include_router(notifications_router, prefix="/api", tags=["Notifications"])
    app.include_router(notification_prefs_router, prefix="/api", tags=["Notification Preferences"])
    app.include_router(push_router, prefix="/api", tags=["Push Notifications"])
    app.include_router(push_schedule_router, prefix="/api", tags=["Push Notifications"])
    app.include_router(gamification_router, prefix="/api", tags=["Gamification"])
    app.include_router(crypto_router, prefix="/api", tags=["Crypto & Blockchain"])
    app.include_router(vr_rooms_router, prefix="/api", tags=["VR Rooms"])
    app.include_router(experience_skills_router, prefix="/api", tags=["Experience & Skills"])
    app.include_router(storage_router, prefix="/api", tags=["Storage"])
    app.include_router(compliance_router, prefix="/api", tags=["Compliance"])
    app.include_router(privacy_router, prefix="/api", tags=["Privacy & Security"])
    app.include_router(messages_router, prefix="/api", tags=["Messages"])
    app.include_router(crisis_router, prefix="/api", tags=["Crisis Management"])

    # Import and mount Push API routes
    from routes.push_api import router as push_api_router
    app.include_router(push_api_router, prefix="/api/push", tags=["Push Notifications"])
    
    # Import and mount Offline Sync router
    from routes.offline_sync import router as offline_sync_router
    app.include_router(offline_sync_router, prefix="/api", tags=["Offline Sync"])
    
    from routes.realtime import router as realtime_router
    app.include_router(realtime_router, tags=["Real-Time"])

    from routes.sse import router as sse_router
    app.include_router(sse_router, tags=["SSE (Fallback)"])
    
    # Import and mount Geo-Blocking router
    from routes.geo_blocking import router as geo_blocking_router
    app.include_router(geo_blocking_router, prefix="/api", tags=["Geo-Blocking"])
    
    # Import and mount Pulse AI router
    from routes.pulse import router as pulse_router
    app.include_router(pulse_router, prefix="/api", tags=["Pulse AI"])

    # Import and mount Pulse AI sub-routes
    from routes.solutions_ai import router as solutions_ai_router
    from routes.feed_ai import router as feed_ai_router
    from routes.connections_ai import router as connections_ai_router
    from routes.events_ai import router as events_ai_router
    from routes.profiles_ai import router as profiles_ai_router

    app.include_router(solutions_ai_router, prefix="/api", tags=["Solutions AI"])
    app.include_router(feed_ai_router, prefix="/api", tags=["Feed AI"])
    app.include_router(connections_ai_router, prefix="/api", tags=["Connections AI"])
    app.include_router(events_ai_router, prefix="/api", tags=["Events AI"])
    app.include_router(profiles_ai_router, prefix="/api", tags=["Profile AI"])
    
    # Import and mount Search router (Global Search)
    from routes.search import router as search_router
    app.include_router(search_router, prefix="/api/v1", tags=["Search"])
    app.include_router(search_router, prefix="/api", tags=["Search"])
    app.include_router(search_router, tags=["Search"])
    
    # Set WebSocket manager reference for VR rooms
    set_vr_ws_manager(ws_manager)
    
    logger.info("All 24 modular route modules loaded successfully")
except ImportError as e:
    logger.error(f"Failed to load modular routes: {e}")
    raise

# ============== MIDDLEWARE ==============

# Import middleware
from core.middleware import RateLimitMiddleware, RequestTrackingMiddleware, SecurityHeadersMiddleware, AuthRateLimitMiddleware, IpBanMiddleware, GeoBlockingMiddleware, GlobalExceptionMiddleware, RequestSizeLimitMiddleware, CompressionMiddleware
from core.api_cache_middleware import APICacheHeadersMiddleware
from core.tracing import TracingMiddleware

# Add middleware (order matters - last added is first executed)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(APICacheHeadersMiddleware)  # API caching headers
app.add_middleware(AuthRateLimitMiddleware)
app.add_middleware(RequestTrackingMiddleware, service_name="gcn-api")
app.add_middleware(
    RateLimitMiddleware,
    max_requests=100,
    window_seconds=60,
    exclude_paths=["/health", "/metrics", "/api/docs", "/api/openapi.json"]
)
app.add_middleware(RequestSizeLimitMiddleware, max_size=10*1024*1024)  # 10MB limit
app.add_middleware(CompressionMiddleware, minimum_size=1024)  # Compress responses > 1KB
app.add_middleware(IpBanMiddleware)  # First check: runs before everything
app.add_middleware(GeoBlockingMiddleware)  # Geo-blocking check
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=[origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin],
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With", "X-CSRF-Token"],
)

# ============== ADDITIONAL ROUTES (Feed, Notifications, etc.) ==============

@api_router.get("/")
async def root():
    return {"message": "GCN - Global Council of Nations API", "version": "2.0.0"}

@api_router.get("/sectors")
async def get_sectors():
    """Get all sector definitions"""
    from core.database import SECTORS
    return {"sectors": SECTORS}

# Include any remaining routes on api_router
app.include_router(api_router)

# ============== WEBSOCKET ENDPOINTS ==============

async def verify_ws_token(token: str) -> Optional[dict]:
    """Verify JWT token for WebSocket connection"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        if not user_id:
            return None
        user = await db.users.find_one({"id": user_id})
        if not user:
            return None
        # Check if password was changed (session invalidation)
        token_pwd_changed = payload.get("pwd_changed_at")
        db_pwd_changed = user.get("password_changed_at")
        if db_pwd_changed is not None and token_pwd_changed != db_pwd_changed:
            return None  # Token invalid due to password change
        return user
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


@app.websocket("/api/ws")
async def websocket_endpoint_cookie(websocket: WebSocket):
    """Cookie-based WebSocket endpoint for real-time communication"""
    token = websocket.cookies.get("gcn_token")
    if not token:
        await websocket.close(code=4001, reason="Not authenticated")
        return
    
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
            
            elif action == "subscribe_vr_room":
                vr_room_id = data.get("room_id")
                if vr_room_id:
                    ws_manager.subscribe_vr_room(user_id, vr_room_id)
                    await websocket.send_json({"type": "subscribed", "channel": "vr_room", "id": vr_room_id})
            
            elif action == "unsubscribe_vr_room":
                vr_room_id = data.get("room_id")
                if vr_room_id:
                    ws_manager.unsubscribe_vr_room(user_id, vr_room_id)
                    await websocket.send_json({"type": "unsubscribed", "channel": "vr_room", "id": vr_room_id})
            
            elif action == "ping":
                await websocket.send_json({"type": "pong"})
            
            else:
                await websocket.send_json({"type": "error", "message": f"Unknown action: {action}"})
    
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id)
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
        ws_manager.disconnect(websocket, user_id)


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
            
            elif action == "subscribe_vr_room":
                vr_room_id = data.get("room_id")
                if vr_room_id:
                    ws_manager.subscribe_vr_room(user_id, vr_room_id)
                    await websocket.send_json({"type": "subscribed", "channel": "vr_room", "id": vr_room_id})
            
            elif action == "unsubscribe_vr_room":
                vr_room_id = data.get("room_id")
                if vr_room_id:
                    ws_manager.unsubscribe_vr_room(user_id, vr_room_id)
                    await websocket.send_json({"type": "unsubscribed", "channel": "vr_room", "id": vr_room_id})
            
            elif action == "typing_indicator":
                vr_room_id = data.get("room_id")
                is_typing = data.get("is_typing", False)
                if vr_room_id:
                    # Get user info from database
                    user_doc = await db.users.find_one({"id": user_id})
                    user_name = user_doc.get("full_name", "Someone") if user_doc else "Someone"
                    
                    # Broadcast typing indicator to room (exclude self)
                    await ws_manager.broadcast_to_vr_room(
                        vr_room_id,
                        {
                            "type": "vr_room_event",
                            "event": "typing_indicator",
                            "room_id": vr_room_id,
                            "data": {
                                "user_id": user_id,
                                "user_name": user_name,
                                "is_typing": is_typing
                            }
                        },
                        exclude_user=user_id
                    )
            
            elif action == "ping":
                await websocket.send_json({"type": "pong"})
            
            else:
                await websocket.send_json({"type": "error", "message": f"Unknown action: {action}"})
    
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id)
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
        ws_manager.disconnect(websocket, user_id)


# ============== LIFECYCLE EVENTS ==============

@app.on_event("shutdown")
async def shutdown_event():
    """Graceful shutdown handling"""
    logger.info("Initiating graceful shutdown...")

    # Close database connections
    try:
        client.close()
        logger.info("MongoDB connection closed")
    except Exception as e:
        logger.error(f"Error closing MongoDB connection: {e}")

    # Close cache connections
    try:
        await cache_manager.close()
        logger.info("Cache connections closed")
    except Exception as e:
        logger.error(f"Error closing cache connections: {e}")

    # Stop WebSocket manager
    try:
        await distributed_ws_manager.stop()
        logger.info("WebSocket manager stopped")
    except Exception as e:
        logger.error(f"Error stopping WebSocket manager: {e}")

    # Stop background tasks gracefully
    logger.info("Graceful shutdown completed")

# ============== SERVER STARTUP ==============
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info",
        access_log=True
    )
