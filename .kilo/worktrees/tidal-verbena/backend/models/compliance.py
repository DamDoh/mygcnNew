"""
Pydantic models for GCN Backend API - Compliance Module
"""
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import List, Optional
from datetime import datetime
import re


# ============== COMPLIANCE DOCUMENT MODELS ==============

class ComplianceDocumentCreate(BaseModel):
    """Model for creating a compliance document"""
    title: str = Field(..., min_length=1, max_length=200)
    document_type: str = Field(..., pattern=r'^(terms_of_service|privacy_policy|cookie_policy|acceptable_use|custom)$')
    content: str = Field(..., min_length=10)  # Rich HTML content
    version: str = Field(..., pattern=r'^\d+\.\d+\.\d+$')
    region: Optional[str] = Field(None, max_length=10)  # Country code for regional variants
    effective_date: Optional[str] = None  # ISO date for when policy goes into effect
    is_active: bool = False  # Default to draft, admin must publish
    requires_acceptance: bool = True
    notify_users: bool = True
    notification_channels: List[str] = Field(default_factory=lambda: ["email", "in_app"])
    advance_notice_days: int = Field(default=30, ge=1, le=90)
    changelog: Optional[str] = Field(None, max_length=2000)
    
    @field_validator('content')
    @classmethod
    def validate_html_content(cls, v: str) -> str:
        """Validate and sanitize HTML content for XSS prevention"""
        # Remove potentially dangerous tags
        dangerous_patterns = [
            r'<script[^>]*>.*?</script>',
            r'<iframe[^>]*>.*?</iframe>',
            r'javascript:',
            r'on\w+\s*=',
        ]
        for pattern in dangerous_patterns:
            v = re.sub(pattern, '', v, flags=re.IGNORECASE | re.DOTALL)
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "title": "Privacy Policy",
                "document_type": "privacy_policy",
                "content": "<h2>1. Introduction</h2><p>...</p>",
                "version": "3.0.0",
                "is_active": False,
                "changelog": "Added CCPA compliance section"
            }
        }


class ComplianceDocumentUpdate(BaseModel):
    """Model for updating a compliance document"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content: Optional[str] = Field(None, min_length=10)
    version: Optional[str] = Field(None, pattern=r'^\d+\.\d+\.\d+$')
    region: Optional[str] = Field(None, max_length=10)
    effective_date: Optional[str] = None
    is_active: Optional[bool] = None
    requires_acceptance: Optional[bool] = None
    notify_users: Optional[bool] = None
    notification_channels: Optional[List[str]] = None
    advance_notice_days: Optional[int] = Field(None, ge=1, le=90)
    changelog: Optional[str] = Field(None, max_length=2000)
    
    @field_validator('content')
    @classmethod
    def validate_html_content(cls, v: Optional[str]) -> Optional[str]:
        """Validate and sanitize HTML content for XSS prevention"""
        if v is None:
            return v
        dangerous_patterns = [
            r'<script[^>]*>.*?</script>',
            r'<iframe[^>]*>.*?</iframe>',
            r'javascript:',
            r'on\w+\s*=',
        ]
        for pattern in dangerous_patterns:
            v = re.sub(pattern, '', v, flags=re.IGNORECASE | re.DOTALL)
        return v


class ComplianceDocumentVersion(BaseModel):
    """Model for document version history"""
    version: str
    content: str
    created_at: str
    created_by: str
    changelog: Optional[str] = None


class ComplianceDocumentResponse(BaseModel):
    """Response model for compliance document"""
    id: str
    title: str
    document_type: str
    content: str
    version: str
    region: Optional[str]
    effective_date: Optional[str]
    is_active: bool
    requires_acceptance: bool
    notify_users: bool
    notification_channels: List[str]
    advance_notice_days: int
    created_at: str
    updated_at: str
    created_by: str
    changelog: Optional[str] = None
    version_history: Optional[List[dict]] = None


class ComplianceDocumentListResponse(BaseModel):
    """Response for listing compliance documents"""
    documents: List[ComplianceDocumentResponse]
    total: int


# ============== USER CONSENT MODELS ==============

class UserConsentCreate(BaseModel):
    """Model for user accepting a compliance document"""
    document_id: str
    accepted_version: str
    ip_address: str
    user_agent: Optional[str] = None


class UserConsentResponse(BaseModel):
    """Response model for user consent record"""
    id: str
    user_id: str
    document_id: str
    document_type: str
    document_title: str
    accepted_version: str
    accepted_at: str
    ip_address: str
    user_agent: Optional[str] = None


class UserConsentListResponse(BaseModel):
    """Response for listing user consents"""
    consents: List[UserConsentResponse]
    total: int


# ============== POLICY ACCEPTANCE MODELS ==============

class PolicyAcceptanceRequest(BaseModel):
    """Request model for accepting a policy"""
    document_id: str
    accept: bool = True
    verification_data: Optional[dict] = None  # Client-side verification data


class PendingPolicyResponse(BaseModel):
    """Response model for pending policies for user"""
    document_id: str
    title: str
    document_type: str
    version: str
    effective_date: str
    previous_version: Optional[str] = None
    changelog: Optional[str] = None
    created_at: str


class PolicyAcceptanceResponse(BaseModel):
    """Response after accepting a policy"""
    success: bool
    message: str
    accepted_at: str


# ============== FOOTER LINKS MODELS ==============

class FooterLinkCreate(BaseModel):
    """Model for creating footer link"""
    title: str = Field(..., min_length=1, max_length=100)
    url: str = Field(..., pattern=r'^/|^https?://')
    order: int = 0
    is_visible: bool = True
    region: Optional[str] = Field(None, max_length=10)


class FooterLinkUpdate(BaseModel):
    """Model for updating footer link"""
    title: Optional[str] = Field(None, min_length=1, max_length=100)
    url: Optional[str] = Field(None, pattern=r'^/|^https?://')
    order: Optional[int] = None
    is_visible: Optional[bool] = None
    region: Optional[str] = Field(None, max_length=10)


class FooterLinkResponse(BaseModel):
    """Response model for footer link"""
    id: str
    title: str
    url: str
    order: int
    is_visible: bool
    region: Optional[str]
    created_at: str
    updated_at: str


# ============== COMPLIANCE BADGES MODELS ==============

class ComplianceBadgeCreate(BaseModel):
    """Model for creating compliance badge"""
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(..., max_length=500)
    image_url: str = Field(..., pattern=r'^/|^https?://')
    order: int = 0
    is_visible: bool = True
    region: Optional[str] = Field(None, max_length=10)


class ComplianceBadgeUpdate(BaseModel):
    """Model for updating compliance badge"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    image_url: Optional[str] = Field(None, pattern=r'^/|^https?://')
    order: Optional[int] = None
    is_visible: Optional[bool] = None
    region: Optional[str] = Field(None, max_length=10)


