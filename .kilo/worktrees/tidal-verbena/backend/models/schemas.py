"""
Pydantic models for GCN Backend API
"""
from pydantic import BaseModel, Field, ConfigDict, EmailStr, validator
from typing import List, Optional


# ============== AUTH MODELS ==============

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    sector: str = Field(..., pattern=r'^[A-G]$')
    headline: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    # International address fields
    country_iso: Optional[str] = None  # ISO 2-letter code
    state_province: Optional[str] = None
    postal_code: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    # Phone number (international format)
    phone: Optional[str] = None
    phone_country_code: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str



class ChangePassword(BaseModel):
    current_password: str
    new_password: str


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
    # International address fields
    country_iso: Optional[str] = None  # ISO 2-letter code
    state_province: Optional[str] = None
    postal_code: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    # Phone number (international format)
    phone: Optional[str] = None
    phone_country_code: Optional[str] = None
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
    # Event reminder preferences
    event_reminders_enabled: bool = True  # Master toggle for event reminders
    reminder_24h_enabled: bool = True  # 24-hour advance reminder
    reminder_1h_enabled: bool = True  # 1-hour advance reminder
    reminder_email_enabled: bool = True  # Email reminders
    reminder_push_enabled: bool = True  # Push/in-app notifications
    # Internationalization preferences
    preferred_locale: Optional[str] = None  # User's preferred language (ISO code)
    timezone: Optional[str] = None  # User's preferred timezone (e.g., 'America/New_York')


class ProfileUpdate(BaseModel):
    """Profile update schema - explicitly excludes privileged fields to prevent privilege escalation
    
    Security: is_admin, trust_score, impact_points, membership_tier are NOT included.
    Only user-editable profile fields are allowed.
    """
    model_config = ConfigDict(extra='forbid')  # Reject unknown fields
    
    # User-editable fields only - PRIVILEGED fields explicitly excluded
    full_name: Optional[str] = None
    headline: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    cover_url: Optional[str] = None
    sector: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    # International address fields
    country_iso: Optional[str] = None  # ISO 2-letter code
    state_province: Optional[str] = None
    postal_code: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    # Phone number (international format)
    phone: Optional[str] = None
    phone_country_code: Optional[str] = None
    linkedin_url: Optional[str] = None
    website_url: Optional[str] = None
    organization: Optional[str] = None
    position: Optional[str] = None
    # Profile enrichment fields
    expertise: Optional[List[str]] = None
    languages: Optional[List[str]] = None
    education: Optional[str] = None
    achievements: Optional[str] = None
    # Event reminder preferences
    event_reminders_enabled: Optional[bool] = None  # Master toggle for event reminders
    reminder_24h_enabled: Optional[bool] = None  # 24-hour advance reminder
    reminder_1h_enabled: Optional[bool] = None  # 1-hour advance reminder
    reminder_email_enabled: Optional[bool] = None  # Email reminders
    reminder_push_enabled: Optional[bool] = None  # Push/in-app notifications
    # Internationalization preferences
    preferred_locale: Optional[str] = None  # User's preferred language (ISO code)
    timezone: Optional[str] = None  # User's preferred timezone (e.g., 'America/New_York')


class ReminderPreferencesUpdate(BaseModel):
    """Schema for updating event reminder preferences"""
    model_config = ConfigDict(extra='forbid')
    
    event_reminders_enabled: Optional[bool] = None  # Master toggle for event reminders
    reminder_24h_enabled: Optional[bool] = None  # 24-hour advance reminder
    reminder_1h_enabled: Optional[bool] = None  # 1-hour advance reminder
    reminder_email_enabled: Optional[bool] = None  # Email reminders
    reminder_push_enabled: Optional[bool] = None  # Push/in-app notifications
    expertise: Optional[List[str]] = None
    languages: Optional[List[str]] = None
    education: Optional[str] = None
    achievements: Optional[str] = None


# ============== SOLUTIONS MODELS ==============

class SolutionCreate(BaseModel):
    title: str
    body: str
    sector_tags: List[str]
    metric_category: str
    tags: Optional[List[str]] = []  # AI-suggested or custom tags
    # New fields for richer solution content
    image_name: Optional[str] = None  # Image file name reference
    document_name: Optional[str] = None  # PDF document name
    video_url: Optional[str] = None  # YouTube/Vimeo URL
    books: Optional[List[str]] = None  # Book/resource references


