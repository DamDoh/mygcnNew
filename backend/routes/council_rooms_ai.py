"""
Council Rooms AI Intelligence Service
AI-powered features for the world's leading action-network platform
- Meeting Summaries & Action Item Extraction
- Impact Projections
- Expert Recommendations
- Briefing Generator
- Cross-Sector Insights
- Live Discussion Assist
- Agenda Builder
"""
from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone
from typing import Optional, List
import uuid
import os
import json
import re
from dotenv import load_dotenv

from emergentintegrations.llm.chat import LlmChat, UserMessage

from core.database import get_database
from core.auth import get_current_user

load_dotenv()

router = APIRouter(tags=["Council Rooms AI"])

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")


def _get_llm_client():
    """Get the LLM client."""
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        return None, None
    return LlmChat, UserMessage


async def _get_ai_chat(session_id: str, system_message: str):
    """Initialize AI chat with GPT-5.2"""
    LlmChat, UserMessage = _get_llm_client()
    if LlmChat is None:
        return None
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=session_id,
        system_message=system_message
    )
    chat.with_model("openai", "gpt-4o")
    return chat


# System prompts for different AI features
SUMMARY_SYSTEM_PROMPT = """You are an expert meeting analyst for the Global Council of Nations (GCN),
a platform where world leaders collaborate on solving global challenges.

Your role is to analyze Council Room discussions and provide:
1. A concise executive summary (2-3 paragraphs)
2. Key decisions made or proposed
3. Action items with suggested owners
4. Critical insights and recommendations
5. Potential risks or concerns raised

Be professional, insightful, and action-oriented. Focus on what matters for global impact."""

ACTION_EXTRACTION_PROMPT = """You are an action item extraction expert for the Global Council of Nations.

Analyze the conversation and extract ALL commitments, tasks, and action items mentioned.
For each action item, identify:
- The task/commitment
- Who made the commitment or who it was assigned to
- Any deadline mentioned
- Priority level (high/medium/low)
- Dependencies on other tasks

Return as a structured JSON array. Be thorough - capture every commitment made."""

IMPACT_ANALYSIS_PROMPT = """You are a global impact analyst for the Global Council of Nations.

Given the Council Room's objective and current progress, provide:
1. Estimated global impact potential (people affected, regions, sectors)
2. Key success factors and risks
3. Recommended metrics to track
4. Suggestions for scaling impact
5. Cross-sector collaboration opportunities

Be data-driven and realistic while inspiring ambitious action."""

EXPERT_RECOMMENDATION_PROMPT = """You are an expert matcher for the Global Council of Nations.

Based on the Council Room's challenge and current team composition across 7 sectors:
- A (Arts & Culture)
- B (Business)
- C (Church/Faith)
- D (Doctors/Healthcare)
- E (Education)
- F (Family/Social)
- G (Government)

Recommend what expertise is needed and from which sectors.
Consider gaps in the current team and specialized knowledge required.
Be specific about the type of expert needed (e.g., "Climate policy expert from Government sector")."""

BRIEFING_GENERATOR_PROMPT = """You are a briefing document creator for the Global Council of Nations.

Create a comprehensive onboarding brief for a new member joining this Council Room.
Include:
1. Executive overview of the initiative
2. Current status and progress
3. Key stakeholders and their roles
4. Recent decisions and their context
5. Immediate priorities and how the new member can contribute
6. Important terminology or context they need to know

Make it welcoming yet professional, thorough yet digestible."""

LIVE_ASSIST_SYSTEM_PROMPT = """You are a real-time discussion intelligence assistant for GCN Council Rooms.

Analyze the live discussion and provide:
1. KEY_THEMES: Main themes emerging (1 line each)
2. UNANSWERED_QUESTIONS: Questions raised but not answered
3. TENSIONS: Any contradictions or disagreements
4. EXPERT_NEEDED: What expertise would help right now
5. RELATED_SOLUTIONS: Related GCN solutions
6. NEXT_STEP: Most logical next step

Be concise and actionable."""

AGENDA_BUILDER_SYSTEM_PROMPT = """You are a meeting design expert for GCN.

Build structured, time-efficient meeting agendas based on pending items,
decisions, tasks, and user objectives."""


async def _get_db():
    return await get_database()


