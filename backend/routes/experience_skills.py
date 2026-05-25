"""
Experience and Skills Routes for GCN Backend
Handles work history, skills, and endorsements
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel
import uuid

from core.database import db
from core.auth import get_current_user

router = APIRouter(tags=["Experience & Skills"])


# ============== MODELS ==============

class ExperienceCreate(BaseModel):
    title: str
    organization: str
    location: Optional[str] = None
    start_date: str  # YYYY-MM format
    end_date: Optional[str] = None  # YYYY-MM format or None for current
    is_current: bool = False
    description: Optional[str] = None
    sector: Optional[str] = None


class ExperienceUpdate(BaseModel):
    title: Optional[str] = None
    organization: Optional[str] = None
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_current: Optional[bool] = None
    description: Optional[str] = None
    sector: Optional[str] = None


class SkillCreate(BaseModel):
    name: str
    category: Optional[str] = None  # e.g., "Leadership", "Technical", "Policy"


class EducationCreate(BaseModel):
    institution: str
    degree: str
    field_of_study: Optional[str] = None
    start_year: int
    end_year: Optional[int] = None
    description: Optional[str] = None


class EducationUpdate(BaseModel):
    institution: Optional[str] = None
    degree: Optional[str] = None
    field_of_study: Optional[str] = None
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    description: Optional[str] = None


class RecommendationRequest(BaseModel):
    recommender_id: str
    relationship: str  # e.g., "Worked together at UN", "Collaborated on Climate Initiative"
    message: Optional[str] = None  # Optional message to recommender


class RecommendationWrite(BaseModel):
    content: str  # The actual recommendation text
    relationship: Optional[str] = None  # Recommender can update relationship


class RecommendationUpdate(BaseModel):
    is_visible: Optional[bool] = None  # Profile owner can hide/show


# ============== EXPERIENCE ENDPOINTS ==============

@router.get("/profiles/{user_id}/experiences")
async def get_experiences(user_id: str):
    """Get all work experiences for a user"""
    experiences = await db.experiences.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("start_date", -1).to_list(100)
    
    return {"experiences": experiences}


@router.post("/profiles/{user_id}/experiences")
async def add_experience(
    user_id: str,
    experience: ExperienceCreate,
    current_user: dict = Depends(get_current_user)
):
    """Add a work experience"""
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    exp_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    exp_doc = {
        "id": exp_id,
        "user_id": user_id,
        "title": experience.title,
        "organization": experience.organization,
        "location": experience.location,
        "start_date": experience.start_date,
        "end_date": experience.end_date if not experience.is_current else None,
        "is_current": experience.is_current,
        "description": experience.description,
        "sector": experience.sector,
        "created_at": now,
        "updated_at": now
    }
    
    await db.experiences.insert_one(exp_doc)
    
    # Update profile completeness
    await update_profile_completeness(user_id)
    
    return {"experience": {k: v for k, v in exp_doc.items() if k != "_id"}}


@router.patch("/profiles/{user_id}/experiences/{exp_id}")
async def update_experience(
    user_id: str,
    exp_id: str,
    experience: ExperienceUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update a work experience"""
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Build update document
    update_data = {k: v for k, v in experience.dict().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    # Handle is_current flag
    if experience.is_current:
        update_data["end_date"] = None
    
    result = await db.experiences.update_one(
        {"id": exp_id, "user_id": user_id},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Experience not found")
    
    # Get updated experience
    exp = await db.experiences.find_one({"id": exp_id}, {"_id": 0})
    return {"experience": exp}


@router.delete("/profiles/{user_id}/experiences/{exp_id}")
async def delete_experience(
    user_id: str,
    exp_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a work experience"""
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    result = await db.experiences.delete_one({"id": exp_id, "user_id": user_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Experience not found")
    
    await update_profile_completeness(user_id)
    
    return {"message": "Experience deleted"}


# ============== EDUCATION ENDPOINTS ==============

@router.get("/profiles/{user_id}/education")
async def get_education(user_id: str):
    """Get all education entries for a user"""
    education = await db.education.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("end_year", -1).to_list(50)
    
    return {"education": education}


@router.post("/profiles/{user_id}/education")
async def add_education(
    user_id: str,
    edu: EducationCreate,
    current_user: dict = Depends(get_current_user)
):
    """Add an education entry"""
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    edu_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    edu_doc = {
        "id": edu_id,
        "user_id": user_id,
        "institution": edu.institution,
        "degree": edu.degree,
        "field_of_study": edu.field_of_study,
        "start_year": edu.start_year,
        "end_year": edu.end_year,
        "description": edu.description,
        "created_at": now
    }
    
    await db.education.insert_one(edu_doc)
    await update_profile_completeness(user_id)
    
    return {"education": {k: v for k, v in edu_doc.items() if k != "_id"}}


@router.delete("/profiles/{user_id}/education/{edu_id}")
async def delete_education(
    user_id: str,
    edu_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete an education entry"""
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    result = await db.education.delete_one({"id": edu_id, "user_id": user_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Education not found")
    
    return {"message": "Education deleted"}


# ============== SKILLS & ENDORSEMENTS ==============

@router.get("/profiles/{user_id}/skills")
async def get_skills(user_id: str):
    """Get all skills for a user with endorsement counts"""
    skills = await db.skills.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("endorsement_count", -1).to_list(50)
    
    # Enrich with endorser info for top 3 endorsers per skill
    for skill in skills:
        if skill.get("endorsed_by"):
            endorser_ids = skill["endorsed_by"][:3]
            endorsers = await db.users.find(
                {"id": {"$in": endorser_ids}},
                {"_id": 0, "id": 1, "full_name": 1, "headline": 1, "avatar_url": 1, "avatar_storage_path": 1}
            ).to_list(3)
            skill["top_endorsers"] = endorsers
    
    return {"skills": skills}


@router.post("/profiles/{user_id}/skills")
async def add_skill(
    user_id: str,
    skill: SkillCreate,
    current_user: dict = Depends(get_current_user)
):
    """Add a skill to profile"""
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Check if skill already exists (sanitize input)
    from routes.profiles import sanitize_search_value
    sanitized_skill_name = sanitize_search_value(skill.name)
    existing = await db.skills.find_one({
        "user_id": user_id,
        "name": {"$regex": f"^{sanitized_skill_name}$", "$options": "i"}
    })
    
    if existing:
        raise HTTPException(status_code=400, detail="Skill already exists")
    
    skill_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    skill_doc = {
        "id": skill_id,
        "user_id": user_id,
        "name": skill.name,
        "category": skill.category,
        "endorsed_by": [],
        "endorsement_count": 0,
        "is_verified": False,
        "created_at": now
    }
    
    await db.skills.insert_one(skill_doc)
    await update_profile_completeness(user_id)
    
    return {"skill": {k: v for k, v in skill_doc.items() if k != "_id"}}


@router.delete("/profiles/{user_id}/skills/{skill_id}")
async def delete_skill(
    user_id: str,
    skill_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a skill"""
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    result = await db.skills.delete_one({"id": skill_id, "user_id": user_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Skill not found")
    
    return {"message": "Skill deleted"}


@router.post("/profiles/{user_id}/skills/{skill_id}/endorse")
async def endorse_skill(
    user_id: str,
    skill_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Endorse a user's skill"""
    # Can't endorse your own skills
    if current_user["id"] == user_id:
        raise HTTPException(status_code=400, detail="Cannot endorse your own skill")
    
    # Check if skill exists
    skill = await db.skills.find_one({"id": skill_id, "user_id": user_id})
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    
    # Check if already endorsed
    if current_user["id"] in skill.get("endorsed_by", []):
        raise HTTPException(status_code=400, detail="Already endorsed this skill")
    
    # Add endorsement
    await db.skills.update_one(
        {"id": skill_id},
        {
            "$push": {"endorsed_by": current_user["id"]},
            "$inc": {"endorsement_count": 1}
        }
    )
    
    # Create notification for skill owner
    notification_doc = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "type": "skill_endorsement",
        "title": "Skill Endorsed",
        "message": f"{current_user['full_name']} endorsed your skill: {skill['name']}",
        "data": {
            "skill_id": skill_id,
            "skill_name": skill["name"],
            "endorser_id": current_user["id"],
            "endorser_name": current_user["full_name"]
        },
        "is_read": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.notifications.insert_one(notification_doc)
    
    # Award points to skill owner
    await db.users.update_one(
        {"id": user_id},
        {"$inc": {"impact_points": 5, "trust_score": 1}}
    )
    
    return {"message": f"Endorsed {skill['name']}", "endorsement_count": skill["endorsement_count"] + 1}


@router.delete("/profiles/{user_id}/skills/{skill_id}/endorse")
async def remove_endorsement(
    user_id: str,
    skill_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Remove your endorsement from a skill"""
    skill = await db.skills.find_one({"id": skill_id, "user_id": user_id})
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    
    if current_user["id"] not in skill.get("endorsed_by", []):
        raise HTTPException(status_code=400, detail="Not endorsed")
    
    await db.skills.update_one(
        {"id": skill_id},
        {
            "$pull": {"endorsed_by": current_user["id"]},
            "$inc": {"endorsement_count": -1}
        }
    )
    
    return {"message": "Endorsement removed"}


@router.post("/profiles/{user_id}/skills/{skill_id}/verify")
async def verify_skill(
    user_id: str,
    skill_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Admin/high-trust user can verify a skill"""
    # Check if current user has verification authority
    verifier = await db.users.find_one({"id": current_user["id"]})
    if not verifier:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    is_admin = verifier.get("is_admin", False)
    trust_score = verifier.get("trust_score", 0)
    
    if not is_admin and trust_score < 500:
        raise HTTPException(status_code=403, detail="Insufficient trust score to verify skills")
    
    # Verify the skill
    result = await db.skills.update_one(
        {"id": skill_id, "user_id": user_id},
        {
            "$set": {
                "is_verified": True,
                "verified_by": current_user["id"],
                "verified_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Skill not found")
    
    # Notify skill owner
    skill = await db.skills.find_one({"id": skill_id}, {"_id": 0})
    notification_doc = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "type": "skill_verified",
        "title": "Skill Verified!",
        "message": f"Your skill '{skill['name']}' has been verified by {current_user['full_name']}",
        "data": {"skill_id": skill_id, "skill_name": skill["name"]},
        "is_read": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.notifications.insert_one(notification_doc)
    
    # Award bonus points
    await db.users.update_one(
        {"id": user_id},
        {"$inc": {"impact_points": 25, "trust_score": 10}}
    )
    
    return {"message": "Skill verified", "skill": skill}


# ============== HELPER FUNCTIONS ==============

async def update_profile_completeness(user_id: str):
    """Recalculate profile completeness based on filled fields"""
    user = await db.users.find_one({"id": user_id})
    if not user:
        return
    
    score = 10  # Base score
    
    # Basic info (30 points)
    if user.get("full_name"):
        score += 5
    if user.get("headline"):
        score += 5
    if user.get("bio") and len(user.get("bio", "")) > 50:
        score += 10
    if user.get("sector"):
        score += 5
    if user.get("avatar_storage_path") or user.get("avatar_url"):
        score += 5
    
    # Professional (25 points)
    if user.get("organization"):
        score += 5
    if user.get("position"):
        score += 5
    
    # Check experiences
    exp_count = await db.experiences.count_documents({"user_id": user_id})
    if exp_count > 0:
        score += 10
    if exp_count > 2:
        score += 5
    
    # Skills (15 points)
    skill_count = await db.skills.count_documents({"user_id": user_id})
    if skill_count > 0:
        score += 5
    if skill_count >= 3:
        score += 5
    if skill_count >= 5:
        score += 5
    
    # Education (10 points)
    edu_count = await db.education.count_documents({"user_id": user_id})
    if edu_count > 0:
        score += 10
    
    # Links (10 points)
    if user.get("linkedin_url"):
        score += 5
    if user.get("website_url"):
        score += 5
    
    # Location (5 points)
    if user.get("country") and user.get("city"):
        score += 5
    
    # Cover photo (5 points)
    if user.get("cover_storage_path"):
        score += 5
    
    # Recommendations (5 points)
    rec_count = await db.recommendations.count_documents({
        "recipient_id": user_id, 
        "status": "written",
        "is_visible": True
    })
    if rec_count > 0:
        score += 5
    
    score = min(score, 100)
    
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"profile_completeness": score}}
    )


# ============== RECOMMENDATIONS ==============

@router.get("/profiles/{user_id}/recommendations")
async def get_recommendations(user_id: str, include_pending: bool = False):
    """Get all recommendations for a user's profile"""
    query = {"recipient_id": user_id}
    
    if not include_pending:
        query["status"] = "written"
        query["is_visible"] = True
    
    recommendations = await db.recommendations.find(
        query,
        {"_id": 0}
    ).sort("written_at", -1).to_list(50)
    
    # Enrich with recommender info
    for rec in recommendations:
        recommender = await db.users.find_one(
            {"id": rec["recommender_id"]},
            {"_id": 0, "id": 1, "full_name": 1, "headline": 1, "avatar_url": 1, 
             "avatar_storage_path": 1, "sector": 1, "organization": 1, "position": 1}
        )
        rec["recommender"] = recommender
    
    return {"recommendations": recommendations}


@router.get("/profiles/{user_id}/recommendations/pending")
async def get_pending_recommendations(
    user_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get pending recommendation requests (for profile owner)"""
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get requests TO this user (they need to write)
    to_write = await db.recommendations.find(
        {"recommender_id": user_id, "status": "pending"},
        {"_id": 0}
    ).sort("created_at", -1).to_list(20)
    
    # Enrich with requester info
    for rec in to_write:
        requester = await db.users.find_one(
            {"id": rec["recipient_id"]},
            {"_id": 0, "id": 1, "full_name": 1, "headline": 1, "avatar_url": 1, 
             "avatar_storage_path": 1, "sector": 1}
        )
        rec["requester"] = requester
    
    # Get requests FROM this user (waiting for others)
    awaiting = await db.recommendations.find(
        {"recipient_id": user_id, "status": "pending"},
        {"_id": 0}
    ).sort("created_at", -1).to_list(20)
    
    for rec in awaiting:
        recommender = await db.users.find_one(
            {"id": rec["recommender_id"]},
            {"_id": 0, "id": 1, "full_name": 1, "headline": 1, "avatar_url": 1, 
             "avatar_storage_path": 1, "sector": 1}
        )
        rec["recommender"] = recommender
    
    return {
        "to_write": to_write,
        "awaiting": awaiting
    }


@router.post("/profiles/{user_id}/recommendations/request")
async def request_recommendation(
    user_id: str,
    request: RecommendationRequest,
    current_user: dict = Depends(get_current_user)
):
    """Request a recommendation from a connection"""
    if current_user["id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Can't request from yourself
    if request.recommender_id == user_id:
        raise HTTPException(status_code=400, detail="Cannot request recommendation from yourself")
    
    # Check if recommender exists
    recommender = await db.users.find_one({"id": request.recommender_id})
    if not recommender:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if already requested (pending)
    existing = await db.recommendations.find_one({
        "recipient_id": user_id,
        "recommender_id": request.recommender_id,
        "status": "pending"
    })
    if existing:
        raise HTTPException(status_code=400, detail="Recommendation already requested from this user")
    
    rec_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    rec_doc = {
        "id": rec_id,
        "recipient_id": user_id,
        "recommender_id": request.recommender_id,
        "relationship": request.relationship,
        "request_message": request.message,
        "content": None,
        "status": "pending",  # pending, written, declined
        "is_visible": True,
        "created_at": now,
        "written_at": None
    }
    
    await db.recommendations.insert_one(rec_doc)
    
    # Create notification for recommender
    notification_doc = {
        "id": str(uuid.uuid4()),
        "user_id": request.recommender_id,
        "type": "recommendation_request",
        "title": "Recommendation Request",
        "message": f"{current_user['full_name']} has requested a recommendation from you",
        "data": {
            "recommendation_id": rec_id,
            "requester_id": user_id,
            "requester_name": current_user["full_name"],
            "relationship": request.relationship
        },
        "is_read": False,
        "created_at": now
    }
    await db.notifications.insert_one(notification_doc)
    
    return {"recommendation": {k: v for k, v in rec_doc.items() if k != "_id"}}


@router.post("/recommendations/{rec_id}/write")
async def write_recommendation(
    rec_id: str,
    data: RecommendationWrite,
    current_user: dict = Depends(get_current_user)
):
    """Write/submit a recommendation"""
    rec = await db.recommendations.find_one({"id": rec_id})
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation request not found")
    
    # Only the requested recommender can write
    if rec["recommender_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to write this recommendation")
    
    if rec["status"] == "written":
        raise HTTPException(status_code=400, detail="Recommendation already written")
    
    if len(data.content) < 50:
        raise HTTPException(status_code=400, detail="Recommendation must be at least 50 characters")
    
    if len(data.content) > 3000:
        raise HTTPException(status_code=400, detail="Recommendation must be less than 3000 characters")
    
    now = datetime.now(timezone.utc).isoformat()
    
    update_data = {
        "content": data.content,
        "status": "written",
        "written_at": now
    }
    
    if data.relationship:
        update_data["relationship"] = data.relationship
    
    await db.recommendations.update_one(
        {"id": rec_id},
        {"$set": update_data}
    )
    
    # Notify the recipient
    notification_doc = {
        "id": str(uuid.uuid4()),
        "user_id": rec["recipient_id"],
        "type": "recommendation_received",
        "title": "New Recommendation!",
        "message": f"{current_user['full_name']} wrote you a recommendation",
        "data": {
            "recommendation_id": rec_id,
            "recommender_id": current_user["id"],
            "recommender_name": current_user["full_name"]
        },
        "is_read": False,
        "created_at": now
    }
    await db.notifications.insert_one(notification_doc)
    
    # Award points
    await db.users.update_one(
        {"id": rec["recipient_id"]},
        {"$inc": {"impact_points": 15, "trust_score": 5}}
    )
    
    # Update profile completeness
    await update_profile_completeness(rec["recipient_id"])
    
    # Get updated recommendation
    updated_rec = await db.recommendations.find_one({"id": rec_id}, {"_id": 0})
    return {"recommendation": updated_rec}


@router.post("/recommendations/{rec_id}/decline")
async def decline_recommendation(
    rec_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Decline a recommendation request"""
    rec = await db.recommendations.find_one({"id": rec_id})
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation request not found")
    
    if rec["recommender_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if rec["status"] != "pending":
        raise HTTPException(status_code=400, detail="Can only decline pending requests")
    
    await db.recommendations.update_one(
        {"id": rec_id},
        {"$set": {"status": "declined"}}
    )
    
    return {"message": "Recommendation request declined"}


@router.patch("/recommendations/{rec_id}")
async def update_recommendation(
    rec_id: str,
    data: RecommendationUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update recommendation visibility (profile owner only)"""
    rec = await db.recommendations.find_one({"id": rec_id})
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    
    # Only recipient can update visibility
    if rec["recipient_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_data = {}
    if data.is_visible is not None:
        update_data["is_visible"] = data.is_visible
    
    if update_data:
        await db.recommendations.update_one(
            {"id": rec_id},
            {"$set": update_data}
        )
    
    updated_rec = await db.recommendations.find_one({"id": rec_id}, {"_id": 0})
    return {"recommendation": updated_rec}


@router.delete("/recommendations/{rec_id}")
async def delete_recommendation(
    rec_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a recommendation (recipient or recommender can delete)"""
    rec = await db.recommendations.find_one({"id": rec_id})
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    
    # Both recipient and recommender can delete
    if rec["recipient_id"] != current_user["id"] and rec["recommender_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.recommendations.delete_one({"id": rec_id})
    
    return {"message": "Recommendation deleted"}
