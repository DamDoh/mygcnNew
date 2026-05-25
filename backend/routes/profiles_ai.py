"""
Profile AI Routes
AI-powered profile optimization and suggestions.
"""
from fastapi import APIRouter, HTTPException, Depends

from core.database import get_database
from core.auth import get_current_user

from services.pulse.profile_ai_service import profile_optimisation

router = APIRouter(prefix="/profiles", tags=["Profile AI"])


@router.get("/ai/optimise-suggestions")
async def profile_optimisation_endpoint(
    current_user: dict = Depends(get_current_user),
):
    """
    AI reviews the profile and gives specific, actionable improvement suggestions.

    Returns 5 specific recommendations with:
    - What to add/change
    - Why it matters
    - Draft of improved version
    """
    result = await profile_optimisation(current_user["id"])

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result