"""
Solutions AI Service
AI-powered analysis and improvement of GCN Solutions.
"""
import json
import os
from datetime import datetime

from core.database import get_database
from core.cache import cache_manager
from core.ai_service import sanitize_ai_input
from pulse.config import PULSE_CONFIG
from pulse.exceptions import LLMServiceError
from pulse.retry import retry_with_backoff
from pulse.circuit_breaker import call_with_circuit_breaker


async def _call_llm_solutions(func_name: str, prompt: str, model: str = None):
    """Execute LLM call with retry and circuit breaker."""
    if model is None:
        model = PULSE_CONFIG.default_model
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    api_key = os.environ.get('EMERGENT_LLM_KEY')

    if not api_key:
        raise LLMServiceError("EMERGENT_LLM_KEY not configured")

    async def _send():
        chat = LlmChat(
            api_key=api_key,
            session_id=f"solutions_{func_name}_{datetime.now().timestamp()}",
            system_message="You are a solution editor for GCN. Provide concrete, actionable improvements.",
        )
        chat.with_model(model)
        return await chat.send_message(UserMessage(text=prompt))

    return await call_with_circuit_breaker(
        _send,
        circuit_name=f"solutions_{func_name}",
    )


async def improve_solution(
    solution_id: str,
    aspect: str,
    user_id: str,
) -> dict:
    """
    AI reviews the solution and suggests specific improvements.

    Returns original + improved version side by side.
    """
    db = await get_database()

    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        return {"error": "Solution not found"}

    # Check user has access (author or collaborator)
    collaborators = solution.get("collaborators", [])
    is_author = solution.get("author_id") == user_id
    is_collaborator = any(c.get("user_id") == user_id for c in collaborators)

    if not is_author and not is_collaborator:
        return {"error": "You don't have access to this solution"}

    aspects = {
        "clarity": "Rewrite this solution to be clearer and more actionable",
        "impact": "Strengthen the impact case for this solution. Make it more compelling",
        "feasibility": "Add concrete feasibility evidence and implementation steps",
        "evidence": "Suggest what data, research, or precedents would strengthen this",
        "title": "Suggest 5 stronger, more compelling titles",
    }

    field = "title" if aspect == "title" else "body"
    content = solution.get(field, "")[:2000]

    prompt = f"""{aspects.get(aspect, 'Improve this solution')}:
{content}

Provide a specific, concrete improved version that a global leader could submit."""

    try:
        improved = await _call_llm_solutions(f"improve_{solution_id}_{aspect}", prompt)
    except LLMServiceError:
        return {
            "original": content,
            "improved": "(AI service temporarily unavailable — please edit manually)",
            "aspect": aspect,
            "fallback": True,
        }

    return {
        "original": content,
        "improved": improved,
        "aspect": aspect,
        "fallback": False,
    }


async def find_collaborators(solution_id: str, user_id: str) -> dict:
    """
    AI analyses the solution and finds the best collaborators from:
    1. User's existing connections (highest priority)
    2. GCN members by skill match

    Returns ranked list with personalised invitation drafts.
    """
    db = await get_database()

    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        return {"error": "Solution not found"}

    # Get connections
    connections = await db.connections.aggregate([
        {"$match": {"$or": [
            {"requester_id": user_id, "status": "accepted"},
            {"target_id": user_id, "status": "accepted"},
        ]}},
        {"$lookup": {
            "from": "users",
            "localField": "target_id",
            "foreignField": "id",
            "as": "target_profile"
        }},
        {"$lookup": {
            "from": "users",
            "localField": "requester_id",
            "foreignField": "id",
            "as": "requester_profile"
        }},
        {"$limit": 30}
    ]).to_list(30)

    connection_profiles = []
    for conn in connections:
        if conn.get("target_id") != user_id:
            profile = conn.get("target_profile", [{}])[0]
        else:
            profile = conn.get("requester_profile", [{}])[0]
        if profile:
            connection_profiles.append(profile)

    profiles_json = json.dumps(
        [{"full_name": p.get("full_name", ""), "sector": p.get("sector", ""),
          "headline": p.get("headline", ""), "skills": p.get("skills", [])}
         for p in connection_profiles],
        default=str
    )

    prompt = f"""This solution needs collaborators:
Title: {solution.get('title', '')}
Summary: {solution.get('body', '')[:500]}
Tags: {solution.get('tags', [])}

From these connections of the user, who are the best fits?
{profiles_json}

For each top 3 matches:
1. Why they're relevant (specific to their background)
2. Draft a personalised 3-sentence invitation message
3. What specific role they could play

Also check if there are other GCN members NOT in connections who could help.
Search GCN profiles by skills: {solution.get('tags', [])}"""

    try:
        response = await _call_llm_solutions(f"collab_{solution_id}", prompt, model=PULSE_CONFIG.fallback_model)

        try:
            return {"collaborators": json.loads(response)}
        except json.JSONDecodeError:
            return {"collaborators": [], "raw_response": response}
    except LLMServiceError:
        return {
            "collaborators": [],
            "fallback": True,
            "message": "AI service temporarily unavailable — browse connections manually",
        }


async def suggest_impact_metrics(solution_id: str, user_id: str) -> dict:
    """
    For a solution, AI suggests measurable impact metrics
    specific to GCN's 7 sectors and the solution's domain.
    """
    db = await get_database()

    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        return {"error": "Solution not found"}

    sector = solution.get("sector", "B")

    sector_names = {
        "A": "Arts & Entertainment", "B": "Business", "C": "Church & Spirituality",
        "D": "Healthcare", "E": "Education", "F": "Family & Social", "G": "Government"
    }

    prompt = f"""For this {sector_names.get(sector, 'Business')} sector solution on GCN,
suggest 5 specific, measurable impact metrics.

Solution: {solution.get('title', '')}
{solution.get('body', '')[:600]}

Each metric must be:
- Quantifiable (has a number)
- Achievable (realistic for a GCN council effort)
- Time-bound (has a timeframe)
- Sector-relevant

Return as JSON array:
[{{"metric": "...", "target": "...", "timeframe": "...", "how_to_measure": "..."}}]"""

    try:
        response = await retry_with_backoff(_call_llm_solutions, f"metrics_{solution_id}", prompt)

        try:
            return {"metrics": json.loads(response)}
        except json.JSONDecodeError:
            return {"metrics": [], "raw_response": response}
    except LLMServiceError:
        return {
            "metrics": [
                {"metric": "People impacted", "target": "1000", "timeframe": "6 months",
                 "how_to_measure": "Track through surveys"},
            ],
            "fallback": True,
        }


async def suggest_tags(solution_id: str, user_id: str) -> dict:
    """
    AI suggests relevant tags for a solution based on content analysis.
    """
    db = await get_database()

    solution = await db.solutions.find_one({"id": solution_id})
    if not solution:
        return {"error": "Solution not found"}

    prompt = f"""Analyse this solution and suggest the most relevant tags:

Title: {solution.get('title', '')}
Content: {solution.get('body', '')[:1000]}

Return as JSON array of tag strings, e.g.: ["sustainability", "youth", "partnerships"]"""

    try:
        response = await retry_with_backoff(_call_llm_solutions, f"tags_{solution_id}", prompt, model=PULSE_CONFIG.fallback_model)

        try:
            return {"tags": json.loads(response)}
        except json.JSONDecodeError:
            return {"tags": [], "raw_response": response}
    except LLMServiceError:
        return {"tags": [], "fallback": True}