"""
Moderation Routes for GCN Backend
Handles content moderation, reports, and email logs
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional
import uuid
import asyncio

from core.database import db
from core.auth import get_current_user
from models.schemas import ReportCreate

router = APIRouter(tags=["Moderation"])


# Helper function to verify admin access
async def verify_admin(user: dict):
    """Check if user has admin privileges"""
    user_doc = await db.users.find_one({"id": user["id"]}, {"is_admin": 1})
    if user_doc and user_doc.get("is_admin"):
        return True
    if user.get("trust_score", 0) >= 500:
        return True
    return False


# ============== EMAIL NOTIFICATION HELPER ==============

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
        admins = await db.users.find({"is_admin": True}, {"_id": 0, "id": 1, "email": 1, "full_name": 1}).to_list(1000)
        
        if not admins:
            logger.warning("[EMAIL] No admin users found to notify")
            return
        
        reason_label = REASON_LABELS.get(report_doc['reason'], report_doc['reason'])
        now = datetime.now(timezone.utc).isoformat()
        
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
                "status": "logged",
                "report_id": report_doc["id"],
                "created_at": now
            }
            
            await db.email_logs.insert_one(email_log)
            
            logger.info(f"[EMAIL NOTIFICATION] To: {admin['email']}")
            logger.info(f"  Subject: {email_log['subject']}")
            logger.info(f"  Report ID: {report_doc['id']}")
            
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
        
        logger.info(f"[EMAIL] Notified {len(admins)} admin(s) about report {report_doc['id']}")
        
    except Exception as e:
        logger.error(f"[EMAIL ERROR] Failed to notify admins: {str(e)}")


# ============== REPORTS ==============

@router.post("/reports")
async def create_report(report: ReportCreate, user: dict = Depends(get_current_user)):
    """Submit a content report"""
    report_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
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
        "status": "pending",
        "created_at": now,
        "reviewed_at": None,
        "reviewed_by": None,
        "action_taken": None
    }
    
    await db.reports.insert_one(report_doc)
    
    asyncio.create_task(notify_admins_new_report(report_doc, content_preview))
    
    return {"message": "Report submitted", "report_id": report_id}


# ============== ADMIN MODERATION ==============

@router.get("/admin/moderation/queue")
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
    
    query = {}
    if status:
        query["status"] = status
    if content_type:
        query["content_type"] = content_type
    if reason:
        query["reason"] = reason
    
    total = await db.reports.count_documents(query)
    
    skip = (page - 1) * limit
    reports = await db.reports.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(None)
    
    enriched_reports = []
    for report in reports:
        enriched = {**report}
        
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


@router.get("/admin/moderation/stats")
async def get_moderation_stats(user: dict = Depends(get_current_user)):
    """Get moderation statistics"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    pending = await db.reports.count_documents({"status": "pending"})
    reviewed = await db.reports.count_documents({"status": "reviewed"})
    actioned = await db.reports.count_documents({"status": "actioned"})
    dismissed = await db.reports.count_documents({"status": "dismissed"})
    
    reason_pipeline = [
        {"$group": {"_id": "$reason", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    reason_stats = await db.reports.aggregate(reason_pipeline).to_list(None)
    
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


@router.get("/admin/email-logs")
async def get_email_logs(page: int = 1, limit: int = 20, user: dict = Depends(get_current_user)):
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


@router.put("/admin/moderation/{report_id}")
async def review_report(report_id: str, action_data: dict, user: dict = Depends(get_current_user)):
    """Review and take action on a report"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    report = await db.reports.find_one({"id": report_id})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    action = action_data.get("action")
    notes = action_data.get("notes", "")
    
    now = datetime.now(timezone.utc).isoformat()
    
    update_data = {
        "status": "actioned" if action in ["approve", "ban_user", "delete_content"] else "dismissed" if action == "dismiss" else "reviewed",
        "reviewed_at": now,
        "reviewed_by": user["id"],
        "reviewer_name": user["full_name"],
        "action_taken": action,
        "review_notes": notes
    }
    
    await db.reports.update_one({"id": report_id}, {"$set": update_data})
    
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


@router.get("/admin/moderation/{report_id}")
async def get_report_detail(report_id: str, user: dict = Depends(get_current_user)):
    """Get detailed report information"""
    is_admin = await verify_admin(user)
    if not is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    report = await db.reports.find_one({"id": report_id}, {"_id": 0})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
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
    
    reporter = await db.users.find_one({"id": report["reported_by"]}, {"_id": 0, "full_name": 1, "email": 1})
    report["reporter_details"] = reporter
    
    similar_reports = await db.reports.count_documents({
        "content_id": report["content_id"],
        "id": {"$ne": report_id}
    })
    report["similar_reports_count"] = similar_reports
    
    return report
