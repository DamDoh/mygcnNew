"""
Solutions API Routes - Enterprise Grade
Version: 1.0.0
Date: 2026-04-15

API v1 endpoints for GCN Solutions module.
Uses service layer for all business logic.

All responses follow consistent format:
- Success: {"success": true, "data": {...}, "meta": {...}}
- Error: {"success": false, "error": {"code": "...", "message": "..."}}
"""

from fastapi import APIRouter, HTTPException, Depends, Query, Body, Path, UploadFile, File, Form
from datetime import datetime, timezone
from typing import Optional, List
import uuid

from core.database import db, SECTORS
from core.auth import get_current_user
from core.gamification import award_points
from core.notifications import create_notification
from core.storage import put_object, get_public_url
from pydantic import BaseModel, Field, validator
from services.solution_service import solution_service
from services.voting_service import voting_service
from services.trending_service import trending_service

router = APIRouter(prefix="/v1/solutions", tags=["Solutions v1"])

# ============== REQUEST MODELS ==============

class SolutionCreateRequest(BaseModel):
    """Request model for creating a solution"""
    title: str = Field(..., min_length=10, max_length=255, description="Solution title")
    body: str = Field(..., min_length=50, max_length=10000, description="Solution body")
    sector_tags: List[str] = Field(..., min_items=1, max_items=7, description="Sector tags (A-G)")
    metric_category: str = Field(..., description="Metric category")
    tags: Optional[List[str]] = Field(default=[], description="Optional tags")
    visibility: str = Field(default="public", description="Visibility: public, hub_only, private")
    hub_id: Optional[str] = Field(default=None, description="Optional hub linkage")
    mission_id: Optional[str] = Field(default=None, description="Optional mission linkage")
    
    @validator('sector_tags')
    def validate_sectors(cls, v):
        valid_sectors = set(SECTORS.keys())
        for sector in v:
            if sector not in valid_sectors:
                raise ValueError(f"Invalid sector: {sector}")
        return v
    
    @validator('metric_category')
    def validate_metric(cls, v):
        valid_metrics = ['spiritual', 'political', 'intellectual', 'economic', 'social']
        if v not in valid_metrics:
            raise ValueError(f"Invalid metric: {v}")
        return v
    
    @validator('visibility')
    def validate_visibility(cls, v):
        if v not in ['public', 'hub_only', 'private']:
            raise ValueError("Visibility must be public, hub_only, or private")
        return v


class SolutionUpdateRequest(BaseModel):
    """Request model for updating a solution"""
    title: Optional[str] = Field(None, min_length=10, max_length=255)
    body: Optional[str] = Field(None, min_length=50, max_length=10000)
    sector_tags: Optional[List[str]] = Field(None, min_items=1, max_items=7)
    metric_category: Optional[str] = None
    tags: Optional[List[str]] = None
    visibility: Optional[str] = None
    hub_id: Optional[str] = None
    mission_id: Optional[str] = None


class VoteRequest(BaseModel):
    """Request model for voting"""
    vote_type: str = Field(..., description="Vote type: agree, disagree, abstain")
    amendment_text: Optional[str] = Field(None, description="Optional amendment proposal")
    
    @validator('vote_type')
    def validate_vote_type(cls, v):
        valid_types = ['agree', 'disagree', 'abstain']
        if v.lower() not in valid_types:
            raise ValueError(f"Vote type must be one of: {', '.join(valid_types)}")
        return v.lower()


class CommentRequest(BaseModel):
    """Request model for comments"""
    body: str = Field(..., min_length=1, max_length=2000)
    parent_id: Optional[str] = None


class StatusChangeRequest(BaseModel):
    """Request model for status changes"""
    status: str = Field(..., description="New status")
    note: Optional[str] = None
    
    @validator('status')
    def validate_status(cls, v):
        valid = ['draft', 'published', 'under_review', 'approved', 'implemented', 'archived', 'rejected']
        if v not in valid:
            raise ValueError(f"Status must be one of: {', '.join(valid)}")
        return v


# ============== HELPER FUNCTIONS ==============

def success_response(data: any = None, meta: dict = None):
    """Build consistent success response"""
    response = {"success": True}
    if data is not None:
        response["data"] = data
    if meta:
        response["meta"] = meta
    return response