class SolutionUpdate(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None
    sector_tags: Optional[List[str]] = None
    metric_category: Optional[str] = None
    tags: Optional[List[str]] = None
    # New fields for richer solution content
    image_name: Optional[str] = None
    document_name: Optional[str] = None
    video_url: Optional[str] = None
    books: Optional[List[str]] = None


class CollaboratorInvite(BaseModel):
    user_id: str
    role: str = "contributor"


# ============== EVENTS MODELS ==============

class EventCreate(BaseModel):
    title: str
    description: str
    event_type: str = "sector_collision"  # flash_strategy, sector_collision, grand_council
    format: str = "virtual"  # virtual, physical, hybrid
    sector_requirements: List[str] = []
    metric_focus: str
    max_attendees: int = 100
    location_name: Optional[str] = None
    virtual_room_url: Optional[str] = None
    starts_at: str
    ends_at: str
    is_invitation_only: bool = False
    # Registration status - controls public registration
    # "private" = invitation only, "public" = open to all
    registration_status: str = "private"
    # Co-host acceptance tracking
    required_cohost_acceptances: int = 2  # Number of co-hosts that must accept
    cohost_acceptances_needed: int = 2  # Tracks remaining acceptances needed
    # Payment configuration - allows event hosts to use multiple payment processors
    payment_provider: Optional[str] = None  # "stripe", "paypal", "custom", "bank_transfer", "bank_qr"
    stripe_account_id: Optional[str] = None  # Stripe Connect account for payouts
    paypal_email: Optional[str] = None  # PayPal email for payouts
    custom_payment_url: Optional[str] = None  # Custom payment page URL
    custom_payment_instructions: Optional[str] = None  # Instructions for custom payments
    payout_schedule: Optional[str] = "daily"  # daily, weekly, monthly
    platform_fee_percent: float = 0.0  # Platform fee percentage (0 = no fee)
    # Bank Transfer configuration
    bank_name: Optional[str] = None  # Bank name for transfers
    bank_account_number: Optional[str] = None  # Bank account number
    bank_routing_number: Optional[str] = None  # Routing/SWIFT code
    bank_account_name: Optional[str] = None  # Account holder name
    bank_instructions: Optional[str] = None  # Additional instructions
    # Bank QR Code configuration
    bank_qr_code_url: Optional[str] = None  # URL to QR code image
    bank_qr_code_data: Optional[str] = None  # Raw QR code data (base64)
    # Co-hosts configuration - minimum 3 collaborators required for anti-fraud
    co_hosts: List[str] = []  # List of user IDs who are co-hosts
    # Schedule management
    sessions: List['EventSession'] = []  # Detailed event schedule with sessions
    agenda: List[str] = []  # High-level agenda items
    activities: List['EventActivity'] = []  # Individual activities within sessions
    timings: List['EventTiming'] = []  # Timing configurations for the event
    # Schedule publishing status
    schedule_published: bool = False  # Whether schedule is visible to attendees


class EventSession(BaseModel):
    """Individual session within an event schedule"""
    id: str
    title: str
    description: Optional[str] = None
    starts_at: str  # ISO datetime string
    ends_at: str    # ISO datetime string
    location: Optional[str] = None  # Physical room, virtual link, etc.
    speakers: List[str] = []  # User IDs of speakers
    speaker_details: Optional[List[dict]] = None  # Detailed speaker info: [{user_id, name, title, bio, photo_url, social_links}]
    session_type: str = "presentation"  # presentation, workshop, panel, breakout, networking
    is_break: bool = False  # Whether this is a break/mealtime
    color_code: Optional[str] = None  # For calendar visualization
    prerequisites: List[str] = []  # Session IDs that should be completed before this one
    max_attendees: Optional[int] = None  # Limit for this specific session
    registration_required: bool = False  # Whether attendees need to register separately for this session
    # Recurrence support
    is_recurring: bool = False  # Whether this session repeats
    recurrence_type: Optional[str] = None  # "daily", "weekly", "monthly", "custom"
    recurrence_end_date: Optional[str] = None  # ISO date string for when recurrence ends
    recurrence_count: Optional[int] = None  # Number of occurrences (alternative to end_date)
    parent_session_id: Optional[str] = None  # ID of parent recurring session (for instances)


class EventActivity(BaseModel):
    """Activity or action item within a session or standalone"""
    id: str
    title: str
    description: Optional[str] = None
    starts_at: str  # ISO datetime string
    ends_at: str    # ISO datetime string
    activity_type: str = "discussion"  # discussion, exercise, Q&A, networking, presentation
    facilitator_id: Optional[str] = None  # User ID of facilitator
    location: Optional[str] = None
    materials_needed: List[str] = []  # List of materials or resources needed
    outcome_expected: Optional[str] = None  # What should be achieved by this activity


class EventTiming(BaseModel):
    """Timing configuration for event scheduling"""
    id: str
    label: str  # e.g., "Day 1 Morning", "Opening Keynote"
    start_time: str  # ISO time string (HH:MM:SS)
    end_time: str    # ISO time string (HH:MM:SS)
    duration_minutes: int
    is_recurring: bool = False  # Whether this timing repeats daily
    recurrence_pattern: Optional[str] = None  # e.g., "daily", "weekly"
    color_code: Optional[str] = None  # For visual representation in schedules


class EventSessionTemplate(BaseModel):
    """Template for creating sessions"""
    id: str
    name: str  # Template name
    description: Optional[str] = None  # Template description
    # Session fields
    title: str
    starts_at: str  # ISO datetime string
    ends_at: str    # ISO datetime string
    location: Optional[str] = None  # Physical room, virtual link, etc.
    speakers: List[str] = []  # User IDs of speakers
    speaker_details: Optional[List[dict]] = None  # Detailed speaker info: [{user_id, name, title, bio, photo_url, social_links}]
    session_type: str = "presentation"  # presentation, workshop, panel, breakout, networking
    is_break: bool = False  # Whether this is a break/mealtime
    color_code: Optional[str] = None  # For calendar visualization
    prerequisites: List[str] = []  # Session IDs that should be completed before this one
    max_attendees: Optional[int] = None  # Limit for this specific session
    registration_required: bool = False  # Whether attendees need to register separately for this session
    # Recurrence support
    is_recurring: bool = False  # Whether this session repeats
    recurrence_type: Optional[str] = None  # "daily", "weekly", "monthly", "custom"
    recurrence_end_date: Optional[str] = None  # ISO date string for when recurrence ends
    recurrence_count: Optional[int] = None  # Number of occurrences (alternative to end_date)
    # Note: parent_session_id is not included in templates as it is set when instantiated


class EventUpdate(BaseModel):
    """Schema for updating an event - all fields optional"""
    title: Optional[str] = None
    description: Optional[str] = None
    event_type: Optional[str] = None
    format: Optional[str] = None
    sector_requirements: Optional[List[str]] = None
    metric_focus: Optional[str] = None
    max_attendees: Optional[int] = None
    location_name: Optional[str] = None
    virtual_room_url: Optional[str] = None
    starts_at: Optional[str] = None
    ends_at: Optional[str] = None
    is_invitation_only: Optional[bool] = None
    registration_status: Optional[str] = None
    required_cohost_acceptances: Optional[int] = None
    cohost_acceptances_needed: Optional[int] = None
    payment_provider: Optional[str] = None
    stripe_account_id: Optional[str] = None
    paypal_email: Optional[str] = None
    custom_payment_url: Optional[str] = None
    custom_payment_instructions: Optional[str] = None
    payout_schedule: Optional[str] = None
    platform_fee_percent: Optional[float] = None
    bank_name: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_routing_number: Optional[str] = None
    bank_account_name: Optional[str] = None
    bank_instructions: Optional[str] = None
    bank_qr_code_url: Optional[str] = None
    bank_qr_code_data: Optional[str] = None
    co_hosts: Optional[List[str]] = None
    # Schedule management fields
    agenda: Optional[List[str]] = None
    sessions: Optional[List['EventSession']] = None
    activities: Optional[List['EventActivity']] = None
    timings: Optional[List['EventTiming']] = None
    schedule_published: Optional[bool] = None


class CoHostAdd(BaseModel):
    """Schema for adding a co-host to an event"""
    user_id: Optional[str] = None  # User ID (for direct add)
    email: Optional[str] = None  # Email (for invitation)
    role: str = "co_host"  # co_host, assistant_host
    invite_message: Optional[str] = None  # Optional message for invitation


class CoHostRemove(BaseModel):
    """Schema for removing a co-host from an event"""
    user_id: str
    reason: Optional[str] = None


class CoHostUpdateRequest(BaseModel):
    """Schema for batch updating co-hosts"""
    co_hosts: List[dict]  # List of co-host objects with role


class CoHostInvite(BaseModel):
    """Schema for co-host invitation"""
    invite_id: str
    event_id: str
    email: str
    role: str = "co_host"
    invited_by: str
    status: str = "pending"  # pending, accepted, declined, expired
    invite_token: str


class CoHostRoleUpdate(BaseModel):
    """Schema for updating co-host role"""
    role: str  # co_host, assistant_host
    created_at: str
    expires_at: str


class ScheduleReorderRequest(BaseModel):
    """Schema for reordering schedule items"""
    item_type: str  # "sessions", "activities", or "timings"
    item_ids: List[str]  # Ordered list of item IDs
    parent_id: Optional[str] = None  # For activities, the session ID they belong to


class CoHostResponse(BaseModel):
    """Schema for co-host with details"""
    user_id: str
    full_name: str
    email: str
    role: str
    added_at: str
    is_verified: bool = False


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


# ============== RBAC MODELS ==============


class RoleCreate(BaseModel):
    """Schema for creating a new role"""
    role_id: str = Field(..., pattern=r"^[a-z_]+$")
    name: str = Field(..., min_length=2, max_length=100)
    description: str = Field(..., max_length=500)
    permissions: List[str]
    inherited_from: Optional[str] = None


class RoleUpdate(BaseModel):
    """Schema for updating a role"""
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    permissions: Optional[List[str]] = None
    inherited_from: Optional[str] = None


class RoleResponse(BaseModel):
    """Schema for role response"""
    role_id: str
    name: str
    description: str
    permissions: List[str]
    is_system: bool
    is_root: bool
    inherited_from: Optional[str] = None
    resolved_permissions: Optional[List[str]] = None
    created_at: str
    updated_at: str


class AdminCreate(BaseModel):
    """Schema for creating a new admin account"""
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=200)
    role_id: str
    password: Optional[str] = Field(None, min_length=12)
    languages: List[str] = Field(default_factory=list, description="Language expertise for translators (e.g., ['es', 'fr', 'de'])")