@router.post("/council-rooms/{room_id}/ai/live-assist")
async def live_discussion_assist(
    room_id: str,
    request: dict = None,
    current_user: dict = Depends(get_current_user),
):
    """
    Real-time discussion intelligence for a council room.
    Tracks conversation and surfaces key points, questions, tensions, and expert suggestions.
    """
    db = await _get_db()
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        room = await db.war_rooms.find_one({"id": room_id}, {"_id": 0})

    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")

    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="You are not a member of this council room")

    recent_messages = await db.council_messages.find(
        {"room_id": room_id}
    ).sort("created_at", -1).limit(30).to_list(30)

    chat = await _get_ai_chat(f"live-{room_id}-{uuid.uuid4()}", LIVE_ASSIST_SYSTEM_PROMPT)
    if not chat:
        raise HTTPException(status_code=503, detail="AI service temporarily unavailable")

    formatted_messages = "\n".join([
        f"[{msg.get('user_name', 'Unknown')}]: {msg.get('content', '')}"
        for msg in recent_messages
        if msg.get('content')
    ])

    context = f"""
Room: {room.get('title')}
Objective: {room.get('objective', 'Not specified')}

Recent Messages ({len(recent_messages)}):
{formatted_messages}
"""
    user_message = UserMessage(text=context)
    response = await chat.send_message(user_message)

    return {"success": True, "data": _parse_ai_response(response)}


@router.post("/council-rooms/{room_id}/ai/build-agenda")
async def build_meeting_agenda(
    room_id: str,
    body: dict,
    current_user: dict = Depends(get_current_user),
):
    """
    Build a structured meeting agenda based on pending items, decisions, and user objectives.
    """
    meeting_duration = body.get("duration_minutes", 60)
    objectives = body.get("objectives", [])

    db = await _get_db()
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")

    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")

    # Gather pending items
    action_plan = room.get("action_plan", {})
    decisions = [d for d in room.get("decisions", []) if d.get("status") == "open_for_voting"]
    tasks = [t for t in action_plan.get("tasks", []) if t.get("status") != "completed"]

    prompt = f"""
Build a {meeting_duration}-minute meeting agenda for council room: "{room.get('title')}"

PENDING DECISIONS:
{chr(10).join([f"- {d.get('title')} (deadline: {d.get('deadline', 'none')})" for d in decisions]) or "None"}

PENDING TASKS:
{chr(10).join([f"- {t.get('title')} (assignee: {t.get('assignee_name', 'unassigned')}, due: {t.get('due_date', 'none')})" for t in tasks]) or "None"}

USER OBJECTIVES:
{chr(10).join([f"- {obj}" for obj in objectives]) or "None"}

Format as structured agenda with time allocation, leader, and desired outcome per item.
"""

    chat = await _get_ai_chat(f"agenda-{room_id}-{uuid.uuid4()}", AGENDA_BUILDER_SYSTEM_PROMPT)
    if not chat:
        raise HTTPException(status_code=503, detail="AI service unavailable")

    response = await chat.send_message(UserMessage(text=prompt))
    return {"agenda": response}


