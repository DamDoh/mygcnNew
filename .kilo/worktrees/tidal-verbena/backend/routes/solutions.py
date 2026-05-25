"""
Solutions Routes for GCN Backend
Handles Living Solutions, collaborators, and consensus engine
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from datetime import datetime, timezone
from typing import Optional, List
import uuid
import asyncio
import os

from core.database import db, SECTORS
from core.auth import get_current_user
from core.gamification import award_points
from core.notifications import create_notification
from core.storage import put_object, get_public_url
from routes.push import send_push_notification_to_user
from models.schemas import SolutionCreate, SolutionUpdate, CollaboratorInvite, VoteCreate
from pydantic import BaseModel

router = APIRouter(tags=["Solutions"])

# Allowed document types and max size
ALLOWED_DOCUMENT_TYPES = ["application/pdf"]
MAX_DOCUMENT_SIZE = 25 * 1024 * 1024  # 25MB


@router.post("/solutions/{solution_id}/upload-image")
async def upload_solution_image(
    solution_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload an image for a solution (author/collaborator only)"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Check if user is author or collaborator
    if current_user["id"] not in solution.get("collaborators", [solution.get("created_by")]):
        raise HTTPException(status_code=403, detail="Not authorized to upload images to this solution")
    
    # Validate file type
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_IMAGE_TYPES)}"
        )
    
    # Read file content
    content = await file.read()
    
    # Validate file size
    if len(content) > MAX_IMAGE_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Max size is 10MB")
    
    # Generate unique path
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    file_path = f"solutions/{solution_id}/{uuid.uuid4()}.{ext}"
    
    try:
        put_object(file_path, content, file.content_type)
        public_url = get_public_url(file_path)
        
        # Add to solution's images array
        await db.solutions.update_one(
            {"id": solution_id},
            {"$push": {"images": public_url}}
        )
        
        return {
            "image_url": public_url,
            "storage_path": file_path,
            "solution_id": solution_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload image: {str(e)}")


@router.post("/solutions/{solution_id}/upload-pdf")
async def upload_solution_pdf(
    solution_id: str,
    file: UploadFile = File(...),
    access_level: str = Form("read_only"),
    current_user: dict = Depends(get_current_user)
):
    """Upload a PDF document for a solution (author/collaborator only)"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Check if user is author or collaborator
    if current_user["id"] not in solution.get("collaborators", [solution.get("created_by")]):
        raise HTTPException(status_code=403, detail="Not authorized to upload documents to this solution")
    
    # Validate file type
    if file.content_type not in ALLOWED_DOCUMENT_TYPES:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_DOCUMENT_TYPES)}"
        )
    
    # Validate access level
    valid_access_levels = ["read_only", "read_and_download"]
    if access_level not in valid_access_levels:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid access level. Allowed: {', '.join(valid_access_levels)}"
        )
    
    # Read file content
    content = await file.read()
    
    # Validate file size
    if len(content) > MAX_DOCUMENT_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Max size is 25MB")
    
    # Generate unique path
    ext = "pdf"
    file_path = f"solutions/{solution_id}/pdfs/{uuid.uuid4()}.{ext}"
    
    try:
        put_object(file_path, content, file.content_type)
        public_url = get_public_url(file_path)
        
        # Create document object with access level
        document = {
            "id": str(uuid.uuid4()),
            "name": file.filename,
            "url": public_url,
            "size": len(content),
            "content_type": file.content_type,
            "access_level": access_level,
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            "uploaded_by": current_user["id"]
        }
        
        # Add to solution's documents array
        await db.solutions.update_one(
            {"id": solution_id},
            {"$push": {"documents": document}}
        )
        
        return {
            "document": document,
            "solution_id": solution_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload PDF: {str(e)}")


@router.delete("/solutions/{solution_id}/documents/{document_id}")
async def delete_solution_document(
    solution_id: str,
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a document from a solution (author only)"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Check if user is author
    if current_user["id"] != solution.get("created_by"):
        raise HTTPException(status_code=403, detail="Only the author can delete documents")
    
    # Find and remove the document
    documents = solution.get("documents", [])
    document = next((d for d in documents if d.get("id") == document_id), None)
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Remove from array
    await db.solutions.update_one(
        {"id": solution_id},
        {"$pull": {"documents": {"id": document_id}}}
    )
    
    return {"message": "Document deleted successfully", "document_id": document_id}


@router.post("/solutions/{solution_id}/add-video")
async def add_solution_video(
    solution_id: str,
    video_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a video link to a solution (author/collaborator only)"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Check if user is author or collaborator
    if current_user["id"] not in solution.get("collaborators", [solution.get("created_by")]):
        raise HTTPException(status_code=403, detail="Not authorized to add videos to this solution")
    
    # Validate video URL
    url = video_data.get("url")
    if not url:
        raise HTTPException(status_code=400, detail="Video URL is required")
    
    # Basic URL validation - check for common video platforms
    valid_patterns = [
        r"youtube\.com",
        r"youtu\.be",
        r"vimeo\.com",
        r".*\.(mp4|webm|ogg)(\?.*)?$",
        r"^https?://"
    ]
    
    import re
    is_valid = any(re.match(pattern, url.lower()) for pattern in valid_patterns)
    if not is_valid:
        raise HTTPException(status_code=400, detail="Invalid video URL format")
    
    # Create video object
    video = {
        "id": str(uuid.uuid4()),
        "url": url,
        "title": video_data.get("title", "Video"),
        "description": video_data.get("description", ""),
        "thumbnail": video_data.get("thumbnail", ""),
        "added_at": datetime.now(timezone.utc).isoformat(),
        "added_by": current_user["id"]
    }
    
    # Add to solution's videos array
    await db.solutions.update_one(
        {"id": solution_id},
        {"$push": {"videos": video}}
    )
    
    return {
        "video": video,
        "solution_id": solution_id
    }


@router.delete("/solutions/{solution_id}/videos/{video_id}")
async def delete_solution_video(
    solution_id: str,
    video_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a video from a solution (author only)"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Check if user is author
    if current_user["id"] != solution.get("created_by"):
        raise HTTPException(status_code=403, detail="Only the author can delete videos")
    
    # Find and remove the video
    await db.solutions.update_one(
        {"id": solution_id},
        {"$pull": {"videos": {"id": video_id}}}
    )
    
    return {"message": "Video deleted successfully", "video_id": video_id}


@router.post("/solutions/{solution_id}/books")
async def add_solution_book(
    solution_id: str,
    book_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Add a book/eBook reference to a solution (author/collaborator only)"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Check if user is author or collaborator
    if current_user["id"] not in solution.get("collaborators", [solution.get("created_by")]):
        raise HTTPException(status_code=403, detail="Not authorized to add books to this solution")
    
    # Validate required fields
    if not book_data.get("title"):
        raise HTTPException(status_code=400, detail="Book title is required")
    
    if not book_data.get("purchase_url"):
        raise HTTPException(status_code=400, detail="Purchase URL is required")
    
    # Create book object
    book = {
        "id": str(uuid.uuid4()),
        "title": book_data.get("title", ""),
        "author": book_data.get("author", ""),
        "description": book_data.get("description", ""),
        "cover_url": book_data.get("cover_url", ""),
        "price": book_data.get("price", ""),
        "platform": book_data.get("platform", "other"),
        "purchase_url": book_data.get("purchase_url", ""),
        "added_at": datetime.now(timezone.utc).isoformat(),
        "added_by": current_user["id"]
    }
    
    # Add to solution's books array
    await db.solutions.update_one(
        {"id": solution_id},
        {"$push": {"books": book}}
    )
    
    return {
        "book": book,
        "solution_id": solution_id
    }


@router.delete("/solutions/{solution_id}/books/{book_id}")
async def delete_solution_book(
    solution_id: str,
    book_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a book from a solution (author only)"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Check if user is author
    if current_user["id"] != solution.get("created_by"):
        raise HTTPException(status_code=403, detail="Only the author can delete books")
    
    # Find and remove the book
    await db.solutions.update_one(
        {"id": solution_id},
        {"$pull": {"books": {"id": book_id}}}
    )
    
    return {"message": "Book deleted successfully", "book_id": book_id}


# ============== AI TAG SUGGESTION ==============

class TagSuggestionRequest(BaseModel):
    title: str
    body: str


class ShareToFeedRequest(BaseModel):
    visibility: str = "public"  # "public" or "connections"
    comment: Optional[str] = None


@router.post("/solutions/suggest-tags")
async def suggest_solution_tags(request: TagSuggestionRequest, current_user: dict = Depends(get_current_user)):
    """Use AI to suggest relevant tags for a solution based on its content"""
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        from dotenv import load_dotenv
        load_dotenv()
        
        api_key = os.environ.get("EMERGENT_LLM_KEY")
        if not api_key:
            # Return default suggestions if no API key
            return {"tags": ["policy", "innovation", "collaboration"], "ai_generated": False}
        
        chat = LlmChat(
            api_key=api_key,
            session_id=f"tag-suggestion-{uuid.uuid4()}",
            system_message="""You are a tag suggestion AI for a global leadership platform called GCN (Global Council of Nations). 
            Analyze the solution content and suggest 3-5 relevant tags.
            
            Available sectors: Arts & Entertainment (A), Business & Commerce (B), Church & Spirituality (C), 
            Healthcare & Medical (D), Education & Academia (E), Family & Community (F), Government & Law (G).
            
            Return ONLY a JSON array of tag strings, no explanation. Tags should be lowercase, single words or short phrases.
            Example: ["climate", "policy", "healthcare", "innovation", "cross-sector"]"""
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(
            text=f"Title: {request.title}\n\nContent: {request.body[:1500]}"
        )
        
        response = await chat.send_message(user_message)
        
        # Parse the response as JSON array
        import json
        try:
            # Clean response - extract JSON array
            response_text = response.strip()
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
            tags = json.loads(response_text)
            if isinstance(tags, list):
                return {"tags": tags[:5], "ai_generated": True}
        except (json.JSONDecodeError, IndexError, ValueError):
            pass
        
        # Fallback parsing
        return {"tags": ["policy", "innovation", "collaboration"], "ai_generated": False}
        
    except Exception as e:
        logger.error(f"AI tag suggestion error: {e}")
        return {"tags": ["policy", "innovation", "collaboration"], "ai_generated": False}


# ============== SHARE TO FEED ==============

@router.post("/solutions/{solution_id}/share")
async def share_solution_to_feed(
    solution_id: str, 
    share_data: ShareToFeedRequest,
    current_user: dict = Depends(get_current_user)
):
    """Share a solution to the user's feed with visibility options"""
    solution = await db.solutions.find_one({"id": solution_id}, {"_id": 0})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    post_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Build post content
    content = share_data.comment if share_data.comment else f"Check out this solution: \"{solution['title']}\""
    
    post_doc = {
        "id": post_id,
        "author_id": current_user["id"],
        "author_name": current_user["full_name"],
        "author_avatar": current_user.get("avatar_url"),
        "author_sector": current_user.get("sector"),
        "author_headline": current_user.get("headline"),
        "content": content,
        "post_type": "solution_share",
        "visibility": share_data.visibility,  # "public" or "connections"
        "shared_solution": {
            "id": solution["id"],
            "title": solution["title"],
            "body_preview": solution["body"][:200] + "..." if len(solution["body"]) > 200 else solution["body"],
            "sector_tags": solution.get("sector_tags", []),
            "metric_category": solution.get("metric_category"),
            "consensus_score": solution.get("consensus_score", 0),
            "author_name": solution.get("created_by_name"),
            "author_sector": solution.get("created_by_sector")
        },
        "likes": [],
        "comments": [],
        "created_at": now
    }
    
    await db.feed_posts.insert_one(post_doc)
    
    # Track share on solution
    await db.solutions.update_one(
        {"id": solution_id}, 
        {"$inc": {"share_count": 1}}
    )
    
    await award_points(current_user["id"], "solution_shared", 10)
    
    return {"message": "Solution shared to feed", "post": {k: v for k, v in post_doc.items() if k != "_id"}}


# ============== REACTIONS ==============

class ReactionRequest(BaseModel):
    reaction_type: str


@router.post("/solutions/{solution_id}/reactions")
async def add_reaction(
    solution_id: str,
    reaction_data: ReactionRequest,
    current_user: dict = Depends(get_current_user)
):
    """Add or update a reaction to a solution"""
    valid_reactions = ["like", "love", "inspiring", "insightful", "helpful", "fire"]
    if reaction_data.reaction_type not in valid_reactions:
        raise HTTPException(status_code=400, detail="Invalid reaction type")
    
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Get current reactions
    reactions = solution.get("reactions", {})
    
    # Remove previous reaction by this user if any (stored in user_reactions)
    user_reactions = solution.get("user_reactions", {})
    previous_reaction = user_reactions.get(current_user["id"])
    
    # Update reaction counts
    if previous_reaction:
        reactions[previous_reaction] = max(0, reactions.get(previous_reaction, 1) - 1)
    
    reactions[reaction_data.reaction_type] = reactions.get(reaction_data.reaction_type, 0) + 1
    
    # Store user's reaction
    user_reactions[current_user["id"]] = reaction_data.reaction_type
    
    # Get points for reaction
    reaction_points = {
        "like": 1, "love": 2, "inspiring": 3, 
        "insightful": 2, "helpful": 1, "fire": 5
    }
    points = reaction_points.get(reaction_data.reaction_type, 1)
    
    await db.solutions.update_one(
        {"id": solution_id},
        {
            "$set": {"reactions": reactions, "user_reactions": user_reactions},
            "$inc": {"reaction_count": 1}
        }
    )
    
    await award_points(current_user["id"], f"reaction_{reaction_data.reaction_type}", points)
    
    # Send push notification to solution author for reaction
    if solution.get("user_id") != current_user["id"]:  # Don't notify self
        solution_author = await db.users.find_one({"id": solution["user_id"]}, {"_id": 0})
        if solution_author:
            await send_push_notification_to_user(
                user_id=solution["user_id"],
                title="New Reaction on Your Solution",
                body=f"{current_user['full_name']} reacted with {reaction_data.reaction_type} to your solution",
                data={"type": "solution_reaction", "solutionId": solution_id},
                tag="solution_reaction"
            )
    
    return {
        "message": "Reaction added",
        "reaction": reaction_data.reaction_type,
        "total_reactions": reactions
    }


@router.delete("/solutions/{solution_id}/reactions")
async def remove_reaction(
    solution_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a reaction from a solution"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    user_reactions = solution.get("user_reactions", {})
    previous_reaction = user_reactions.pop(current_user["id"], None)
    
    if previous_reaction:
        reactions = solution.get("reactions", {})
        reactions[previous_reaction] = max(0, reactions.get(previous_reaction, 1) - 1)
        
        await db.solutions.update_one(
            {"id": solution_id},
            {
                "$set": {"reactions": reactions, "user_reactions": user_reactions},
                "$inc": {"reaction_count": -1}
            }
        )
    
    return {"message": "Reaction removed"}


# ============== COMMENTS ==============

class CommentCreate(BaseModel):
    body: str
    parent_id: Optional[str] = None


@router.post("/solutions/{solution_id}/comments")
async def add_comment(
    solution_id: str,
    comment: CommentCreate,
    current_user: dict = Depends(get_current_user)
):
    """Add a comment to a solution"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    comment_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    comment_doc = {
        "id": comment_id,
        "author_id": current_user["id"],
        "author_name": current_user["full_name"],
        "author_avatar": current_user.get("avatar_url"),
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
    
    await award_points(current_user["id"], "solution_comment", 5)
    
    return {"comment": comment_doc}


@router.delete("/solutions/{solution_id}/comments/{comment_id}")
async def delete_comment(
    solution_id: str,
    comment_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a comment (author only)"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    comments = solution.get("comments", [])
    comment = next((c for c in comments if c.get("id") == comment_id), None)
    
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    if comment.get("author_id") != current_user["id"] and solution.get("created_by") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete this comment")
    
    await db.solutions.update_one(
        {"id": solution_id},
        {
            "$pull": {"comments": {"id": comment_id}},
            "$inc": {"comments_count": -1}
        }
    )
    
    return {"message": "Comment deleted"}


# ============== BOOKMARKS/SAVES ==============

@router.post("/solutions/{solution_id}/bookmark")
async def bookmark_solution(
    solution_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Bookmark a solution"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Check if already bookmarked
    user_bookmarks = current_user.get("bookmarked_solutions", [])
    if solution_id in user_bookmarks:
        raise HTTPException(status_code=400, detail="Already bookmarked")
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$push": {"bookmarked_solutions": solution_id}}
    )
    
    await db.solutions.update_one(
        {"id": solution_id},
        {"$inc": {"bookmark_count": 1}}
    )
    
    await award_points(current_user["id"], "solution_bookmarked", 2)
    
    return {"message": "Solution bookmarked"}


@router.delete("/solutions/{solution_id}/bookmark")
async def remove_bookmark(
    solution_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove a bookmark"""
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$pull": {"bookmarked_solutions": solution_id}}
    )
    
    await db.solutions.update_one(
        {"id": solution_id},
        {"$inc": {"bookmark_count": -1}}
    )
    
    return {"message": "Bookmark removed"}


# ============== TRENDING SOLUTIONS ==============

@router.get("/solutions/trending")
async def get_trending_solutions(
    limit: int = 10,
    timeframe: str = "week"  # day, week, month
):
    """Get trending solutions based on engagement metrics"""
    from datetime import timedelta
    
    now = datetime.now(timezone.utc)
    if timeframe == "day":
        start_date = now - timedelta(days=1)
    elif timeframe == "week":
        start_date = now - timedelta(weeks=1)
    else:
        start_date = now - timedelta(days=30)
    
    # Calculate trending score: views*1 + reactions*3 + comments*5 + shares*10 + bookmarks*4
    pipeline = [
        {"$match": {"created_at": {"$gte": start_date.isoformat()}}},
        {"$addFields": {
            "trending_score": {
                "$add": [
                    {"$ifNull": [{"$multiply": ["$view_count", 1]}, 0]},
                    {"$ifNull": [{"$multiply": [{"$sum": {"$reactions"}}, 3]}, 0]},
                    {"$ifNull": [{"$multiply": ["$comments_count", 5]}, 0]},
                    {"$ifNull": [{"$multiply": ["$share_count", 10]}, 0]},
                    {"$ifNull": [{"$multiply": ["$bookmark_count", 4]}, 0]}
                ]
            }
        }},
        {"$sort": {"trending_score": -1}},
        {"$limit": limit}
    ]
    
    trending = await db.solutions.aggregate(pipeline).to_list(length=limit)
    
    return {"trending": list(trending), "timeframe": timeframe}


# ============== SOLUTIONS CRUD ==============

@router.post("/solutions")
async def create_solution(solution: SolutionCreate, current_user: dict = Depends(get_current_user)):
    """Create a new Living Solution"""
    solution_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    solution_doc = {
        "id": solution_id,
        "title": solution.title,
        "body": solution.body,
        "sector_tags": solution.sector_tags,
        "metric_category": solution.metric_category,
        "tags": solution.tags or [],  # AI-suggested or custom tags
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
        "share_count": 0,
        "comments": []
    }
    
    await db.solutions.insert_one(solution_doc)
    
    # Update user solutions count and award points
    await db.users.update_one({"id": current_user["id"]}, {"$inc": {"solutions_count": 1}})
    await award_points(current_user["id"], "solution_authored", 50)
    
    return {k: v for k, v in solution_doc.items() if k != "_id"}


@router.get("/solutions")
async def get_solutions(
    sector: Optional[str] = None,
    metric: Optional[str] = None,
    status: Optional[str] = "active",
    skip: int = 0,
    limit: int = 20,
    sort: Optional[str] = "recent"  # recent, popular, consensus
):
    """List solutions with filters and sorting"""
    query = {}
    if sector:
        query["sector_tags"] = sector
    if metric:
        query["metric_category"] = metric
    if status:
        query["status"] = status
    
    # Determine sort order
    sort_field = "created_at"
    sort_order = -1  # descending
    if sort == "popular":
        sort_field = "view_count"
    elif sort == "consensus":
        sort_field = "consensus_score"
    
    solutions = await db.solutions.find(query, {"_id": 0}).sort(sort_field, sort_order).skip(skip).limit(limit).to_list(limit)
    total = await db.solutions.count_documents(query)
    
    return {
        "solutions": solutions, 
        "total": total,
        "page": skip // limit + 1,
        "limit": limit,
        "has_more": skip + limit < total
    }


@router.get("/solutions/{solution_id}")
async def get_solution(solution_id: str):
    """Get a single solution with details"""
    solution = await db.solutions.find_one({"id": solution_id}, {"_id": 0})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    # Increment view count
    await db.solutions.update_one({"id": solution_id}, {"$inc": {"view_count": 1}})
    
    # Get collaborators details (optimized projection)
    collaborator_ids = solution.get("collaborators", [])
    if collaborator_ids:
        collaborators = await db.users.find(
            {"id": {"$in": collaborator_ids}},
            {"_id": 0, "id": 1, "full_name": 1, "avatar_url": 1, "sector": 1}
        ).to_list(100)
        solution["collaborators_details"] = collaborators
    else:
        solution["collaborators_details"] = []
    
    # Get related solutions based on sector tags and metric category
    related_solutions = await db.solutions.find(
        {
            "id": {"$ne": solution_id},  # Exclude current solution
            "status": "active",
            "$or": [
                {"sector_tags": {"$in": solution.get("sector_tags", [])}},
                {"metric_category": solution.get("metric_category")}
            ]
        },
        {"_id": 0, "id": 1, "title": 1, "sector_tags": 1, "metric_category": 1, "consensus_score": 1, "created_at": 1}
    ).sort("consensus_score", -1).limit(5).to_list(5)
    solution["related_solutions"] = related_solutions
    
    return solution


@router.patch("/solutions/{solution_id}")
async def update_solution(solution_id: str, update_data: SolutionUpdate, current_user: dict = Depends(get_current_user)):
    """Update a solution (author or collaborator only)"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    if current_user["id"] not in solution.get("collaborators", []) and solution["created_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.solutions.update_one({"id": solution_id}, {"$set": update_dict})
    return await db.solutions.find_one({"id": solution_id}, {"_id": 0})


@router.post("/solutions/{solution_id}/fork")
async def fork_solution(solution_id: str, current_user: dict = Depends(get_current_user)):
    """Fork a solution to create a variant"""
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


@router.post("/solutions/{solution_id}/pledge")
async def pledge_to_solution(solution_id: str, pledge_data: dict, current_user: dict = Depends(get_current_user)):
    """Pledge resources to a solution"""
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

@router.post("/solutions/{solution_id}/collaborators/invite")
async def invite_collaborator(solution_id: str, invite: CollaboratorInvite, current_user: dict = Depends(get_current_user)):
    """Invite a user to collaborate on a solution"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    if current_user["id"] not in solution.get("collaborators", []) and solution["created_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only authors and collaborators can invite others")
    
    if invite.user_id in solution.get("collaborators", []):
        raise HTTPException(status_code=400, detail="User is already a collaborator")
    
    target_user = await db.users.find_one({"id": invite.user_id})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    existing_invite = await db.collaborator_invites.find_one({
        "solution_id": solution_id,
        "invitee_id": invite.user_id,
        "status": "pending"
    })
    if existing_invite:
        raise HTTPException(status_code=400, detail="Invitation already pending")
    
    invite_doc = {
        "id": str(uuid.uuid4()),
        "solution_id": solution_id,
        "solution_title": solution["title"],
        "inviter_id": current_user["id"],
        "inviter_name": current_user["full_name"],
        "invitee_id": invite.user_id,
        "message": invite.role,  # Using role field for message
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.collaborator_invites.insert_one(invite_doc)
    
    await create_notification(
        user_id=invite.user_id,
        notif_type="collaboration_invite",
        title="Collaboration Invitation",
        message=f"{current_user['full_name']} invited you to collaborate on '{solution['title']}'",
        link=f"/solutions/{solution_id}",
        related_id=invite_doc["id"]
    )
    
    return {"message": "Invitation sent", "invitation": {k: v for k, v in invite_doc.items() if k != "_id"}}


@router.get("/solutions/{solution_id}/collaborators/invites")
async def get_solution_invites(solution_id: str, current_user: dict = Depends(get_current_user)):
    """Get pending invitations for a solution"""
    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    invites = await db.collaborator_invites.find(
        {"solution_id": solution_id},
        {"_id": 0}
    ).to_list(100)
    
    return {"invites": invites}


@router.get("/collaborator-invites/pending")
async def get_my_pending_invites(current_user: dict = Depends(get_current_user)):
    """Get pending collaboration invitations for current user"""
    invites = await db.collaborator_invites.find(
        {"invitee_id": current_user["id"], "status": "pending"},
        {"_id": 0}
    ).to_list(100)
    
    return {"invites": invites}


@router.post("/collaborator-invites/{invite_id}/accept")
async def accept_collaboration_invite(invite_id: str, current_user: dict = Depends(get_current_user)):
    """Accept a collaboration invitation"""
    invite = await db.collaborator_invites.find_one({"id": invite_id, "invitee_id": current_user["id"]})
    if not invite:
        raise HTTPException(status_code=404, detail="Invitation not found")
    
    if invite["status"] != "pending":
        raise HTTPException(status_code=400, detail="Invitation is no longer pending")
    
    await db.solutions.update_one(
        {"id": invite["solution_id"]},
        {"$addToSet": {"collaborators": current_user["id"]}}
    )
    
    await db.collaborator_invites.update_one(
        {"id": invite_id},
        {"$set": {"status": "accepted", "responded_at": datetime.now(timezone.utc).isoformat()}}
    )
    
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


@router.post("/collaborator-invites/{invite_id}/decline")
async def decline_collaboration_invite(invite_id: str, current_user: dict = Depends(get_current_user)):
    """Decline a collaboration invitation"""
    invite = await db.collaborator_invites.find_one({"id": invite_id, "invitee_id": current_user["id"]})
    if not invite:
        raise HTTPException(status_code=404, detail="Invitation not found")
    
    if invite["status"] != "pending":
        raise HTTPException(status_code=400, detail="Invitation is no longer pending")
    
    await db.collaborator_invites.update_one(
        {"id": invite_id},
        {"$set": {"status": "declined", "responded_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Invitation declined"}


@router.delete("/solutions/{solution_id}/collaborators/{user_id}")
async def remove_collaborator(solution_id: str, user_id: str, current_user: dict = Depends(get_current_user)):
    """Remove a collaborator from a solution (original author only)"""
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

async def broadcast_consensus_change(solution_id: str, data: dict):
    """Broadcast consensus update to watchers"""
    from core.websocket import ws_manager
    await ws_manager.broadcast_consensus_update(solution_id, {
        "type": "consensus_update",
        "solution_id": solution_id,
        "data": data
    })


@router.post("/consensus/vote")
async def cast_vote(vote: VoteCreate, current_user: dict = Depends(get_current_user)):
    """Cast a vote on a solution"""
    solution = await db.solutions.find_one({"id": vote.solution_id})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    user_sector = current_user.get("sector", "B")
    
    # Prevent self-vote
    if solution.get("author_id") == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot vote on your own solution")
    
    existing_vote = await db.votes.find_one({
        "solution_id": vote.solution_id,
        "user_id": current_user["id"]
    })
    
    if existing_vote:
        old_type = existing_vote["vote_type"].lower()
        new_type = vote.vote_type.lower()
        
        await db.votes.update_one(
            {"id": existing_vote["id"]},
            {"$set": {"vote_type": vote.vote_type, "amendment_text": vote.amendment_text, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        if old_type in ["agree", "disagree", "abstain"]:
            await db.solutions.update_one({"id": vote.solution_id}, {"$inc": {f"votes.{old_type}": -1, f"sector_votes.{user_sector}.{old_type}": -1}})
        if new_type in ["agree", "disagree", "abstain"]:
            await db.solutions.update_one({"id": vote.solution_id}, {"$inc": {f"votes.{new_type}": 1, f"sector_votes.{user_sector}.{new_type}": 1}})
    else:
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
        
        # Notify solution author (but not if voter is the author)
        if solution.get("author_id") and solution["author_id"] != current_user["id"]:
            author = await db.users.find_one({"id": solution["author_id"]}, {"_id": 0})
            if author:
                solution_title = solution.get("title", "your solution")
                voter_name = current_user.get("full_name", current_user.get("username", "Someone"))
                vote_type_display = {"agree": "agreed with", "disagree": "disagreed with", "abstain": "abstained on"}.get(vote.vote_type.lower(), "voted on")
                await create_notification(
                    user_id=solution["author_id"],
                    notif_type="solution_vote",
                    title="New vote on your solution",
                    message=f"{voter_name} {vote_type_display} '{solution_title}'",
                    link=f"/solutions/{vote.solution_id}",
                    related_id=vote.solution_id
                )
    
    # Recalculate consensus score
    updated_solution = await db.solutions.find_one({"id": vote.solution_id}, {"_id": 0})
    votes_data = updated_solution.get("votes", {})
    total_non_abstain = votes_data.get("agree", 0) + votes_data.get("disagree", 0)
    
    if total_non_abstain > 0:
        consensus_score = (votes_data.get("agree", 0) / total_non_abstain) * 100
    else:
        consensus_score = 0
    
    await db.solutions.update_one({"id": vote.solution_id}, {"$set": {"consensus_score": round(consensus_score, 2)}})
    
    asyncio.create_task(broadcast_consensus_change(vote.solution_id, {
        "consensus_score": round(consensus_score, 2),
        "votes": updated_solution["votes"],
        "sector_votes": updated_solution.get("sector_votes", {})
    }))
    
    return {"message": "Vote recorded", "consensus_score": consensus_score, "votes": updated_solution["votes"]}


@router.get("/consensus/{solution_id}")
async def get_consensus_state(solution_id: str):
    """Get consensus state for a solution"""
    solution = await db.solutions.find_one({"id": solution_id}, {"_id": 0})
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    
    return {
        "solution_id": solution_id,
        "consensus_score": solution.get("consensus_score", 0),
        "votes": solution.get("votes", {}),
        "sector_votes": solution.get("sector_votes", {}),
        "threshold": 70
    }
