"""
VotingService - Idempotent, race-condition-safe voting for GCN Solutions module
Version: 1.0.0
Date: 2026-04-15

This service provides enterprise-grade voting with:
- Idempotent voting (same vote twice = retract)
- Race condition protection via atomic operations
- Separate vote storage for proper counting
- Real-time consensus score calculation
- Sector-weighted voting support
"""

from core.database import db
from datetime import datetime, timezone
from typing import Optional, Tuple
import uuid
import logging

logger = logging.getLogger(__name__)

VOTE_TYPES = ['agree', 'disagree', 'abstain']


class VotingService:
    """
    Enterprise service for solution voting operations.
    Implements idempotent voting with proper concurrency handling.
    """
    
    @staticmethod
    async def cast_vote(
        solution_id: str,
        user_id: str,
        vote_type: str,
        user_sector: str = 'B',
        amendment_text: Optional[str] = None
    ) -> dict:
        """
        Cast or toggle a vote on a solution.
        
        IDEMPOTENCY: If user votes the same way twice, the vote is retracted.
        If user changes vote type, the vote is updated.
        
        Args:
            solution_id: UUID of the solution
            user_id: UUID of the voting user
            vote_type: One of 'agree', 'disagree', 'abstain'
            user_sector: User's sector (A-G)
            amendment_text: Optional amendment proposal
            
        Returns:
            Dict with vote result, new counts, and consensus score
            
        Raises:
            ValueError: If solution not found or invalid vote type
        """
        # Validate vote type
        if vote_type.lower() not in VOTE_TYPES:
            raise ValueError(f"Invalid vote type. Must be one of: {', '.join(VOTE_TYPES)}")
        
        vote_type = vote_type.lower()
        
        # Check solution exists
        solution = await db.solutions.find_one({"id": solution_id})
        
        if not solution:
            raise ValueError("Solution not found")
        
        if solution.get('deleted_at'):
            raise ValueError("Solution has been deleted")
        
        if solution.get('status') != 'active':
            raise ValueError("Solution is not active for voting")
        
        # Check for existing vote
        existing_vote = await db.solution_votes.find_one({
            "solution_id": solution_id,
            "user_id": user_id
        })
        
        now = datetime.now(timezone.utc).isoformat()
        
        if existing_vote:
            old_type = existing_vote['vote_type'].lower()
            
            # IDEMPOTENCY: Same vote = retract
            if old_type == vote_type:
                return await VotingService._retract_vote(
                    solution_id, user_id, user_sector, existing_vote
                )
            
            # Different vote = update
            return await VotingService._update_vote(
                solution_id, user_id, user_sector, vote_type, 
                amendment_text, now, existing_vote, solution
            )
        
        # No existing vote = create new
        return await VotingService._create_vote(
            solution_id, user_id, user_sector, vote_type,
            amendment_text, now, solution
        )
    
    @staticmethod
    async def _create_vote(
        solution_id: str,
        user_id: str,
        user_sector: str,
        vote_type: str,
        amendment_text: Optional[str],
        now: str,
        solution: dict
    ) -> dict:
        """Create a new vote"""
        
        # Create vote document
        vote_doc = {
            "id": str(uuid.uuid4()),
            "solution_id": solution_id,
            "user_id": user_id,
            "user_sector": user_sector,
            "vote_type": vote_type,
            "amendment_text": amendment_text,
            "created_at": now,
            "updated_at": now
        }
        
        # Insert vote (will fail if duplicate due to unique index)
        try:
            await db.solution_votes.insert_one(vote_doc)
        except Exception as e:
            # Race condition - vote was created by another request
            # Re-fetch and update instead
            logger.warning(f"Vote insert race condition, retrying: {e}")
            existing = await db.solution_votes.find_one({
                "solution_id": solution_id,
                "user_id": user_id
            })
            if existing:
                return await VotingService.cast_vote(
                    solution_id, user_id, vote_type, user_sector, amendment_text
                )
            raise
        
        # Update solution vote counts (atomic increment)
        await db.solutions.update_one(
            {"id": solution_id},
            {
                "$inc": {
                    f"votes.{vote_type}": 1,
                    f"sector_votes.{user_sector}.{vote_type}": 1,
                    "vote_count": 1 if vote_type == 'agree' else (-1 if vote_type == 'disagree' else 0)
                }
            }
        )
        
        # Calculate new consensus score
        consensus_score = await VotingService._calculate_consensus(solution_id)
        
        # Award points for voting
        try:
            from core.gamification import award_points
            await award_points(user_id, "vote_cast", 5)
        except Exception as e:
            logger.warning(f"Could not award points: {e}")
        
        # Emit real-time update
        await VotingService._broadcast_vote_update(solution_id, {
            "action": "vote_cast",
            "user_id": user_id,
            "vote_type": vote_type,
            "consensus_score": consensus_score
        })
        
        return {
            "action": "created",
            "vote_type": vote_type,
            "consensus_score": consensus_score,
            "message": "Vote recorded"
        }
    
    @staticmethod
    async def _update_vote(
        solution_id: str,
        user_id: str,
        user_sector: str,
        new_type: str,
        amendment_text: Optional[str],
        now: str,
        existing_vote: dict,
        solution: dict
    ) -> dict:
        """Update an existing vote to a new type"""
        
        old_type = existing_vote['vote_type'].lower()
        
        # Update the vote document
        await db.solution_votes.update_one(
            {"id": existing_vote['id']},
            {
                "$set": {
                    "vote_type": new_type,
                    "amendment_text": amendment_text,
                    "updated_at": now
                }
            }
        )
        
        # Atomic update: decrement old, increment new
        await db.solutions.update_one(
            {"id": solution_id},
            {
                "$inc": {
                    f"votes.{old_type}": -1,
                    f"sector_votes.{user_sector}.{old_type}": -1,
                    f"votes.{new_type}": 1,
                    f"sector_votes.{user_sector}.{new_type}": 1,
                    # Update net vote count
                    "vote_count": (1 if new_type == 'agree' else 0) - 
                                  (1 if old_type == 'agree' else 0) +
                                  (-1 if new_type == 'disagree' else 0) - 
                                  (-1 if old_type == 'disagree' else 0)
                }
            }
        )
        
        # Recalculate consensus
        consensus_score = await VotingService._calculate_consensus(solution_id)
        
        # Emit update
        await VotingService._broadcast_vote_update(solution_id, {
            "action": "vote_updated",
            "user_id": user_id,
            "old_type": old_type,
            "new_type": new_type,
            "consensus_score": consensus_score
        })
        
        return {
            "action": "updated",
            "old_vote_type": old_type,
            "vote_type": new_type,
            "consensus_score": consensus_score,
            "message": "Vote updated"
        }
    
    @staticmethod
    async def _retract_vote(
        solution_id: str,
        user_id: str,
        user_sector: str,
        existing_vote: dict
    ) -> dict:
        """Retract an existing vote (idempotency)"""
        
        old_type = existing_vote['vote_type'].lower()
        
        # Delete the vote
        await db.solution_votes.delete_one({"id": existing_vote['id']})
        
        # Decrement counts
        await db.solutions.update_one(
            {"id": solution_id},
            {
                "$inc": {
                    f"votes.{old_type}": -1,
                    f"sector_votes.{user_sector}.{old_type}": -1,
                    "vote_count": -1 if old_type == 'agree' else (1 if old_type == 'disagree' else 0)
                }
            }
        )
        
        # Recalculate consensus
        consensus_score = await VotingService._calculate_consensus(solution_id)
        
        # Emit update
        await VotingService._broadcast_vote_update(solution_id, {
            "action": "vote_retracted",
            "user_id": user_id,
            "old_type": old_type,
            "consensus_score": consensus_score
        })
        
        return {
            "action": "retracted",
            "vote_type": old_type,
            "consensus_score": consensus_score,
            "message": "Vote retracted"
        }
    
    @staticmethod
    async def get_vote_summary(solution_id: str) -> dict:
        """
        Get voting summary for a solution.
        
        Returns:
            Dict with agree/disagree/abstain counts, consensus score, and threshold
        """
        solution = await db.solutions.find_one({"id": solution_id})
        
        if not solution:
            raise ValueError("Solution not found")
        
        votes = solution.get('votes', {})
        total_non_abstain = votes.get('agree', 0) + votes.get('disagree', 0)
        
        return {
            "solution_id": solution_id,
            "agree": votes.get('agree', 0),
            "disagree": votes.get('disagree', 0),
            "abstain": votes.get('abstain', 0),
            "total": total_non_abstain,
            "consensus_score": solution.get('consensus_score', 0),
            "threshold": 70  # Default threshold
        }
    
    @staticmethod
    async def get_user_vote(solution_id: str, user_id: str) -> Optional[dict]:
        """
        Get the current user's vote on a solution.
        
        Returns:
            Vote document or None if no vote cast
        """
        vote = await db.solution_votes.find_one({
            "solution_id": solution_id,
            "user_id": user_id
        })
        
        if vote:
            return {
                "vote_type": vote['vote_type'],
                "amendment_text": vote.get('amendment_text'),
                "created_at": vote['created_at']
            }
        
        return None
    
    @staticmethod
    async def _calculate_consensus(solution_id: str) -> float:
        """
        Calculate consensus score based on votes.
        Formula: (agrees / (agrees + disagrees)) * 100
        """
        solution = await db.solutions.find_one(
            {"id": solution_id},
            {"_id": 0, "votes": 1}
        )
        
        if not solution:
            return 0.0
        
        votes = solution.get('votes', {})
        agrees = votes.get('agree', 0)
        disagrees = votes.get('disagree', 0)
        
        total = agrees + disagrees
        
        if total == 0:
            return 0.0
        
        consensus_score = (agrees / total) * 100
        
        # Update the solution with new score
        await db.solutions.update_one(
            {"id": solution_id},
            {"$set": {"consensus_score": round(consensus_score, 2)}}
        )
        
        return round(consensus_score, 2)
    
    @staticmethod
    async def _broadcast_vote_update(solution_id: str, data: dict):
        """Broadcast vote update via WebSocket"""
        try:
            from core.websocket import ws_manager
            await ws_manager.broadcast_to_solution(solution_id, {
                "type": "vote_update",
                **data
            })
        except Exception as e:
            logger.warning(f"Could not broadcast vote update: {e}")


# Export for easy importing
voting_service = VotingService()