def error_response(code: str, message: str, fields: dict = None):
    """Build consistent error response"""
    response = {
        "success": False,
        "error": {
            "code": code,
            "message": message
        }
    }
    if fields:
        response["error"]["fields"] = fields
    return response


# ============== SOLUTION CRUD ENDPOINTS ==============

@router.post("")
async def create_solution(
    solution: SolutionCreateRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Create a new solution.
    
    POST /api/v1/solutions
    
    Rate limit: 10 per hour per user
    """
    try:
        result = await solution_service.create_solution(
            author_id=current_user['id'],
            author_data={
                'full_name': current_user.get('full_name'),
                'sector': current_user.get('sector', 'B')
            },
            data=solution.dict()
        )
        
        # Award points
        await award_points(current_user['id'], "solution_authored", 50)
        
        return success_response(result)
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("")
async def list_solutions(
    sector: Optional[str] = Query(None, description="Filter by sector"),
    metric: Optional[str] = Query(None, description="Filter by metric category"),
    status: Optional[str] = Query("active", description="Filter by status"),
    hub_id: Optional[str] = Query(None, description="Filter by hub"),
    sort: str = Query("recent", description="Sort: recent, popular, consensus"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=50, description="Items per page"),
    current_user: Optional[dict] = Depends(get_current_user)
):
    """
    List solutions with filtering, sorting, and pagination.
    
    GET /api/v1/solutions
    """
    filters = {
        'sector': sector,
        'metric': metric,
        'status': status,
        'hub_id': hub_id
    }
    
    # Determine sort
    if sort == "popular":
        sort_field = "view_count"
    elif sort == "consensus":
        sort_field = "consensus_score"
    else:
        sort_field = "created_at"
    
    pagination = {
        'page': page,
        'limit': limit,
        'sort_field': sort_field,
        'sort_order': -1
    }
    
    solutions, total = await solution_service.list_solutions(
        filters=filters,
        pagination=pagination,
        requester_id=current_user['id'] if current_user else None
    )
    
    return success_response(
        data={"solutions": solutions},
        meta={
            "page": page,
            "per_page": limit,
            "total": total,
            "total_pages": (total + limit - 1) // limit
        }
    )


@router.get("/search")
async def search_solutions(
    q: str = Query(..., min_length=1, description="Search query"),
    sector: Optional[str] = Query(None),
    metric: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=50)
):
    """
    Full-text search solutions.
    
    GET /api/v1/solutions/search?q=...
    """
    filters = {'sector': sector, 'metric': metric}
    pagination = {'page': page, 'limit': limit}
    
    results, total = await solution_service.search_solutions(q, filters, pagination)
    
    return success_response(
        data={"solutions": results, "query": q},
        meta={
            "page": page,
            "per_page": limit,
            "total": total
        }
    )


@router.get("/trending")
async def get_trending_solutions(
    timeframe: str = Query("week", description="Timeframe: day, week, month"),
    limit: int = Query(10, ge=1, le=20),
    hub_id: Optional[str] = Query(None)
):
    """
    Get trending solutions.
    
    GET /api/v1/solutions/trending
    """
    trending = await trending_service.get_trending(
        limit=limit,
        timeframe=timeframe,
        hub_id=hub_id,
        use_cache=True
    )
    
    return success_response(
        data={"trending": trending, "timeframe": timeframe},
        meta={"count": len(trending)}
    )


@router.get("/my")
async def get_my_solutions(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=50),
    current_user: dict = Depends(get_current_user)
):
    """
    Get current user's solutions.
    
    GET /api/v1/solutions/my
    """
    filters = {'author_id': current_user['id']}
    pagination = {
        'page': page,
        'limit': limit,
        'sort_field': 'created_at',
        'sort_order': -1
    }
    
    solutions, total = await solution_service.list_solutions(
        filters=filters,
        pagination=pagination,
        requester_id=current_user['id']
    )
    
    return success_response(
        data={"solutions": solutions},
        meta={
            "page": page,
            "per_page": limit,
            "total": total
        }
    )


@router.get("/{solution_id}")
async def get_solution(
    solution_id: str = Path(..., description="Solution UUID"),
    current_user: Optional[dict] = Depends(get_current_user)
):
    """
    Get a single solution with details.
    
    GET /api/v1/solutions/{id}
    """
    try:
        solution = await solution_service.get_solution(
            solution_id=solution_id,
            requester_id=current_user['id'] if current_user else None
        )
        return success_response(solution)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.patch("/{solution_id}")
async def update_solution(
    solution_id: str,
    update_data: SolutionUpdateRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Update a solution (author/collaborator only).
    
    PATCH /api/v1/solutions/{id}
    """
    try:
        data = {k: v for k, v in update_data.dict().items() if v is not None}
        
        result = await solution_service.update_solution(
            solution_id=solution_id,
            actor_id=current_user['id'],
            data=data
        )
        
        return success_response(result)
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.delete("/{solution_id}")
async def delete_solution(
    solution_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Soft delete a solution (author/admin only).
    
    DELETE /api/v1/solutions/{id}
    """
    try:
        await solution_service.delete_solution(
            solution_id=solution_id,
            actor_id=current_user['id']
        )
        
        return success_response({"message": "Solution deleted"})
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


# ============== VOTING ENDPOINTS ==============

@router.post("/{solution_id}/vote")
async def cast_vote(
    solution_id: str,
    vote: VoteRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Cast or toggle vote on a solution.
    
    POST /api/v1/solutions/{id}/vote
    
    Rate limit: 60 per minute per user
    
    Idempotent: Voting same way twice retracts the vote.
    """
    try:
        result = await voting_service.cast_vote(
            solution_id=solution_id,
            user_id=current_user['id'],
            vote_type=vote.vote_type,
            user_sector=current_user.get('sector', 'B'),
            amendment_text=vote.amendment_text
        )
        
        return success_response(result)
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{solution_id}/votes")
async def get_vote_summary(
    solution_id: str
):
    """
    Get vote summary for a solution.
    
    GET /api/v1/solutions/{id}/votes
    """
    try:
        summary = await voting_service.get_vote_summary(solution_id)
        return success_response(summary)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{solution_id}/my-vote")
async def get_my_vote(
    solution_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get current user's vote on a solution.
    
    GET /api/v1/solutions/{id}/my-vote
    """
    vote = await voting_service.get_user_vote(solution_id, current_user['id'])
    return success_response({"vote": vote})


# ============== COMMENTS ENDPOINTS ==============

@router.post("/{solution_id}/comments")
async def add_comment(
    solution_id: str,
    comment: CommentRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Add a comment to a solution.
    
    POST /api/v1/solutions/{id}/comments
    """
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    comment_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    comment_doc = {
        "id": comment_id,
        "author_id": current_user['id'],
        "author_name": current_user['full_name'],
        "author_avatar": current_user.get('avatar_url'),
        "body": comment.body,
        "parent_id": comment.parent_id,
        "likes": [],
        "created_at": now
    }
    
    await db.solutions.update_one(
        {"id": solution_id},
        {
            "$push": {"comments": comment_doc},
            "$inc": {"comments_count": 1}
        }
    )
    
    await award_points(current_user['id'], "solution_comment", 5)
    
    return success_response({"comment": comment_doc})


@router.get("/{solution_id}/comments")
async def get_comments(
    solution_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=50)
):
    """
    Get comments for a solution.
    
    GET /api/v1/solutions/{id}/comments
    """
    solution = await db.solutions.find_one({"id": solution_id}, {"_id": 0, "comments": 1})
    
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    comments = solution.get('comments', [])
    total = len(comments)
    
    # Simple pagination (in production, store comments in separate collection)
    start = (page - 1) * limit
    end = start + limit
    paginated = comments[start:end]
    
    return success_response(
        data={"comments": paginated},
        meta={"page": page, "per_page": limit, "total": total}
    )


# ============== BOOKMARKS ENDPOINTS ==============

@router.post("/{solution_id}/bookmark")
async def bookmark_solution(
    solution_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Bookmark a solution.
    
    POST /api/v1/solutions/{id}/bookmark
    """
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    user_bookmarks = current_user.get('bookmarked_solutions', [])
    
    if solution_id in user_bookmarks:
        raise HTTPException(status_code=400, detail="Already bookmarked")
    
    await db.users.update_one(
        {"id": current_user['id']},
        {"$push": {"bookmarked_solutions": solution_id}}
    )
    
    await db.solutions.update_one(
        {"id": solution_id},
        {"$inc": {"bookmark_count": 1}}
    )
    
    await award_points(current_user['id'], "solution_bookmarked", 2)
    
    return success_response({"message": "Solution bookmarked"})


@router.delete("/{solution_id}/bookmark")
async def remove_bookmark(
    solution_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Remove bookmark.
    
    DELETE /api/v1/solutions/{id}/bookmark
    """
    await db.users.update_one(
        {"id": current_user['id']},
        {"$pull": {"bookmarked_solutions": solution_id}}
    )
    
    await db.solutions.update_one(
        {"id": solution_id},
        {"$inc": {"bookmark_count": -1}}
    )
    
    return success_response({"message": "Bookmark removed"})


# ============== STATUS & FEATURE ENDPOINTS ==============

@router.post("/{solution_id}/status")
async def change_status(
    solution_id: str,
    status_data: StatusChangeRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Change solution status (admin only).
    
    POST /api/v1/solutions/{id}/status
    """
    try:
        result = await solution_service.change_solution_status(
            solution_id=solution_id,
            actor_id=current_user['id'],
            new_status=status_data.status,
            note=status_data.note
        )
        
        return success_response(result)
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.post("/{solution_id}/feature")
async def toggle_feature(
    solution_id: str,
    featured: bool = Body(..., embed=True),
    current_user: dict = Depends(get_current_user)
):
    """
    Feature or unfeature a solution (admin only).
    
    POST /api/v1/solutions/{id}/feature
    """
    try:
        result = await solution_service.feature_solution(
            solution_id=solution_id,
            actor_id=current_user['id'],
            featured=featured
        )
        
        action = "featured" if featured else "unfeatured"
        return success_response({**result, "action": action})
        
    except (ValueError, PermissionError) as e:
        code = 400 if "Invalid" in str(e) else 403
        raise HTTPException(status_code=code, detail=str(e))


# ============== UPLOAD ENDPOINTS ==============

@router.post("/{solution_id}/upload-image")
async def upload_image(
    solution_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload image to solution."""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Check authorization
    if current_user['id'] not in solution.get('collaborators', []):
        if solution['created_by'] != current_user['id']:
            raise HTTPException(status_code=403, detail="Not authorized")
    
    # Validate file
    allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    # Read and validate size
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:  # 10MB
        raise HTTPException(status_code=400, detail="File too large")
    
    # Upload
    ext = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
    file_path = f"solutions/{solution_id}/{uuid.uuid4()}.{ext}"
    
    put_object(file_path, content, file.content_type)
    public_url = get_public_url(file_path)
    
    await db.solutions.update_one(
        {"id": solution_id},
        {"$push": {"images": public_url}}
    )
    
    return success_response({
        "image_url": public_url,
        "solution_id": solution_id
    })


# ============== HISTORY ENDPOINT ==============

@router.get("/{solution_id}/history")
async def get_solution_history(
    solution_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get edit history for a solution."""
    solution = await db.solutions.find_one({"id": solution_id})
    
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Only author and admins can view history
    if solution['created_by'] != current_user['id']:
        if not current_user.get('is_admin', False):
            raise HTTPException(status_code=403, detail="Not authorized")
    
    history = await db.solution_history.find(
        {"solution_id": solution_id},
        {"_id": 0}
    ).sort("version", -1).to_list(50)
    
    return success_response(
        data={"history": history},
        meta={"count": len(history)}
    )


# ============== AUDIT LOG ENDPOINT ==============

@router.get("/{solution_id}/audit")
async def get_solution_audit(
    solution_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get audit log for a solution (admin only)."""
    if not current_user.get('is_admin', False):
        raise HTTPException(status_code=403, detail="Admin only")
    
    audit = await db.solution_audit_logs.find(
        {"solution_id": solution_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    return success_response(
        data={"audit": audit},
        meta={"count": len(audit)}
    )