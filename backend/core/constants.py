"""
Constants and Enums for GCN Platform
Centralized constants to avoid magic numbers and strings
"""
from enum import Enum


# ============== User Trust Tiers ==============
class TrustTier(str, Enum):
    """Trust tier levels based on user score"""
    BRONZE = "bronze"
    SILVER = "silver" 
    GOLD = "gold"
    COUNCIL = "council"


TRUST_TIER_THRESHOLDS = {
    TrustTier.BRONZE: (0, 99),
    TrustTier.SILVER: (100, 299),
    TrustTier.GOLD: (300, 499),
    TrustTier.COUNCIL: (500, float('inf')),
}


# ============== Sectors ==============
class Sector(str, Enum):
    """GCN professional sectors"""
    ARTS = "A"
    BUSINESS = "B"
    CHURCH = "C"
    HEALTHCARE = "D"
    EDUCATION = "E"
    FAMILY = "F"
    GOVERNMENT = "G"


SECTOR_NAMES = {
    Sector.ARTS: "Arts & Entertainment",
    Sector.BUSINESS: "Business & Commerce",
    Sector.CHURCH: "Church & Spirituality",
    Sector.HEALTHCARE: "Doctors & Healthcare",
    Sector.EDUCATION: "Education & Academia",
    Sector.FAMILY: "Family & Social Services",
    Sector.GOVERNMENT: "Government & Politics",
}


# ============== Regions ==============
class Region(str, Enum):
    """Geographic regions"""
    AFRICA = "africa"
    ASIA = "asia"
    EUROPE = "europe"
    NORTH_AMERICA = "north_america"
    SOUTH_AMERICA = "south_america"
    OCEANIA = "oceania"
    MIDDLE_EAST = "middle_east"


# ============== Content Visibility ==============
class Visibility(str, Enum):
    """Post and content visibility levels"""
    PUBLIC = "public"
    CONNECTIONS = "connections"
    PRIVATE = "private"


# ============== Post Types ==============
class PostType(str, Enum):
    """Types of feed posts"""
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    POLL = "poll"
    ANNOUNCEMENT = "announcement"


# ============== Reaction Types ==============
class ReactionType(str, Enum):
    """Available reaction types"""
    LIKE = "like"
    LOVE = "love"
    LAUGH = "laugh"
    THINK = "think"
    SAD = "sad"
    CELEBRATE = "celebrate"


# ============== Event Status ==============
class EventStatus(str, Enum):
    """Event lifecycle status"""
    DRAFT = "draft"
    PUBLISHED = "published"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


# ============== Solution Status ==============
class SolutionStatus(str, Enum):
    """Solution workflow status"""
    DRAFT = "draft"
    PUBLISHED = "published"
    IN_REVIEW = "in_review"
    ACCEPTED = "accepted"
    IMPLEMENTING = "implementing"
    COMPLETED = "completed"
    ARCHIVED = "archived"


# ============== Connection Status ==============
class ConnectionStatus(str, Enum):
    """Connection request status"""
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    BLOCKED = "blocked"


# ============== Report Status ==============
class ReportStatus(str, Enum):
    """Moderation report status"""
    PENDING = "pending"
    REVIEWING = "reviewing"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


# ============== Report Reason ==============
class ReportReason(str, Enum):
    """Reasons for content reporting"""
    SPAM = "spam"
    HARASSMENT = "harassment"
    HATE_SPEECH = "hate_speech"
    VIOLENCE = "violence"
    MISINFORMATION = "misinformation"
    INAPPROPRIATE = "inappropriate"
    COPYRIGHT = "copyright"
    OTHER = "other"


# ============== VR Room Types ==============
class VRChamberType(str, Enum):
    """VR room chamber types"""
    COUNCIL = "council"
    INNOVATION_LAB = "innovation_lab"
    MEDITATION = "meditation"
    CONFERENCE = "conference"


# ============== HTTP Status Codes ==============
class HTTPStatus:
    """Common HTTP status codes"""
    OK = 200
    CREATED = 201
    ACCEPTED = 202
    NO_CONTENT = 204
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    FORBIDDEN = 403
    NOT_FOUND = 404
    CONFLICT = 409
    TOO_MANY_REQUESTS = 429
    INTERNAL_SERVER_ERROR = 500
    SERVICE_UNAVAILABLE = 503


# ============== Cache Keys ==============
class CacheKey:
    """Prefixes for cache keys"""
    USER = "user"
    FEED = "feed"
    PROFILE = "profile"
    SOLUTION = "solution"
    EVENT = "event"
    TRENDING = "trending"
    SEARCH = "search"
    RATE_LIMIT = "rate_limit"
    SESSION = "session"


# ============== Collection Names ==============
class Collection:
    """MongoDB collection names"""
    USERS = "users"
    SOLUTIONS = "solutions"
    EVENTS = "events"
    FEED_POSTS = "feed_posts"
    NOTIFICATIONS = "notifications"
    CONNECTIONS = "connections"
    COMMENTS = "comments"
    REACTIONS = "reactions"
    COUNCIL_ROOMS = "council_rooms"
    VR_ROOMS = "vr_rooms"
    WAR_ROOMS = "war_rooms"
    REPORTS = "reports"
    SESSIONS = "sessions"
    TICKETS = "tickets"
    TRUST_RECEIPTS = "trust_receipts"


# ============== Email Templates ==============
class EmailTemplate:
    """Email template identifiers"""
    WELCOME = "welcome"
    PASSWORD_RESET = "password_reset"
    EMAIL_VERIFY = "email_verify"
    EVENT_REMINDER = "event_reminder"
    EVENT_INVITE = "event_invite"
    SOLUTION_UPDATE = "solution_update"
    CONNECTION_REQUEST = "connection_request"
    DIGEST_WEEKLY = "digest_weekly"
    IMPACT_REPORT = "impact_report"
    SECURITY_ALERT = "security_alert"