@router.post("/council-rooms/{room_id}/ai/summary")
async def generate_meeting_summary(
    room_id: str,
    request_data: dict = None,
    current_user: dict = Depends(get_current_user),
):
    """Generate AI-powered meeting summary from Council Room discussions"""
    db = await _get_db()
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        room = await db.war_rooms.find_one({"id": room_id}, {"_id": 0})

    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")

    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member of this council room")

    messages = room.get("messages", [])
    if len(messages) < 3:
        raise HTTPException(status_code=400, detail="Not enough messages to generate summary (minimum 3)")

    message_limit = (request_data or {}).get("message_limit", 50)
    recent_messages = messages[-message_limit:]

    formatted_messages = "\n".join([
        f"[{msg.get('user_name', 'Unknown')}]: {msg.get('content', '')}"
        for msg in recent_messages
        if msg.get('content')
    ])

    context = f"""
Council Room: {room.get('title')}
Objective: {room.get('objective', 'Not specified')}
Template: {room.get('action_plan', {}).get('template_name', 'Custom')}
Members: {len(room.get('members', []))}

Recent Discussion ({len(recent_messages)} messages):
{formatted_messages}
"""

    try:
        chat = await _get_ai_chat(f"summary-{room_id}-{uuid.uuid4()}", SUMMARY_SYSTEM_PROMPT)
        if not chat:
            raise HTTPException(status_code=503, detail="AI service unavailable")

        user_message = UserMessage(text=f"Please analyze this Council Room discussion and provide a comprehensive summary:\n\n{context}")
        summary = await chat.send_message(user_message)

        summary_doc = {
            "id": str(uuid.uuid4()),
            "room_id": room_id,
            "type": "meeting_summary",
            "content": summary,
            "message_count": len(recent_messages),
            "generated_by": current_user["id"],
            "generated_at": datetime.now(timezone.utc).isoformat()
        }

        await db.council_room_insights.insert_one(summary_doc)

        return {
            "summary": summary,
            "message_count": len(recent_messages),
            "generated_at": summary_doc["generated_at"]
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")


@router.post("/council-rooms/{room_id}/ai/extract-actions")
async def extract_action_items(
    room_id: str,
    request_data: dict = None,
    current_user: dict = Depends(get_current_user),
):
    """AI extracts action items and commitments from discussions"""
    db = await _get_db()
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        room = await db.war_rooms.find_one({"id": room_id}, {"_id": 0})

    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")

    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")

    messages = room.get("messages", [])
    message_limit = (request_data or {}).get("message_limit", 30)
    recent_messages = messages[-message_limit:]

    formatted_messages = "\n".join([
        f"[{msg.get('user_name', 'Unknown')}]: {msg.get('content', '')}"
        for msg in recent_messages
        if msg.get('content')
    ])

    member_ids = [m["user_id"] for m in room.get("members", [])]
    members = await db.users.find(
        {"id": {"$in": member_ids}},
        {"_id": 0, "id": 1, "full_name": 1}
    ).to_list(100)
    member_names = [m["full_name"] for m in members]

    context = f"""
Council Room: {room.get('title')}
Current Members: {', '.join(member_names)}

Discussion to analyze:
{formatted_messages}

Extract all action items, commitments, and tasks. Return as JSON array with format:
[{{"task": "...", "owner": "...", "deadline": "...", "priority": "high/medium/low", "context": "..."}}]
"""

    try:
        chat = await _get_ai_chat(f"actions-{room_id}-{uuid.uuid4()}", ACTION_EXTRACTION_PROMPT)
        if not chat:
            raise HTTPException(status_code=503, detail="AI service unavailable")

        user_message = UserMessage(text=context)
        response = await chat.send_message(user_message)

        json_match = re.search(r'\[[\s\S]*\]', response)
        action_items = []

        if json_match:
            try:
                action_items = json.loads(json_match.group())
            except (json.JSONDecodeError, ValueError):
                action_items = [{"task": response, "owner": "Unassigned", "priority": "medium"}]

        return {
            "action_items": action_items,
            "raw_analysis": response,
            "message_count": len(recent_messages),
            "generated_at": datetime.now(timezone.utc).isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI extraction failed: {str(e)}")


@router.post("/council-rooms/{room_id}/ai/impact-analysis")
async def analyze_impact(
    room_id: str,
    current_user: dict = Depends(get_current_user),
):
    """AI analyzes potential global impact of the Council Room's work"""
    db = await _get_db()
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")

    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")

    action_plan = room.get("action_plan", {})
    metrics = room.get("impact_metrics", {})
    decisions = room.get("decisions", [])

    total_tasks = sum(len(phase.get("tasks", [])) for phase in action_plan.get("phases", []))
    completed_tasks = sum(
        len([t for t in phase.get("tasks", []) if t.get("completed")])
        for phase in action_plan.get("phases", [])
    )

    context = f"""
Council Room: {room.get('title')}
Objective: {room.get('objective', 'Not specified')}
Description: {room.get('description', '')}
Template: {action_plan.get('template_name', 'Custom')}

Current Progress:
- Tasks: {completed_tasks}/{total_tasks} completed
- Decisions made: {len([d for d in decisions if d.get('status') == 'resolved'])}
- Sectors engaged: {', '.join(metrics.get('sectors_engaged', []))}
- People reached so far: {metrics.get('people_reached', 0)}
- Funds mobilized: ${metrics.get('funds_mobilized', 0)}

Action Plan Phases:
{chr(10).join([f"- {phase.get('name')}: {phase.get('status', 'pending')}" for phase in action_plan.get('phases', [])])}

Analyze the potential global impact and provide recommendations.
"""

    try:
        chat = await _get_ai_chat(f"impact-{room_id}-{uuid.uuid4()}", IMPACT_ANALYSIS_PROMPT)
        if not chat:
            raise HTTPException(status_code=503, detail="AI service unavailable")

        user_message = UserMessage(text=context)
        analysis = await chat.send_message(user_message)

        return {
            "impact_analysis": analysis,
            "current_progress": {
                "tasks_completed": completed_tasks,
                "total_tasks": total_tasks,
                "decisions_made": len([d for d in decisions if d.get("status") == "resolved"]),
                "sectors_engaged": metrics.get("sectors_engaged", [])
            },
            "generated_at": datetime.now(timezone.utc).isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI analysis failed: {str(e)}")


@router.post("/council-rooms/{room_id}/ai/recommend-experts")
async def recommend_experts(
    room_id: str,
    body: dict,
    current_user: dict = Depends(get_current_user),
):
    """AI recommends what expertise and sectors should be added to the team"""
    db = await _get_db()
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")

    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")

    challenge = body.get("challenge", "")
    member_ids = [m["user_id"] for m in room.get("members", [])]
    members = await db.users.find(
        {"id": {"$in": member_ids}},
        {"_id": 0, "full_name": 1, "sector": 1, "headline": 1}
    ).to_list(100)

    current_sectors = set(m.get("sector", "B") for m in members)
    all_sectors = {"A", "B", "C", "D", "E", "F", "G"}
    missing_sectors = all_sectors - current_sectors

    team_composition = "\n".join([
        f"- {m.get('full_name')}: {m.get('headline', 'No title')} (Sector {m.get('sector', 'B')})"
        for m in members
    ])

    context = f"""
Council Room: {room.get('title')}
Objective: {room.get('objective', 'Not specified')}
Challenge: {challenge}
Template: {room.get('action_plan', {}).get('template_name', 'Custom')}

Current Team ({len(members)} members):
{team_composition}

Sectors represented: {', '.join(sorted(current_sectors))}
Sectors missing: {', '.join(sorted(missing_sectors)) if missing_sectors else 'All sectors represented'}

Based on this initiative's goals, what additional expertise is needed?
Recommend specific types of experts and which sectors they should come from.
"""

    try:
        chat = await _get_ai_chat(f"experts-{room_id}-{uuid.uuid4()}", EXPERT_RECOMMENDATION_PROMPT)
        if not chat:
            raise HTTPException(status_code=503, detail="AI service unavailable")

        user_message = UserMessage(text=context)
        recommendations = await chat.send_message(user_message)

        suggested_users = []
        if missing_sectors:
            potential_experts = await db.users.find(
                {"sector": {"$in": list(missing_sectors)}},
                {"_id": 0, "id": 1, "full_name": 1, "sector": 1, "headline": 1, "trust_score": 1}
            ).sort("trust_score", -1).limit(10).to_list(10)
            suggested_users = potential_experts

        return {
            "recommendations": recommendations,
            "current_sectors": list(current_sectors),
            "missing_sectors": list(missing_sectors),
            "suggested_users": suggested_users,
            "generated_at": datetime.now(timezone.utc).isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI recommendation failed: {str(e)}")


@router.post("/council-rooms/{room_id}/ai/generate-briefing")
async def generate_briefing(
    room_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Generate onboarding briefing document for new members"""
    db = await _get_db()
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")

    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")

    action_plan = room.get("action_plan", {})
    decisions = room.get("decisions", [])
    messages = room.get("messages", [])[-20:]

    member_ids = [m["user_id"] for m in room.get("members", [])]
    members = await db.users.find(
        {"id": {"$in": member_ids}},
        {"_id": 0, "full_name": 1, "sector": 1, "headline": 1}
    ).to_list(100)

    member_roles = {m["user_id"]: m["role"] for m in room.get("members", [])}

    team_info = "\n".join([
        f"- {m.get('full_name')} ({member_roles.get(m.get('id'), 'member').title()}): {m.get('headline', 'No title')}"
        for m in members
    ])

    recent_decisions = "\n".join([
        f"- {d.get('title')}: {d.get('result', 'Pending')}"
        for d in decisions[-5:]
    ]) if decisions else "No decisions recorded yet."

    phases_info = "\n".join([
        f"- {phase.get('name')}: {phase.get('status', 'pending').replace('_', ' ').title()}"
        for phase in action_plan.get("phases", [])
    ]) if action_plan.get("phases") else "No action plan phases defined."

    context = f"""
Council Room: {room.get('title')}
Created: {room.get('created_at', 'Unknown')}
Status: {room.get('status', 'active')}

OBJECTIVE:
{room.get('objective', 'Not specified')}

DESCRIPTION:
{room.get('description', 'No description provided.')}

INITIATIVE TYPE:
{action_plan.get('template_name', 'Custom Initiative')}

TEAM MEMBERS:
{team_info}

ACTION PLAN PHASES:
{phases_info}

RECENT DECISIONS:
{recent_decisions}

Generate a comprehensive onboarding brief for a new member joining this initiative.
"""

    try:
        chat = await _get_ai_chat(f"briefing-{room_id}-{uuid.uuid4()}", BRIEFING_GENERATOR_PROMPT)
        if not chat:
            raise HTTPException(status_code=503, detail="AI service unavailable")

        user_message = UserMessage(text=context)
        briefing = await chat.send_message(user_message)

        briefing_doc = {
            "id": str(uuid.uuid4()),
            "room_id": room_id,
            "type": "onboarding_briefing",
            "content": briefing,
            "generated_by": current_user["id"],
            "generated_at": datetime.now(timezone.utc).isoformat()
        }

        await db.council_room_insights.insert_one(briefing_doc)

        return {
            "briefing": briefing,
            "room_title": room.get("title"),
            "team_size": len(members),
            "generated_at": briefing_doc["generated_at"]
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI briefing generation failed: {str(e)}")


@router.get("/council-rooms/{room_id}/ai/insights")
async def get_ai_insights(
    room_id: str,
    insight_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    """Get previously generated AI insights for a Council Room"""
    db = await _get_db()
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0, "members": 1})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")

    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")

    query = {"room_id": room_id}
    if insight_type:
        query["type"] = insight_type

    insights = await db.council_room_insights.find(
        query,
        {"_id": 0}
    ).sort("generated_at", -1).limit(10).to_list(10)

    return {"insights": insights}


@router.post("/council-rooms/{room_id}/ai/onboarding-brief")
async def onboarding_brief(
    room_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Generate a personalised onboarding brief for a new member joining the room."""
    db = await _get_db()
    room = await db.council_rooms.find_one({"id": room_id}, {"_id": 0})
    if not room:
        raise HTTPException(status_code=404, detail="Council room not found")

    is_member = any(m["user_id"] == current_user["id"] for m in room.get("members", []))
    if not is_member:
        raise HTTPException(status_code=403, detail="Not a member")

    members = await db.users.find(
        {"id": {"$in": [m["user_id"] for m in room.get("members", [])]}},
        {"_id": 0, "full_name": 1, "sector": 1, "headline": 1}
    ).to_list(100)

    context = f"""
NEW MEMBER ONBOARDING BRIEF
Room: {room.get('title')}
Objective: {room.get('objective', 'Not specified')}

Team Members:
{chr(10).join([f"- {m.get('full_name')} ({m.get('sector', '?')})" for m in members])}

Generate a welcoming, personalised onboarding brief for {current_user.get('full_name', 'a new member')} to help them quickly contribute to this council room.
"""

    try:
        chat = await _get_ai_chat(f"onboard-{room_id}-{uuid.uuid4()}", BRIEFING_GENERATOR_PROMPT)
        if not chat:
            raise HTTPException(status_code=503, detail="AI service unavailable")

        response = await chat.send_message(UserMessage(text=context))
        return {"brief": response}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Onboarding brief generation failed: {str(e)}")


def _parse_ai_response(response: str) -> dict:
    """Parse structured AI response into dict components."""
    result = {
        "raw": response,
        "themes": [],
        "unanswered_questions": [],
        "tensions": [],
        "expert_needed": None,
        "next_step": None,
    }

    sections = {
        "KEY_THEMES:": "themes",
        "UNANSWERED_QUESTIONS:": "unanswered_questions",
        "TENSIONS:": "tensions",
        "EXPERT_NEEDED:": "expert_needed",
        "NEXT_STEP:": "next_step",
    }

    current_section = None
    current_content = []

    for line in response.split("\n"):
        line = line.strip()
        matched = False
        for prefix, key in sections.items():
            if line.upper().startswith(prefix):
                if current_section and current_content:
                    result[current_section] = "\n".join(current_content).strip()
                current_section = key
                current_content = [line[len(prefix):].strip()]
                matched = True
                break
        if not matched and current_section:
            current_content.append(line)

    if current_section and current_content:
        content = "\n".join(current_content).strip()
        if current_section in ("themes", "unanswered_questions", "tensions"):
            result[current_section] = [item.strip("- ").strip() for item in content.split("\n") if item.strip()]
        else:
            result[current_section] = content

    return result