class AdminUpdate(BaseModel):
    """Schema for updating an admin account"""
    full_name: Optional[str] = Field(None, min_length=2, max_length=200)
    role_id: Optional[str] = None
    is_active: Optional[bool] = None
    languages: Optional[List[str]] = Field(None, description="Language expertise for translators (e.g., ['es', 'fr', 'de'])")


class AdminResponse(BaseModel):
    """Schema for admin account response"""
    admin_id: str
    email: str
    full_name: str
    role_id: str
    is_active: bool
    is_super_admin: bool
    created_at: str
    last_login: Optional[str] = None
    login_count: int
    languages: List[str] = Field(default_factory=list, description="Language expertise")


class AdminListResponse(BaseModel):
    """Schema for admin list response"""
    admins: List[AdminResponse]
    total: int
    page: int
    limit: int


class ActivityLogResponse(BaseModel):
    """Schema for activity log entry"""
    id: str
    admin_id: str
    action: str
    target_admin_id: Optional[str] = None
    details: dict
    ip_address: Optional[str] = None
    timestamp: str


class SessionResponse(BaseModel):
    """Schema for session response"""
    session_id: str
    admin_id: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: str
    last_activity: str
    is_active: bool


class PermissionCheckRequest(BaseModel):
    """Schema for checking multiple permissions"""
    permissions: List[str]


