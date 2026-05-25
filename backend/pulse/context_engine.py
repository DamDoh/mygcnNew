"""
UserContext Model for Pulse AI
Defines the complete real-time picture of a user's world on GCN.
This is the memory and awareness system for Pulse AI.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime


@dataclass
class UserContext:
    """Complete user context for Pulse AI operations."""

    # Identity
    user_id: str
    full_name: str
    sector: str                     # Arts/Business/Church/Healthcare/Education/Family/Government
    trust_tier: str                # Bronze/Silver/Gold/Council
    trust_score: int
    country: str
    headline: str
    skills: List[str]
    languages: List[str]
    preferred_language: str = "English"

    # Network
    connection_count: int = 0
    recent_connections: List[Dict] = field(default_factory=list)
    suggested_connections: List[Dict] = field(default_factory=list)
    mutual_connections_with_active: int = 0

    # Council Rooms
    council_rooms: List[Dict] = field(default_factory=list)
    active_rooms: List[Dict] = field(default_factory=list)
    pending_commitments: List[Dict] = field(default_factory=list)
    overdue_tasks: List[Dict] = field(default_factory=list)
    open_decisions: List[Dict] = field(default_factory=list)
    rooms_needing_attention: List[Dict] = field(default_factory=list)
    upcoming_meetings: List[Dict] = field(default_factory=list)

    # Solutions
    authored_solutions: List[Dict] = field(default_factory=list)
    collaborating_solutions: List[Dict] = field(default_factory=list)
    voted_solutions: List[Dict] = field(default_factory=list)
    trending_in_sector: List[Dict] = field(default_factory=list)

    # Events
    upcoming_events: List[Dict] = field(default_factory=list)
    events_today: List[Dict] = field(default_factory=list)
    events_missed: List[Dict] = field(default_factory=list)
    recommended_events: List[Dict] = field(default_factory=list)

    # Feed & Engagement
    unread_feed_count: int = 0
    mentions_unread: int = 0
    posts_getting_traction: List[Dict] = field(default_factory=list)
    trending_topics_in_sector: List[str] = field(default_factory=list)

    # Goals & Progress
    impact_points: int = 0
    points_to_next_tier: int = 0
    weekly_activity_score: float = 0.0
    streak_days: int = 0
    incomplete_profile_items: List[str] = field(default_factory=list)

    # AI Memory (persisted across sessions)
    ai_memory: Dict[str, Any] = field(default_factory=dict)
    last_ai_briefing_at: Optional[datetime] = None
    preferred_ai_style: str = "concise"  # "concise" | "detailed" | "bullet" | "conversational"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = {}
        for key, value in self.__dict__.items():
            if isinstance(value, datetime):
                result[key] = value.isoformat()
            elif hasattr(value, 'to_dict'):
                result[key] = value.to_dict()
            elif isinstance(value, list):
                result[key] = [
                    item.to_dict() if hasattr(item, 'to_dict') else item
                    for item in value
                ]
            else:
                result[key] = value
        return result
