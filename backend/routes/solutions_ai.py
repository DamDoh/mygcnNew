"""
Solutions AI Routes
AI-powered features for GCN Solutions module.
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
import json

from core.database import get_database
from core.auth import get_current_user

from services.pulse.solutions_ai_service import (
    improve_solution,
    find_collaborators,
    suggest_impact_metrics,
    suggest_tags,
)

router = APIRouter(prefix="/solutions", tags=["Solutions AI"])


@router.post("/{solution_id}/ai/improve")
async def improve_solution_endpoint(
    solution_id: str,
    body: dict,
    current_user: dict = Depends(get_current_user),
):
    """
    AI reviews the solution and suggests specific improvements.

    Body: {"aspect": "clarity|impact|feasibility|evidence|title"}
    """
    aspect = body.get("aspect", "clarity")
    valid_aspects = ["clarity", "impact", "feasibility", "evidence", "title"]

    if aspect not in valid_aspects:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid aspect. Choose from: {', '.join(valid_aspects)}",
        )

    result = await improve_solution(solution_id, aspect, current_user["id"])
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@router.post("/{solution_id}/ai/collaborators")
async def find_collaborators_endpoint(
    solution_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    AI analyses the solution and finds the best collaborators.
    Returns ranked list with personalised invitation drafts.
    """
    result = await find_collaborators(solution_id, current_user["id"])
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@router.post("/{solution_id}/ai/impact-metrics")
async def suggest_impact_metrics_endpoint(
    solution_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    AI suggests measurable impact metrics for a solution.
    Metrics are sector-specific, quantifiable, and time-bound.
    """
    result = await suggest_impact_metrics(solution_id, current_user["id"])
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@router.post("/{solution_id}/ai/suggest-tags")
async def suggest_tags_endpoint(
    solution_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    AI suggests relevant tags for a solution based on content analysis.
    """
    result = await suggest_tags(solution_id, current_user["id"])
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result