class PermissionCheckResponse(BaseModel):
    """Schema for permission check response"""
    granted: bool
    missing_permissions: List[str] = []


# ============== CONSENSUS MODELS ==============

class VoteCreate(BaseModel):
    solution_id: str
    vote_type: str  # AGREE, DISAGREE, ABSTAIN, AMEND
    amendment_text: Optional[str] = None


# ============== CONNECTIONS MODELS ==============

class ConnectionRequest(BaseModel):
    target_user_id: str
    message: Optional[str] = None


# ============== FEED MODELS ==============

class FeedPostCreate(BaseModel):
    content: str
    post_type: str = "text"  # text, image, video, link, poll
    images: Optional[List[str]] = []
    video_url: Optional[str] = None
    link_url: Optional[str] = None
    link_title: Optional[str] = None
    link_description: Optional[str] = None
    link_image: Optional[str] = None
    visibility: str = "public"  # public, connections, private
    # Poll fields
    poll_question: Optional[str] = None
    poll_options: Optional[List[str]] = None
    poll_closes_at: Optional[str] = None
    poll_allow_multiple_votes: bool = False


class LikeToggle(BaseModel):
    post_id: str


class ReactionToggle(BaseModel):
    post_id: str
    reaction_type: str  # like, love, haha, wow, sad, angry


class CommentCreate(BaseModel):
    post_id: str
    content: str
    parent_comment_id: Optional[str] = None  # For nested replies


class CommentUpdate(BaseModel):
    comment_id: str
    content: str


class PollVote(BaseModel):
    post_id: str
    option_index: int


class BookmarkToggle(BaseModel):
    post_id: str


class ReportCreate(BaseModel):
    target_type: str  # post, comment
    target_id: str
    reason: str  # spam, harassment, misinformation, other
    description: Optional[str] = None


class HidePost(BaseModel):
    post_id: str


# ============== WAR ROOMS MODELS (Legacy) ==============

class WarRoomCreate(BaseModel):
    title: str
    event_id: Optional[str] = None
    solution_id: Optional[str] = None


class MilestoneCreate(BaseModel):
    room_id: str  # council room ID
    title: str
    description: str
    assigned_to: Optional[str] = None
    due_date: str


# ============== COUNCIL ROOMS MODELS ==============

class CouncilRoomCreate(BaseModel):
    title: str
    description: Optional[str] = None
    objective: Optional[str] = None
    template_id: Optional[str] = "custom"
    event_id: Optional[str] = None
    solution_id: Optional[str] = None
    visibility: str = "members_only"
    tags: List[str] = []
    room_type: str = "standard"  # standard, crisis
    urgency: Optional[str] = None  # low, medium, high, critical (for crisis rooms)


class DecisionCreate(BaseModel):
    title: str
    description: Optional[str] = None
    decision_type: str = "approval"  # approval, selection, priority
    options: List[str] = ["Approve", "Reject", "Abstain"]
    deadline: Optional[str] = None


class DecisionVoteCreate(BaseModel):
    choice: str
    comment: Optional[str] = None


class ImpactMetricUpdate(BaseModel):
    people_reached: Optional[int] = None
    funds_mobilized: Optional[float] = None
    custom_metrics: Optional[List[dict]] = None


class CustomMetricCreate(BaseModel):
    name: str
    value: float = 0
    unit: str = ""


class ChamberLinkCreate(BaseModel):
    target_room_id: str
    link_type: str = "related"  # related, parent, child, partner


# ============== FEED MODELS ==============

class FeedPostCreate(BaseModel):
    content: str
    post_type: str = "update"  # update, solution_share, event_share, achievement, poll
    images: Optional[List[str]] = []  # List of image URLs
    visibility: str = "public"  # public, connections
    category: Optional[str] = None
    # Poll fields
    poll_options: Optional[List[str]] = None
    poll_expires_at: Optional[str] = None


# ============== MODERATION MODELS ==============

class ReportCreate(BaseModel):
    content_type: str  # 'post', 'solution', 'user', 'comment'
    content_id: str
    reason: str  # 'spam', 'harassment', 'misinformation', 'inappropriate', 'other'
    description: Optional[str] = None


# ============== PRIVACY SETTINGS MODELS ==============