class ComplianceBadgeResponse(BaseModel):
    """Response model for compliance badge"""
    id: str
    name: str
    description: str
    image_url: str
    order: int
    is_visible: bool
    region: Optional[str]
    created_at: str
    updated_at: str


# ============== COMPLIANCE EXPORT MODELS ==============

class ComplianceExportRequest(BaseModel):
    """Request model for exporting compliance data"""
    export_type: str = Field(..., pattern=r'^(all_consents|document_consents|user_consents|audit_log)$')
    document_id: Optional[str] = None
    user_id: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    format: str = Field(default="csv", pattern=r'^(csv|json|xlsx)$')


class ComplianceExportResponse(BaseModel):
    """Response model for compliance export"""
    export_id: str
    download_url: str
    format: str
    record_count: int
    generated_at: str


# ============== NOTIFICATION MODELS ==============

class ComplianceNotificationRequest(BaseModel):
    """Request for sending compliance notifications"""
    document_id: str
    notification_type: str = Field(..., pattern=r'^(update|reminder|mandatory_review)$')
    message: Optional[str] = Field(None, max_length=1000)
    channels: List[str] = Field(default_factory=lambda: ["email", "in_app"])
    target_users: str = Field(default="all", pattern=r'^(all|pending|specific_user)$')


class ComplianceNotificationResponse(BaseModel):
    """Response for compliance notification"""
    notification_id: str
    sent_count: int
    failed_count: int
    status: str


# ============== COMPLIANCE CHECK MODELS ==============

class ComplianceCheckResponse(BaseModel):
    """Response for user compliance status"""
    user_id: str
    is_compliant: bool
    pending_policies: List[PendingPolicyResponse]
    accepted_policies: List[UserConsentResponse]
    last_checked: str


class ComplianceReminderSettings(BaseModel):
    """Settings for compliance reminders"""
    enabled: bool = True
    reminder_days: int = Field(default=30, ge=1, le=365)
    mandatory_review_days: int = Field(default=90, ge=1, le=365)
    notification_channels: List[str] = Field(default_factory=lambda: ["email", "in_app"])


# ============== AUDIT LOG MODELS ==============

class ComplianceAuditLog(BaseModel):
    """Model for audit logging compliance document changes"""
    id: str
    document_id: str
    document_type: str
    action: str  # 'created', 'updated', 'published', 'archived', 'deleted'
    user_id: str
    user_name: str
    changes: Optional[dict] = None  # JSON diff of changes
    ip_address: str
    user_agent: str
    timestamp: str


class ComplianceAuditLogResponse(BaseModel):
    """Response for audit log entries"""
    logs: List[ComplianceAuditLog]
    total: int
    page: int
    page_size: int