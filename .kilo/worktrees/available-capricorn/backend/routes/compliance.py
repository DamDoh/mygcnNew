"""
Compliance Routes for GCN Backend
Handles Terms of Service, Privacy Policy, Cookie Policy, Acceptable Use Policy, and user consent tracking
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from datetime import datetime, timezone, timedelta
from typing import Optional, List
import uuid
import json

from core.database import db
from core.auth import get_current_user
from models.compliance import (
    ComplianceDocumentCreate, ComplianceDocumentUpdate, ComplianceDocumentResponse,
    ComplianceDocumentListResponse, UserConsentCreate, UserConsentResponse,
    UserConsentListResponse, PolicyAcceptanceRequest, PendingPolicyResponse,
    PolicyAcceptanceResponse, FooterLinkCreate, FooterLinkUpdate, FooterLinkResponse,
    ComplianceBadgeCreate, ComplianceBadgeUpdate, ComplianceBadgeResponse,
    ComplianceExportRequest, ComplianceExportResponse, ComplianceCheckResponse,
    ComplianceNotificationRequest, ComplianceNotificationResponse,
    ComplianceAuditLog, ComplianceAuditLogResponse
)

router = APIRouter(prefix="/compliance", tags=["Compliance"])


# Helper function to generate unique ID
def generate_id():
    return str(uuid.uuid4())


# Helper function to verify admin access (stricter enforcement)
async def verify_admin(user: dict, require_super_admin: bool = False):
    """Check if user has admin privileges. require_super_admin ensures only is_admin=True can proceed"""
    user_doc = await db.users.find_one({"id": user["id"]}, {"is_admin": 1, "email": 1, "name": 1})
    if user_doc and user_doc.get("is_admin"):
        return True
    # Remove trust_score bypass for compliance admin operations
    return False


# Helper function to get user IP address
async def get_client_ip(request: Request) -> str:
    """Extract client IP from request"""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


# Helper function for audit logging
async def log_compliance_action(
    db,
    document_id: str,
    document_type: str,
    action: str,
    user: dict,
    request: Request,
    changes: dict = None
):
    """Log compliance document actions for audit trail"""
    now = datetime.now(timezone.utc).isoformat()
    
    # Get user details
    user_doc = await db.users.find_one({"id": user["id"]}, {"email": 1, "name": 1})
    user_name = user_doc.get("name", user_doc.get("email", "Unknown")) if user_doc else "Unknown"
    
    audit_entry = {
        "id": generate_id(),
        "document_id": document_id,
        "document_type": document_type,
        "action": action,  # 'created', 'updated', 'published', 'archived', 'deleted'
        "user_id": user["id"],
        "user_name": user_name,
        "changes": changes,
        "ip_address": await get_client_ip(request),
        "user_agent": request.headers.get("User-Agent", "Unknown"),
        "timestamp": now
    }
    
    await db.compliance_audit_logs.insert_one(audit_entry)
    return audit_entry


# ============== COMPLIANCE DOCUMENTS ==============

@router.post("/documents", response_model=ComplianceDocumentResponse)
async def create_compliance_document(
    doc_data: ComplianceDocumentCreate,
    request: Request,
    user: dict = Depends(get_current_user)
):
    """Create a new compliance document (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    now = datetime.now(timezone.utc).isoformat()
    document_id = generate_id()
    
    # Check if document type + region already exists, deactivate old one
    query = {"document_type": doc_data.document_type}
    if doc_data.region:
        query["region"] = doc_data.region
    
    existing = await db.compliance_documents.find_one(query)
    if existing and doc_data.is_active:
        await db.compliance_documents.update_one(
            {"_id": existing["_id"]},
            {"$set": {"is_active": False, "updated_at": now}}
        )
    
    document = {
        "id": document_id,
        "title": doc_data.title,
        "document_type": doc_data.document_type,
        "content": doc_data.content,
        "version": doc_data.version,
        "region": doc_data.region,
        "effective_date": doc_data.effective_date,
        "is_active": doc_data.is_active,
        "requires_acceptance": doc_data.requires_acceptance,
        "notify_users": doc_data.notify_users,
        "notification_channels": doc_data.notification_channels,
        "advance_notice_days": doc_data.advance_notice_days,
        "changelog": doc_data.changelog,
        "created_at": now,
        "updated_at": now,
        "created_by": user["id"]
    }
    
    await db.compliance_documents.insert_one(document)
    
    return ComplianceDocumentResponse(**document)


@router.put("/documents/{document_id}", response_model=ComplianceDocumentResponse)
async def update_compliance_document(
    document_id: str,
    doc_data: ComplianceDocumentUpdate,
    request: Request,
    user: dict = Depends(get_current_user)
):
    """Update an existing compliance document (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    document = await db.compliance_documents.find_one({"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Store version history if content changed
    if doc_data.content and doc_data.content != document.get("content"):
        version_history = document.get("version_history", [])
        version_history.append({
            "version": document.get("version"),
            "content": document.get("content"),
            "created_at": document.get("created_at"),
            "created_by": document.get("created_by"),
            "changelog": document.get("changelog")
        })
        doc_data_dict = doc_data.model_dump(exclude_unset=True)
        doc_data_dict["version_history"] = version_history
    else:
        doc_data_dict = doc_data.model_dump(exclude_unset=True)
    
    doc_data_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.compliance_documents.update_one(
        {"id": document_id},
        {"$set": doc_data_dict}
    )
    
    updated = await db.compliance_documents.find_one({"id": document_id})
    return ComplianceDocumentResponse(**updated)


@router.delete("/documents/{document_id}")
async def delete_compliance_document(
    document_id: str,
    user: dict = Depends(get_current_user)
):
    """Delete a compliance document (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.compliance_documents.delete_one({"id": document_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {"success": True, "message": "Document deleted"}


@router.get("/documents", response_model=ComplianceDocumentListResponse)
async def list_compliance_documents(
    document_type: Optional[str] = None,
    region: Optional[str] = None,
    is_active: Optional[bool] = None,
    user: dict = Depends(get_current_user)
):
    """List all compliance documents (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    query = {}
    if document_type:
        query["document_type"] = document_type
    if region:
        query["region"] = region
    if is_active is not None:
        query["is_active"] = is_active
    
    documents = await db.compliance_documents.find(query).sort("created_at", -1).to_list(None)
    return ComplianceDocumentListResponse(
        documents=[ComplianceDocumentResponse(**doc) for doc in documents],
        total=len(documents)
    )


@router.get("/documents/{document_id}", response_model=ComplianceDocumentResponse)
async def get_compliance_document(
    document_id: str,
    user: dict = Depends(get_current_user)
):
    """Get a specific compliance document"""
    document = await db.compliance_documents.find_one({"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return ComplianceDocumentResponse(**document)


@router.get("/documents/{document_id}/versions")
async def get_document_version_history(
    document_id: str,
    user: dict = Depends(get_current_user)
):
    """Get version history for a compliance document"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    document = await db.compliance_documents.find_one({"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return document.get("version_history", [])


# ============== PUBLIC DOCUMENT ENDPOINTS ==============

@router.get("/public/{document_type}")
async def get_public_document(
    document_type: str,
    region: Optional[str] = None
):
    """Get active compliance document for public access (with geo-detection support)"""
    query = {"document_type": document_type, "is_active": True}
    
    if region:
        # Try specific region first, then fall back to global
        doc = await db.compliance_documents.find_one({**query, "region": region})
        if not doc:
            doc = await db.compliance_documents.find_one({**query, "region": None})
    else:
        doc = await db.compliance_documents.find_one({**query, "region": None})
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {
        "id": doc["id"],
        "title": doc["title"],
        "document_type": doc["document_type"],
        "content": doc["content"],
        "version": doc["version"],
        "region": doc.get("region"),
        "effective_date": doc.get("effective_date"),
        "updated_at": doc["updated_at"]
    }


# ============== USER CONSENT ==============

@router.post("/accept", response_model=PolicyAcceptanceResponse)
async def accept_policy(
    acceptance: PolicyAcceptanceRequest,
    request: Request,
    user: dict = Depends(get_current_user)
):
    """Accept a policy with verification data"""
    if not acceptance.accept:
        raise HTTPException(status_code=400, detail="Must accept to proceed")
    
    document = await db.compliance_documents.find_one({"id": acceptance.document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    now = datetime.now(timezone.utc).isoformat()
    client_ip = await get_client_ip(request)
    user_agent = request.headers.get("User-Agent")
    
    # Rate limiting: Check recent acceptances from this IP
    recent_consents = await db.user_consents.count_documents({
        "ip_address": client_ip,
        "accepted_at": {"$gte": (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()}
    })
    if recent_consents >= 5:
        raise HTTPException(status_code=429, detail="Too many acceptance requests. Please try again later.")
    
    # Verify version matches (prevent version tampering)
    if acceptance.verification_data and 'version' in acceptance.verification_data:
        if acceptance.verification_data['version'] != document['version']:
            raise HTTPException(status_code=400, detail="Document version mismatch")
    
    # Store consent record with verification data
    consent_id = generate_id()
    consent = {
        "id": consent_id,
        "user_id": user["id"],
        "document_id": document["id"],
        "document_type": document["document_type"],
        "document_title": document["title"],
        "accepted_version": document["version"],
        "accepted_at": now,
        "ip_address": client_ip,
        "user_agent": user_agent,
        # Additional verification
        "fingerprint": acceptance.verification_data.get("fingerprint") if acceptance.verification_data else None,
        "scroll_depth": acceptance.verification_data.get("scroll_depth") if acceptance.verification_data else None,
        "time_on_page": acceptance.verification_data.get("time_on_page") if acceptance.verification_data else None,
        "mouse_movements": acceptance.verification_data.get("mouse_movements") if acceptance.verification_data else None,
        "window_focused": acceptance.verification_data.get("window_focused") if acceptance.verification_data else None,
        "consent_given": acceptance.verification_data.get("consent_given") if acceptance.verification_data else False,
        "consent_timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    await db.user_consents.insert_one(consent)
    
    # Update user's accepted policies
    await db.users.update_one(
        {"id": user["id"]},
        {"$push": {"accepted_policies": document["id"]}}
    )
    
    return PolicyAcceptanceResponse(
        success=True,
        message=f"You have accepted {document['title']} v{document['version']}",
        accepted_at=now
    )


@router.get("/consents", response_model=UserConsentListResponse)
async def list_user_consents(
    user: dict = Depends(get_current_user)
):
    """List all consent records for the current user"""
    consents = await db.user_consents.find({"user_id": user["id"]}).sort("accepted_at", -1).to_list(None)
    return UserConsentListResponse(
        consents=[UserConsentResponse(**c) for c in consents],
        total=len(consents)
    )


@router.get("/consents/{consent_id}", response_model=UserConsentResponse)
async def get_consent(
    consent_id: str,
    user: dict = Depends(get_current_user)
):
    """Get a specific consent record"""
    consent = await db.user_consents.find_one({"id": consent_id, "user_id": user["id"]})
    if not consent:
        raise HTTPException(status_code=404, detail="Consent not found")
    
    return UserConsentResponse(**consent)


# ============== PENDING POLICIES ==============

@router.get("/pending", response_model=List[PendingPolicyResponse])
async def get_pending_policies(
    request: Request,
    user: dict = Depends(get_current_user)
):
    """Get all pending policies that need acceptance"""
    # Get user's accepted versions
    user_doc = await db.users.find_one({"id": user["id"]}, {"accepted_policies": 1, "country": 1})
    accepted_policies = user_doc.get("accepted_policies", []) if user_doc else []
    user_region = user_doc.get("country") if user_doc else None
    
    # Get all active documents that require acceptance
    pending = []
    doc_types = ["terms_of_service", "privacy_policy", "cookie_policy", "acceptable_use"]
    
    for doc_type in doc_types:
        # Get the appropriate document for user's region
        query = {"document_type": doc_type, "is_active": True}
        if user_region:
            doc = await db.compliance_documents.find_one({**query, "region": user_region})
            if not doc:
                doc = await db.compliance_documents.find_one({**query, "region": None})
        else:
            doc = await db.compliance_documents.find_one({**query, "region": None})
        
        if doc and doc.get("requires_acceptance"):
            # Check if user has accepted this version
            consent = await db.user_consents.find_one({
                "user_id": user["id"],
                "document_id": doc["id"]
            })
            
            if not consent:
                pending.append(PendingPolicyResponse(
                    document_id=doc["id"],
                    title=doc["title"],
                    document_type=doc["document_type"],
                    version=doc["version"],
                    effective_date=doc.get("effective_date", ""),
                    changelog=doc.get("changelog"),
                    created_at=doc["created_at"]
                ))
    
    return pending


@router.get("/check", response_model=ComplianceCheckResponse)
async def check_compliance_status(
    request: Request,
    user: dict = Depends(get_current_user)
):
    """Check user's overall compliance status"""
    # Get pending policies
    pending_query = request
    # This is a workaround since we can't pass the full request
    pending_response = await get_pending_policies(request, user)
    
    # Get accepted consents
    consents = await db.user_consents.find({"user_id": user["id"]}).sort("accepted_at", -1).to_list(None)
    
    is_compliant = len(pending_response) == 0
    
    return ComplianceCheckResponse(
        user_id=user["id"],
        is_compliant=is_compliant,
        pending_policies=pending_response,
        accepted_policies=[UserConsentResponse(**c) for c in consents],
        last_checked=datetime.now(timezone.utc).isoformat()
    )


# ============== FOOTER LINKS (ADMIN) ==============

@router.post("/footer-links", response_model=FooterLinkResponse)
async def create_footer_link(
    link_data: FooterLinkCreate,
    user: dict = Depends(get_current_user)
):
    """Create a footer link (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    now = datetime.now(timezone.utc).isoformat()
    link_id = generate_id()
    
    link = {
        "id": link_id,
        "title": link_data.title,
        "url": link_data.url,
        "order": link_data.order,
        "is_visible": link_data.is_visible,
        "region": link_data.region,
        "created_at": now,
        "updated_at": now
    }
    
    await db.footer_links.insert_one(link)
    return FooterLinkResponse(**link)


@router.put("/footer-links/{link_id}", response_model=FooterLinkResponse)
async def update_footer_link(
    link_id: str,
    link_data: FooterLinkUpdate,
    user: dict = Depends(get_current_user)
):
    """Update a footer link (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    update_data = link_data.model_dump(exclude_unset=True)
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.footer_links.update_one({"id": link_id}, {"$set": update_data})
    
    link = await db.footer_links.find_one({"id": link_id})
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    
    return FooterLinkResponse(**link)


@router.delete("/footer-links/{link_id}")
async def delete_footer_link(
    link_id: str,
    user: dict = Depends(get_current_user)
):
    """Delete a footer link (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.footer_links.delete_one({"id": link_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Link not found")
    
    return {"success": True}


@router.get("/footer-links")
async def get_footer_links(region: Optional[str] = None):
    """Get all visible footer links"""
    query = {"is_visible": True}
    if region:
        query["$or"] = [{"region": region}, {"region": None}]
    
    links = await db.footer_links.find(query).sort("order", 1).to_list(None)
    return {"links": [FooterLinkResponse(**link) for link in links]}


# ============== COMPLIANCE BADGES (ADMIN) ==============

@router.post("/badges", response_model=ComplianceBadgeResponse)
async def create_compliance_badge(
    badge_data: ComplianceBadgeCreate,
    user: dict = Depends(get_current_user)
):
    """Create a compliance badge (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    now = datetime.now(timezone.utc).isoformat()
    badge_id = generate_id()
    
    badge = {
        "id": badge_id,
        "name": badge_data.name,
        "description": badge_data.description,
        "image_url": badge_data.image_url,
        "order": badge_data.order,
        "is_visible": badge_data.is_visible,
        "region": badge_data.region,
        "created_at": now,
        "updated_at": now
    }
    
    await db.compliance_badges.insert_one(badge)
    return ComplianceBadgeResponse(**badge)


@router.put("/badges/{badge_id}", response_model=ComplianceBadgeResponse)
async def update_compliance_badge(
    badge_id: str,
    badge_data: ComplianceBadgeUpdate,
    user: dict = Depends(get_current_user)
):
    """Update a compliance badge (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    update_data = badge_data.model_dump(exclude_unset=True)
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.compliance_badges.update_one({"id": badge_id}, {"$set": update_data})
    
    badge = await db.compliance_badges.find_one({"id": badge_id})
    if not badge:
        raise HTTPException(status_code=404, detail="Badge not found")
    
    return ComplianceBadgeResponse(**badge)


@router.delete("/badges/{badge_id}")
async def delete_compliance_badge(
    badge_id: str,
    user: dict = Depends(get_current_user)
):
    """Delete a compliance badge (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.compliance_badges.delete_one({"id": badge_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Badge not found")
    
    return {"success": True}


@router.get("/badges")
async def get_compliance_badges(region: Optional[str] = None):
    """Get all visible compliance badges"""
    query = {"is_visible": True}
    if region:
        query["$or"] = [{"region": region}, {"region": None}]
    
    badges = await db.compliance_badges.find(query).sort("order", 1).to_list(None)
    return {"badges": [ComplianceBadgeResponse(**badge) for badge in badges]}


# ============== EXPORT COMPLIANCE DATA ==============

@router.post("/export", response_model=ComplianceExportResponse)
async def export_compliance_data(
    export_request: ComplianceExportRequest,
    user: dict = Depends(get_current_user)
):
    """Export compliance data (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    export_id = generate_id()
    now = datetime.now(timezone.utc).isoformat()
    
    # Build query based on export type
    if export_request.export_type == "all_consents":
        query = {}
        if export_request.start_date:
            query["accepted_at"] = {"$gte": export_request.start_date}
        if export_request.end_date:
            if "accepted_at" in query:
                query["accepted_at"]["$lte"] = export_request.end_date
            else:
                query["accepted_at"] = {"$lte": export_request.end_date}
        records = await db.user_consents.find(query).to_list(None)
    elif export_request.export_type == "document_consents":
        if not export_request.document_id:
            raise HTTPException(status_code=400, detail="document_id required")
        records = await db.user_consents.find({
            "document_id": export_request.document_id
        }).to_list(None)
    elif export_request.export_type == "user_consents":
        if not export_request.user_id:
            raise HTTPException(status_code=400, detail="user_id required")
        records = await db.user_consents.find({
            "user_id": export_request.user_id
        }).to_list(None)
    else:
        records = []
    
    # Store export data (in production, would store to S3 or similar)
    export_data = {
        "id": export_id,
        "export_type": export_request.export_type,
        "format": export_request.format,
        "record_count": len(records),
        "records": records,
        "generated_at": now,
        "generated_by": user["id"]
    }
    
    await db.compliance_exports.insert_one(export_data)
    
    return ComplianceExportResponse(
        export_id=export_id,
        download_url=f"/api/compliance/download/{export_id}",
        format=export_request.format,
        record_count=len(records),
        generated_at=now
    )


@router.get("/download/{export_id}")
async def download_export(
    export_id: str,
    user: dict = Depends(get_current_user)
):
    """Download exported compliance data"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    export_doc = await db.compliance_exports.find_one({"id": export_id})
    if not export_doc:
        raise HTTPException(status_code=404, detail="Export not found")
    
    return {
        "export_type": export_doc["export_type"],
        "format": export_doc["format"],
        "record_count": export_doc["record_count"],
        "records": export_doc.get("records", []),
        "generated_at": export_doc["generated_at"]
    }


# ============== NOTIFICATIONS ==============

@router.post("/notify", response_model=ComplianceNotificationResponse)
async def send_compliance_notification(
    notif_request: ComplianceNotificationRequest,
    user: dict = Depends(get_current_user)
):
    """Send compliance notifications to users (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    document = await db.compliance_documents.find_one({"id": notif_request.document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Get users who haven't accepted this version
    query = {}
    if notif_request.target_users == "pending":
        accepted_users = await db.user_consents.distinct("user_id", {"document_id": notif_request.document_id})
        query["id"] = {"$nin": accepted_users}
    
    users = await db.users.find(query).to_list(None)
    
    sent_count = 0
    failed_count = 0
    
    for u in users:
        # Create notification record
        notif_id = generate_id()
        notification = {
            "id": notif_id,
            "user_id": u["id"],
            "type": "compliance_update",
            "document_id": document["id"],
            "document_type": document["document_type"],
            "title": f"{document['title']} Updated",
            "message": notif_request.message or f"Please review and accept the updated {document['title']}",
            "channels": notif_request.channels,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "pending"
        }
        
        await db.notifications.insert_one(notification)
        sent_count += 1
    
    return ComplianceNotificationResponse(
        notification_id=generate_id(),
        sent_count=sent_count,
        failed_count=failed_count,
        status="completed"
    )


# ============== SCHEDULE POLICY UPDATE ==============

@router.post("/schedule")
async def schedule_policy_update(
    document_id: str,
    effective_date: str,
    advance_notice_days: int = 7,
    user: dict = Depends(get_current_user)
):
    """Schedule a policy update to go into effect at a future date"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    document = await db.compliance_documents.find_one({"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Update document with scheduled effective date
    await db.compliance_documents.update_one(
        {"id": document_id},
        {"$set": {
            "effective_date": effective_date,
            "advance_notice_days": advance_notice_days,
            "scheduled": True,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"success": True, "message": f"Policy update scheduled for {effective_date}"}


@router.get("/scheduled")
async def get_scheduled_updates(
    user: dict = Depends(get_current_user)
):
    """Get all scheduled policy updates"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    docs = await db.compliance_documents.find({
        "effective_date": {"$exists": True},
        "is_active": False
    }).to_list(None)
    
    return {"scheduled": docs}


# ============== SEED DEFAULT DOCUMENTS ==============

async def seed_default_compliance_documents():
    """Seed default compliance documents"""
    now = datetime.now(timezone.utc).isoformat()
    
    default_documents = [
        {
            "id": generate_id(),
            "title": "Terms of Service",
            "document_type": "terms_of_service",
            "content": "<h1>Terms of Service</h1><p>Welcome to Global Council of Nations...</p>",
            "version": "1.0.0",
            "region": None,
            "effective_date": now,
            "is_active": True,
            "requires_acceptance": True,
            "notify_users": False,
            "notification_channels": ["email", "in_app"],
            "advance_notice_days": 7,
            "changelog": "Initial version",
            "created_at": now,
            "updated_at": now,
            "created_by": "system"
        },
        {
            "id": generate_id(),
            "title": "Privacy Policy",
            "document_type": "privacy_policy",
            "content": "<h1>Privacy Policy</h1><p>Your privacy is important to us...</p>",
            "version": "1.0.0",
            "region": None,
            "effective_date": now,
            "is_active": True,
            "requires_acceptance": True,
            "notify_users": False,
            "notification_channels": ["email", "in_app"],
            "advance_notice_days": 7,
            "changelog": "Initial version",
            "created_at": now,
            "updated_at": now,
            "created_by": "system"
        },
        {
            "id": generate_id(),
            "title": "Cookie Policy",
            "document_type": "cookie_policy",
            "content": "<h1>Cookie Policy</h1><p>We use cookies to enhance your experience...</p>",
            "version": "1.0.0",
            "region": None,
            "effective_date": now,
            "is_active": True,
            "requires_acceptance": True,
            "notify_users": False,
            "notification_channels": ["email", "in_app"],
            "advance_notice_days": 7,
            "changelog": "Initial version",
            "created_at": now,
            "updated_at": now,
            "created_by": "system"
        },
        {
            "id": generate_id(),
            "title": "Acceptable Use Policy",
            "document_type": "acceptable_use",
            "content": "<h1>Acceptable Use Policy</h1><p>Guidelines for using our platform...</p>",
            "version": "1.0.0",
            "region": None,
            "effective_date": now,
            "is_active": True,
            "requires_acceptance": True,
            "notify_users": False,
            "notification_channels": ["email", "in_app"],
            "advance_notice_days": 7,
            "changelog": "Initial version",
            "created_at": now,
            "updated_at": now,
            "created_by": "system"
        }
    ]
    
    for doc in default_documents:
        existing = await db.compliance_documents.find_one({"document_type": doc["document_type"], "region": None})
        if not existing:
            await db.compliance_documents.insert_one(doc)
    
    print("Default compliance documents seeded")


# ============== AUDIT LOG ENDPOINTS ==============

@router.get("/audit-logs", response_model=ComplianceAuditLogResponse)
async def get_audit_logs(
    document_id: Optional[str] = None,
    action: Optional[str] = None,
    user_id: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
    user: dict = Depends(get_current_user)
):
    """Get audit log entries for compliance documents (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    query = {}
    if document_id:
        query["document_id"] = document_id
    if action:
        query["action"] = action
    if user_id:
        query["user_id"] = user_id
    
    skip = (page - 1) * page_size
    logs = await db.compliance_audit_logs.find(query).sort("timestamp", -1).skip(skip).limit(page_size).to_list(None)
    total = await db.compliance_audit_logs.count_documents(query)
    
    return ComplianceAuditLogResponse(
        logs=[ComplianceAuditLog(**log) for log in logs],
        total=total,
        page=page,
        page_size=page_size
    )


@router.post("/publish/{document_id}")
async def publish_document(
    document_id: str,
    request: Request,
    user: dict = Depends(get_current_user)
):
    """Publish a draft compliance document (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    document = await db.compliance_documents.find_one({"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if document.get("is_active"):
        raise HTTPException(status_code=400, detail="Document is already published")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Deactivate any existing active document of the same type
    await db.compliance_documents.update_many(
        {"document_type": document["document_type"], "is_active": True},
        {"$set": {"is_active": False, "updated_at": now}}
    )
    
    # Publish the new document
    await db.compliance_documents.update_one(
        {"id": document_id},
        {"$set": {
            "is_active": True,
            "published_at": now,
            "published_by": user["id"],
            "updated_at": now
        }}
    )
    
    # Log the action
    await log_compliance_action(
        db, document_id, document["document_type"], "published", user, request
    )
    
    return {"success": True, "message": f"{document['title']} has been published"}


@router.post("/archive/{document_id}")
async def archive_document(
    document_id: str,
    request: Request,
    user: dict = Depends(get_current_user)
):
    """Archive an active compliance document (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    document = await db.compliance_documents.find_one({"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Archive the document
    await db.compliance_documents.update_one(
        {"id": document_id},
        {"$set": {
            "is_active": False,
            "archived_at": now,
            "archived_by": user["id"],
            "updated_at": now
        }}
    )
    
    # Log the action
    await log_compliance_action(
        db, document_id, document["document_type"], "archived", user, request
    )
    
    return {"success": True, "message": f"{document['title']} has been archived"}


@router.get("/preview/{document_id}")
async def preview_document(
    document_id: str,
    user: dict = Depends(get_current_user)
):
    """Preview a document before publishing (admin only)"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    document = await db.compliance_documents.find_one({"id": document_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Include version history in preview
    return {
        "id": document["id"],
        "title": document["title"],
        "document_type": document["document_type"],
        "content": document["content"],
        "version": document["version"],
        "is_active": document["is_active"],
        "effective_date": document.get("effective_date"),
        "changelog": document.get("changelog"),
        "version_history": document.get("version_history", []),
        "created_at": document["created_at"],
        "updated_at": document["updated_at"]
    }