class PrivacySettings(BaseModel):
    """Complete privacy settings for a user"""
    # Profile Visibility
    profile_visibility: str = "public"  # public, friends_only, private
    show_email: bool = False
    show_online_status: bool = True
    show_last_active: bool = True
    show_birth_date: bool = False
    
    # Content Sharing Preferences
    allow_tagging: bool = True
    allow_sharing: bool = True
    allow_downloads: bool = False
    default_post_visibility: str = "public"  # public, connections, private
    
    # Data Collection & Tracking Controls
    allow_analytics: bool = True
    allow_personalized_ads: bool = False
    allow_data_research: bool = False
    allow_activity_tracking: bool = True
    cookie_consent: str = "necessary"  # necessary, functional, analytics, all
    
    # Two-Factor Authentication
    two_factor_enabled: bool = False
    two_factor_method: Optional[str] = None  # authenticator, sms, email
    backup_codes_generated: bool = False
    
    # Login Notifications
    login_alerts_enabled: bool = True
    login_alert_email: bool = True
    login_alert_sms: bool = False
    trusted_devices: List[str] = []  # List of device IDs
    
    # Location Sharing
    location_sharing_enabled: bool = False
    share_exact_location: bool = False
    location_visibility: str = "none"  # none, public, friends, private
    
    # Story & Activity Controls
    stories_enabled: bool = True
    story_visibility: str = "connections"  # public, connections, private
    show_activity_status: bool = True
    show_read_receipts: bool = True
    show_typing_indicator: bool = True
    
    # Third-party App Permissions
    connected_apps: List[dict] = []  # List of {app_id, name, permissions, connected_at}
    allow_oauth_login: bool = True
    allow_app_data_sharing: bool = False
    
    # Blocking & Muting
    blocked_users: List[str] = []  # List of user IDs
    muted_users: List[str] = []  # List of user IDs
    muted_channels: List[str] = []  # List of channel IDs
    
    # Privacy Preset
    privacy_preset: str = "custom"  # public, balanced, private, custom
    
    # GDPR/CCPA Compliance
    data_processing_consent: bool = False
    marketing_consent: bool = False
    third_party_consent: bool = False
    data_retention_period: str = "indefinite"  # 6months, 1year, 2years, indefinite
    last_privacy_review: Optional[str] = None
    
    # Data Export & Deletion
    data_export_requested_at: Optional[str] = None
    data_deletion_requested_at: Optional[str] = None
    
    # Privacy Preferences
    show_in_search: bool = True
    allow_indexing: bool = True
    show_social_graph: bool = True
    allow_guest_view: bool = True


class PrivacySettingsUpdate(BaseModel):
    """Schema for updating privacy settings - allows partial updates"""
    model_config = ConfigDict(extra='ignore')
    
    # Profile Visibility
    profile_visibility: Optional[str] = None
    show_email: Optional[bool] = None
    show_online_status: Optional[bool] = None
    show_last_active: Optional[bool] = None
    show_birth_date: Optional[bool] = None
    
    # Content Sharing Preferences
    allow_tagging: Optional[bool] = None
    allow_sharing: Optional[bool] = None
    allow_downloads: Optional[bool] = None
    default_post_visibility: Optional[str] = None
    
    # Data Collection & Tracking Controls
    allow_analytics: Optional[bool] = None
    allow_personalized_ads: Optional[bool] = None
    allow_data_research: Optional[bool] = None
    allow_activity_tracking: Optional[bool] = None
    cookie_consent: Optional[str] = None
    
    # Login Notifications
    login_alerts_enabled: Optional[bool] = None
    login_alert_email: Optional[bool] = None
    login_alert_sms: Optional[bool] = None
    
    # Location Sharing
    location_sharing_enabled: Optional[bool] = None
    share_exact_location: Optional[bool] = None
    location_visibility: Optional[str] = None
    
    # Story & Activity Controls
    stories_enabled: Optional[bool] = None
    story_visibility: Optional[str] = None
    show_activity_status: Optional[bool] = None
    show_read_receipts: Optional[bool] = None
    show_typing_indicator: Optional[bool] = None
    
    # Privacy Preset
    privacy_preset: Optional[str] = None
    
    # GDPR/CCPA Compliance
    data_processing_consent: Optional[bool] = None
    marketing_consent: Optional[bool] = None
    third_party_consent: Optional[bool] = None
    data_retention_period: Optional[str] = None
    
    # Privacy Preferences
    show_in_search: Optional[bool] = None
    allow_indexing: Optional[bool] = None
    show_social_graph: Optional[bool] = None
    allow_guest_view: Optional[bool] = None


class DataExportRequest(BaseModel):
    """Request for data export (GDPR/CCPA)"""
    export_format: str = "json"  # json, csv
    include_media: bool = True


class DataDeletionRequest(BaseModel):
    """Request for data deletion (GDPR Article 17 - Right to be forgotten)"""
    confirmation: bool = True
    reason: Optional[str] = None


class BlockUserRequest(BaseModel):
    """Request to block a user"""
    user_id: str


class UnblockUserRequest(BaseModel):
    """Request to unblock a user"""
    user_id: str


class MuteUserRequest(BaseModel):
    """Request to mute a user"""
    user_id: str
    duration_days: Optional[int] = 30  # 0 = indefinite


class UnmuteUserRequest(BaseModel):
    """Request to unmute a user"""
    user_id: str


class ConnectedAppConnect(BaseModel):
    """Connect a third-party app"""
    app_id: str
    permissions: List[str]


class ConnectedAppRevoke(BaseModel):
    """Revoke third-party app access"""
    app_id: str


class PrivacyPresetApply(BaseModel):
    """Apply a privacy preset"""
    preset: str  # public, balanced, private


class ScheduleBookmarkCreate(BaseModel):
    """Create a schedule bookmark"""
    session_id: Optional[str] = None
    activity_id: Optional[str] = None
    notes: Optional[str] = None  # Personal notes


class ScheduleBookmarkResponse(BaseModel):
    """Schedule bookmark response"""
    id: str
    user_id: str
    event_id: str
    session_id: Optional[str] = None
    activity_id: Optional[str] = None
    bookmarked_at: str
    notes: Optional[str] = None


