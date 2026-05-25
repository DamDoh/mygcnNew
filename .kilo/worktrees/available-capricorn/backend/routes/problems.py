"""
Problem Market Routes for GCN
Post challenges, receive solution proposals
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional
import uuid

from core.database import db, SECTORS
from core.auth import get_current_user
from core.notifications import create_notification
from core.gamification import award_points

router = APIRouter(prefix="/problems", tags=["Problem Market"])


@router.get("")
async def get_problems(
    status: Optional[str] = None,  # "open", "in_progress", "solved"
    sector: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """Get list of problems/challenges"""
    query = {}
    
    if status:
        query["status"] = status
    if sector:
        query["sector"] = sector
    if search:
        # Security: Sanitize search to prevent NoSQL injection
        import re
        sanitized = re.sub(r'[\$\{\}\[\]]', '', search)
        query["$or"] = [
            {"title": {"$regex": sanitized, "$options": "i"}},
            {"description": {"$regex": sanitized, "$options": "i"}}
        ]
    
    problems = await db.problems.find(query, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)
    
    # Get proposal counts and user's proposals
    for problem in problems:
        proposal_count = await db.proposals.count_documents({"problem_id": problem["id"]})
        problem["proposal_count"] = proposal_count
        
        # Check if user proposed
        user_proposal = await db.proposals.find_one({
            "problem_id": problem["id"],
            "user_id": current_user["id"]
        })
        problem["has_proposed"] = user_proposal is not None
    
    return {"problems": problems}


@router.post("")
async def create_problem(
    title: str,
    description: str,
    sector: str,
    desired_outcome: str,
    current_user: dict = Depends(get_current_user)
):
    """Post a new problem/challenge"""
    if sector not in SECTORS:
        raise HTTPException(status_code=400, detail="Invalid sector")
    
    problem_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    problem = {
        "id": problem_id,
        "title": title,
        "description": description,
        "sector": sector,
        "desired_outcome": desired_outcome,
        "posted_by": current_user["id"],
        "poster_name": current_user["full_name"],
        "status": "open",
        "created_at": now,
        "proposal_count": 0,
        "selected_proposal_id": None
    }
    
    await db.problems.insert_one(problem)
    
    # Award points
    await award_points(current_user["id"], 25, "problem_posted", f"Posted problem: {title}")
    
    return {"problem": {k: v for k, v in problem.items() if k != "_id"}}


@router.get("/{problem_id}")
async def get_problem(problem_id: str, current_user: dict = Depends(get_current_user)):
    """Get problem details with proposals"""
    problem = await db.problems.find_one({"id": problem_id}, {"_id": 0})
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    # Get proposals
    proposals = await db.proposals.find(
        {"problem_id": problem_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(20)
    
    # Enrich with proposer info
    proposer_ids = [p["user_id"] for p in proposals]
    proposers = await db.users.find(
        {"id": {"$in": proposer_ids}},
        {"_id": 0, "password_hash": 0}
    ).to_list(len(proposer_ids))
    proposer_map = {p["id"]: p for p in proposers}
    
    for proposal in proposals:
        proposal["proposer"] = proposer_map.get(proposal["user_id"], {})
    
    problem["proposals"] = proposals
    
    return {"problem": problem}


@router.post("/{problem_id}/proposals")
async def create_proposal(
    problem_id: str,
    solution: str,
    approach: str,
    timeline: str,
    resources_needed: str,
    current_user: dict = Depends(get_current_user)
):
    """Submit a solution proposal"""
    problem = await db.problems.find_one({"id": problem_id})
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    if problem.get("status") != "open":
        raise HTTPException(status_code=400, detail="Problem is no longer accepting proposals")
    
    # Check if already proposed
    existing = await db.proposals.find_one({
        "problem_id": problem_id,
        "user_id": current_user["id"]
    })
    if existing:
        raise HTTPException(status_code=400, detail="Already proposed a solution")
    
    proposal_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    proposal = {
        "id": proposal_id,
        "problem_id": problem_id,
        "user_id": current_user["id"],
        "proposer_name": current_user["full_name"],
        "solution": solution,
        "approach": approach,
        "timeline": timeline,
        "resources_needed": resources_needed,
        "status": "pending",
        "votes": 0,
        "created_at": now
    }
    
    await db.proposals.insert_one(proposal)
    
    # Update proposal count
    await db.problems.update_one(
        {"id": problem_id},
        {"$inc": {"proposal_count": 1}}
    )
    
    # Award points
    await award_points(current_user["id"], 15, "proposal_submitted", f"Proposed solution for: {problem['title']}")
    
    # Notify problem poster
    await create_notification(
        user_id=problem["posted_by"],
        notif_type="new_proposal",
        title="New Solution Proposal",
        message=f"{current_user['full_name']} proposed a solution to your problem",
        link=f"/problems/{problem_id}"
    )
    
    return {"proposal": {k: v for k, v in proposal.items() if k != "_id"}}


@router.post("/{problem_id}/proposals/{proposal_id}/vote")
async def vote_proposal(
    problem_id: str,
    proposal_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Vote for a proposal"""
    proposal = await db.proposals.find_one({"id": proposal_id, "problem_id": problem_id})
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    
    # Check if user already voted
    existing_vote = await db.proposal_votes.find_one({
        "proposal_id": proposal_id,
        "user_id": current_user["id"]
    })
    if existing_vote:
        raise HTTPException(status_code=400, detail="Already voted for this proposal")
    
    # Record vote
    vote = {
        "id": str(uuid.uuid4()),
        "proposal_id": proposal_id,
        "user_id": current_user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.proposal_votes.insert_one(vote)
    
    # Update vote count
    await db.proposals.update_one(
        {"id": proposal_id},
        {"$inc": {"votes": 1}}
    )
    
    return {"message": "Vote recorded"}


@router.post("/{problem_id}/proposals/{proposal_id}/select")
async def select_proposal(
    problem_id: str,
    proposal_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Select a proposal as the solution (problem owner only)"""
    problem = await db.problems.find_one({"id": problem_id})
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")
    
    if problem["posted_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only problem owner can select a proposal")
    
    proposal = await db.proposals.find_one({"id": proposal_id, "problem_id": problem_id})
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    
    # Update problem
    await db.problems.update_one(
        {"id": problem_id},
        {"$set": {"status": "solved", "selected_proposal_id": proposal_id}}
    )
    
    # Update proposal
    await db.proposals.update_one(
        {"id": proposal_id},
        {"$set": {"status": "selected"}}
    )
    
    # Award points to selected proposer
    await award_points(proposal["user_id"], 100, "solution_selected", f"Solution selected for: {problem['title']}")
    
    # Notify proposal author
    await create_notification(
        user_id=proposal["user_id"],
        notif_type="solution_selected",
        title="🎉 Solution Selected!",
        message=f"Your solution for '{problem['title']}' was selected! +100 points",
        link=f"/problems/{problem_id}"
    )
    
    return {"message": "Proposal selected as solution"}


@router.get("/my")
async def get_my_problems(current_user: dict = Depends(get_current_user)):
    """Get problems posted by current user"""
    problems = await db.problems.find(
        {"posted_by": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(20)
    
    for problem in problems:
        proposal_count = await db.proposals.count_documents({"problem_id": problem["id"]})
        problem["proposal_count"] = proposal_count
    
    return {"problems": problems}


@router.get("/my-proposals")
async def get_my_proposals(current_user: dict = Depends(get_current_user)):
    """Get proposals submitted by current user"""
    proposals = await db.proposals.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(20)
    
    # Enrich with problem info
    problem_ids = list(set(p["problem_id"] for p in proposals))
    problems = await db.problems.find(
        {"id": {"$in": problem_ids}},
        {"_id": 0, "title": 1, "status": 1}
    ).to_list(len(problem_ids))
    problem_map = {p["id"]: p for p in problems}
    
    for proposal in proposals:
        proposal["problem"] = problem_map.get(proposal["problem_id"], {})
    
    return {"proposals": proposals}