class SessionTemplateCreate(BaseModel):
    """Create a session template"""
    name: str
    description: Optional[str] = None
    title: str
    starts_at: str
    ends_at: str
    location: Optional[str] = None
    speakers: List[str] = []
    speaker_details: Optional[List[dict]] = None
    session_type: str = "presentation"
    is_break: bool = False
    color_code: Optional[str] = None
    prerequisites: List[str] = []
    max_attendees: Optional[int] = None
    registration_required: bool = False
    is_recurring: bool = False
    recurrence_type: Optional[str] = None
    recurrence_end_date: Optional[str] = None
    recurrence_count: Optional[int] = None


class SessionTemplateResponse(BaseModel):
    """Session template response"""
    id: str
    name: str
    description: Optional[str] = None
    title: str
    starts_at: str
    ends_at: str
    location: Optional[str] = None
    speakers: List[str] = []
    speaker_details: Optional[List[dict]] = None
    session_type: str = "presentation"
    is_break: bool = False
    color_code: Optional[str] = None
    prerequisites: List[str] = []
    max_attendees: Optional[int] = None
    registration_required: bool = False
    is_recurring: bool = False
    recurrence_type: Optional[str] = None
    recurrence_end_date: Optional[str] = None
    recurrence_count: Optional[int] = None
    created_at: str
    updated_at: str


class SessionMaterial(BaseModel):
    """Session material/resource"""
    id: str
    title: str
    description: Optional[str] = None
    url: str
    type: str  # slide, document, video, link, other
    uploaded_by: str
    uploaded_at: str


class SessionMaterialCreate(BaseModel):
    """Create session material"""
    title: str
    description: Optional[str] = None
    url: str
    type: str  # slide, document, video, link, other


class SessionRegistration(BaseModel):
    """Session registration for capacity/waitlist"""
    id: str
    session_id: str
    user_id: str
    event_id: str
    status: str  # registered, waitlisted, cancelled
    registered_at: str
    notes: Optional[str] = None


class SessionRegistrationCreate(BaseModel):
    """Create session registration"""
    session_id: str
    notes: Optional[str] = None


class SessionStatusUpdate(BaseModel):
    """Live session status update"""
    status: str  # scheduled, on_time, delayed, cancelled, completed
    delay_minutes: Optional[int] = None
    reason: Optional[str] = None


class SessionAnalytics(BaseModel):
    """Session analytics"""
    session_id: str
    title: str
    total_registrations: int
    total_attendees: int
    waitlist_count: int
    views: int
    bookmarks: int
    average_rating: Optional[float] = None
    rating_count: int = 0


class SessionRating(BaseModel):
    """Session rating/feedback"""
    id: str
    session_id: str
    user_id: str
    rating: int  # 1-5
    feedback: Optional[str] = None
    created_at: str


class SessionRatingCreate(BaseModel):
    """Create session rating"""
    rating: int  # 1-5
    feedback: Optional[str] = None


class BulkScheduleOperation(BaseModel):
    """Bulk schedule operation"""
    operation: str  # copy, bulk_edit, mass_publish, mass_unpublish
    source_event_id: Optional[str] = None  # for copy operation
    session_ids: List[str] = []
    activity_ids: List[str] = []
    timing_ids: List[str] = []
    updates: dict = {}  # for bulk_edit operation


class ShareableLink(BaseModel):
    """Shareable link for session or schedule"""
    id: str
    event_id: str
    type: str  # session, schedule
    identifier: str  # session_id or "full"
    token: str
    created_at: str
    expires_at: Optional[str] = None
    created_by: str


# ============== MESSAGING MODELS ==============

class MessageCreate(BaseModel):
    """Schema for creating a new message"""
    recipient_id: Optional[str] = None
    group_id: Optional[str] = None
    content: str
    media_urls: Optional[List[str]] = None  # URLs of uploaded media
    parent_message_id: Optional[str] = None  # For threaded replies

    @validator('recipient_id', 'group_id')
    def check_either_recipient_or_group(cls, v, values, **kwargs):
        # This validation will be done in the service layer for flexibility
        return v


class MessageResponse(BaseModel):
    """Schema for message response"""
    id: str
    sender_id: str
    recipient_id: Optional[str] = None
    group_id: Optional[str] = None
    content: str
    media_urls: List[str] = []
    created_at: str
    delivered_at: Optional[str] = None
    read_at: Optional[str] = None
    edited_at: Optional[str] = None
    deleted_by_sender: bool = False
    deleted_by_recipient: bool = False
    reactions: List[dict] = []  # List of reaction objects
    # Enhanced fields
    parent_message_id: Optional[str] = None  # For threading/replies
    pinned: bool = False  # Whether message is pinned
    pinned_at: Optional[str] = None  # When message was pinned
    pinned_by: Optional[str] = None  # Who pinned the message
    # Delivery status for multi-device sync
    delivery_status: str = "sent"  # "sent", "delivered", "read"
    # Reply count for threading
    reply_count: int = 0


class ReactionCreate(BaseModel):
    """Schema for adding a reaction to a message"""
    message_id: str
    reaction: str  # emoji or reaction type like 'like', 'love', etc.


class ReactionResponse(BaseModel):
    """Schema for reaction response"""
    id: str
    message_id: str
    user_id: str
    reaction: str
    created_at: str


class ConversationListItem(BaseModel):
    """Schema for conversation list item"""
    user_id: str
    full_name: str
    avatar_url: Optional[str] = None
    last_message: str
    last_message_at: str
    unread_count: int = 0
    is_online: bool = False
    is_group: bool = False
    group_name: Optional[str] = None
    group_avatar: Optional[str] = None


class ConversationResponse(BaseModel):
    """Schema for conversation response with messages"""
    user_id: Optional[str] = None
    group_id: Optional[str] = None
    full_name: str
    avatar_url: Optional[str] = None
    messages: List[MessageResponse]
    has_more: bool = False
    total_count: int = 0


class MessageRead(BaseModel):
    """Schema for marking messages as read"""
    message_ids: Optional[List[str]] = None  # If empty, mark all as read
    up_to_timestamp: Optional[str] = None  # Alternative: mark all up to timestamp


# ============== GROUP MODELS ==============

class GroupCreate(BaseModel):
    """Schema for creating a new group"""
    name: str
    description: Optional[str] = None
    avatar_url: Optional[str] = None
    member_ids: List[str] = []


class GroupResponse(BaseModel):
    """Schema for group response"""
    id: str
    name: str
    description: Optional[str] = None
    avatar_url: Optional[str] = None
    created_by: str
    created_at: str
    updated_at: str
    is_active: bool
    member_count: int
    settings: dict = {}


class GroupMember(BaseModel):
    """Schema for group member"""
    id: str
    group_id: str
    user_id: str
    role: str  # admin, moderator, member
    joined_at: str
    is_active: bool
    left_at: Optional[str] = None
    last_read_at: Optional[str] = None


class GroupMemberAdd(BaseModel):
    """Schema for adding members to a group"""
    user_ids: List[str]


class GroupMemberUpdate(BaseModel):
    """Schema for updating group member role"""
    user_id: str
    role: str  # admin, moderator, member


class GroupUpdate(BaseModel):
    """Schema for updating group info"""
    name: Optional[str] = None
    description: Optional[str] = None
    avatar_url: Optional[str] = None
    settings: Optional[dict] = None


class TypingIndicator(BaseModel):
    """Schema for typing indicator"""
    group_id: str
    user_id: str
    is_typing: bool
    updated_at: str

# ============== ENHANCED MESSAGING MODELS ==============

class MessageEdit(BaseModel):
    """Schema for editing a message"""
    content: str
    media_urls: Optional[List[str]] = None


class MessageForward(BaseModel):
    """Schema for forwarding a message"""
    conversation_id: str  # User ID or Group ID to forward to
    forward_note: Optional[str] = None  # Optional note with forward


class MessageReply(BaseModel):
    """Schema for replying to a message (threading)"""
    content: str
    parent_message_id: str
    media_urls: Optional[List[str]] = None


class MessagePin(BaseModel):
    """Schema for pinning a message"""
    message_id: str
    pinned: bool = True


class ConversationMute(BaseModel):
    """Schema for muting a conversation"""
    conversation_id: str
    muted: bool = True
    mute_duration: Optional[str] = None  # e.g., "1h", "1d", "forever"


class ConversationArchive(BaseModel):
    """Schema for archiving a conversation"""
    conversation_id: str
    archived: bool = True


class DraftCreate(BaseModel):
    """Schema for saving a message draft"""
    conversation_id: str
    content: str
    media_urls: Optional[List[str]] = None


class GroupInviteLink(BaseModel):
    """Schema for generating group invite link"""
    group_id: str
    max_uses: Optional[int] = None  # None = unlimited
    expires_at: Optional[str] = None  # ISO timestamp


class GroupAvatarUpload(BaseModel):
    """Schema for group avatar upload"""
    group_id: str
    avatar_url: str


class OnlineStatusUpdate(BaseModel):
    """Schema for updating online status"""
    status: str  # "online", "offline", "away", "busy"


class UserPresence(BaseModel):
    """Schema for user presence info"""
    user_id: str
    status: str
    last_seen: str



class PushSubscription(BaseModel):
    """Schema for push notification subscription"""
    endpoint: str
    keys: dict  # p256dh, auth
    device_id: Optional[str] = None
    device_name: Optional[str] = None
    platform: Optional[str] = None  # web, ios, android

# ============== CRISIS MANAGEMENT SCHEMAS ==============

class CrisisFlagCreate(BaseModel):
    """Schema for creating a crisis flag"""
    content_type: str  # "post", "comment", "profile", "message", "event"
    content_id: str
    reason: str  # "self_harm", "suicide", "abuse", "trafficking", "other"
    severity: str  # "low", "medium", "high", "critical"
    note: Optional[str] = None


class CrisisFlagUpdate(BaseModel):
    """Schema for updating a crisis flag"""
    status: Optional[str] = None  # "reviewing", "resolved", "dismissed"
    moderator_id: Optional[str] = None
    notes: Optional[str] = None


class CrisisFlagResponse(BaseModel):
    """Schema for crisis flag response"""
    id: str
    content_type: str
    content_id: str
    flagged_by: str
    reason: str
    severity: str
    status: str
    moderator_id: Optional[str] = None
    notes: Optional[str] = None
    created_at: str
    updated_at: str
    resolved_at: Optional[str] = None


class CrisisResourceHelpline(BaseModel):
    """Schema for a crisis helpline"""
    name: str
    phone: str
    website: Optional[str] = None
    description: Optional[str] = None
    available_24_7: bool = True
    languages: List[str] = []


class CrisisResourceTextLine(BaseModel):
    """Schema for a crisis text line"""
    name: str
    number: str
    website: Optional[str] = None
    description: Optional[str] = None
    available_24_7: bool = True
    languages: List[str] = []


class CrisisResourceChatLine(BaseModel):
    """Schema for a crisis chat line"""
    name: str
    url: str
    description: Optional[str] = None
    available_24_7: bool = True
    languages: List[str] = []


class CrisisResourceCreate(BaseModel):
    """Schema for creating crisis resources"""
    country_code: str
    country_name: str
    helplines: List[CrisisResourceHelpline]
    text_lines: List[CrisisResourceTextLine] = []
    chat_lines: List[CrisisResourceChatLine] = []
    is_active: bool = True


class CrisisResourceResponse(BaseModel):
    """Schema for crisis resource response"""
    id: str
    country_code: str
    country_name: str
    helplines: List[dict]
    text_lines: List[dict] = []
    chat_lines: List[dict] = []
    is_active: bool
    created_at: str
    updated_at: str


class CrisisAuditLogCreate(BaseModel):
    """Schema for creating audit log entry"""
    crisis_flag_id: str
    action: str  # "flagged", "assigned", "escalated", "resolved", "dismissed"
    actor_id: str
    actor_type: str  # "user", "moderator", "admin"
    details: Optional[dict] = None
    ip_address: Optional[str] = None


class CrisisAuditLogResponse(BaseModel):
    """Schema for audit log response"""
    id: str
    crisis_flag_id: str
    action: str
    actor_id: str
    actor_type: str
    details: Optional[dict] = None
    timestamp: str
    ip_address: Optional[str] = None


class CrisisPlaybookStep(BaseModel):
    """Schema for a playbook step"""
    step_number: int
    action: str
    description: str
    responsible_role: str  # "moderator", "senior_moderator", "admin"
    time_limit: Optional[int] = None  # minutes
    checklist: List[str] = []


class CrisisPlaybookCreate(BaseModel):
    """Schema for creating a crisis playbook"""
    trigger_reason: str
    severity: str
    steps: List[CrisisPlaybookStep]
    resource_ids: List[str] = []
    escalation_threshold: int = 3  # Number of flags before auto-escalation
    auto_notify: List[str] = []  # Roles to notify


class CrisisPlaybookResponse(BaseModel):
    """Schema for crisis playbook response"""
    id: str
    trigger_reason: str
    severity: str
    steps: List[dict]
    resources: List[dict] = []
    escalation_threshold: int
    auto_notify: List[str]
    is_active: bool
    created_at: str
    updated_at: str


class CrisisDashboardStats(BaseModel):
    """Schema for moderator dashboard statistics"""
    pending_flags: int
    high_severity_count: int
    resolved_today: int
    avg_response_time: Optional[float] = None  # minutes
    flags_by_reason: dict
    flags_by_severity: dict


# ============== ANALYTICS EVENT MODELS ==============


class AnalyticsEventCreate(BaseModel):
    """Schema for recording an analytics event"""
    event_type: str = Field(..., description="Type of event (e.g., 'feature_usage', 'session_end', 'pwa_online', 'offline_action_queued', 'pwa_install', 'sw_state_change', 'page_view', 'click', 'form_submit', 'error', 'engagement')")
    feature: Optional[str] = Field(None, description="Feature name (for feature_usage events)")
    action: Optional[str] = Field(None, description="Action performed (e.g., 'used', 'clicked', 'viewed', 'submitted')")
    category: Optional[str] = Field(None, description="Event category (e.g., 'engagement', 'pwa', 'session', 'feature', 'navigation')")
    label: Optional[str] = Field(None, description="Event label for additional context")
    value: Optional[float] = Field(None, description="Numeric value associated with the event (e.g., duration, score)")
    metadata: Optional[dict] = Field(default_factory=dict, description="Additional event-specific data")
    session_id: Optional[str] = Field(None, description="Session identifier")
    page_url: Optional[str] = Field(None, description="URL where event occurred")
    referrer: Optional[str] = Field(None, description="Referrer URL")
    user_agent: Optional[str] = Field(None, description="User agent string")
    device_type: Optional[str] = Field(None, description="Device type (desktop, mobile, tablet)")
    browser: Optional[str] = Field(None, description="Browser name")
    os: Optional[str] = Field(None, description="Operating system")
    country: Optional[str] = Field(None, description="Country code")
    city: Optional[str] = Field(None, description="City name")
    timestamp: Optional[str] = Field(None, description="Event timestamp (ISO format, defaults to server time)")


class AnalyticsEventResponse(BaseModel):
    """Schema for analytics event response"""
    id: str
    event_type: str
    feature: Optional[str] = None
    action: Optional[str] = None
    category: Optional[str] = None
    label: Optional[str] = None
    value: Optional[float] = None
    metadata: dict
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    page_url: Optional[str] = None
    referrer: Optional[str] = None
    user_agent: Optional[str] = None
    device_type: Optional[str] = None
    browser: Optional[str] = None
    os: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    timestamp: str
    created_at: str


class AnalyticsEventBatchCreate(BaseModel):
    """Schema for batch recording analytics events"""
    events: List[AnalyticsEventCreate] = Field(..., min_items=1, max_items=100, description="List of events to record (max 100 per batch)")


class AnalyticsEventBatchResponse(BaseModel):
    """Schema for batch event response"""
    recorded: int
    failed: int
    event_ids: List[str]
    errors: Optional[List[str]] = None


class AnalyticsSummary(BaseModel):
    """Schema for analytics summary response"""
    total_events: int
    events_by_type: dict
    events_by_feature: dict
    events_by_category: dict
    unique_sessions: int
    unique_users: int
    date_range: dict
    top_features: List[dict]
    top_pages: List[dict]
    engagement_metrics: dict
