"""
Personalized Search Ranking
Boosts results based on user behavior, connections, and preferences
"""
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from collections import defaultdict

from core.database import db
from core.cache import redis_client
import json
import logging

logger = logging.getLogger(__name__)


class PersonalizationEngine:
    """Personalizes search results based on user context"""
    
    def __init__(self):
        self._cache = {}
        self._cache_ttl = 300  # 5 minutes
    
    async def get_user_profile(self, user_id: str) -> Optional[Dict]:
        """Get user profile for personalization context"""
        try:
            profile = await db.users.find_one({'_id': user_id})
            if profile:
                return {
                    'sector': profile.get('sector'),
                    'country': profile.get('country'),
                    'skills': profile.get('skills', []),
                    'hubs': await self._get_user_hubs(user_id),
                    'connections': await self._get_user_connections(user_id)
                }
        except Exception as e:
            logger.error(f"Error getting user profile: {e}")
        return None
    
    async def _get_user_hubs(self, user_id: str) -> List[str]:
        """Get list of hub IDs user is member of"""
        try:
            memberships = await db.hub_members.find(
                {'user_id': user_id, 'status': 'active'}
            ).to_list(None)
            return [m['hub_id'] for m in memberships]
        except:
            return []
    
    async def _get_user_connections(self, user_id: str) -> List[str]:
        """Get list of accepted connection IDs"""
        try:
            connections = await db.connections.find({
                '$or': [
                    {'user_id': user_id, 'status': 'accepted'},
                    {'connection_id': user_id, 'status': 'accepted'}
                ]
            }).to_list(None)
            ids = []
            for c in connections:
                ids.append(c.get('connection_id') if c.get('user_id') == user_id else c.get('user_id'))
            return ids
        except:
            return []
    
    async def calculate_boost(
        self,
        document: Dict,
        user_context: Optional[Dict],
        user_id: str
    ) -> float:
        """
        Calculate personalization boost score (0-20 range).
        
        Factors:
        - Connection match: +10
        - Shared hub: +5
        - Skills match: 0-5 based on overlap
        - Sector match: +3
        - Past interaction: 0.5-2.5 based on action
        - Geographic proximity: +2
        """
        boost = 0.0
        entity_type = document.get('entity_type')
        
        if not user_context:
            return boost
        
        try:
            # 1. Connection boost (users only)
            if entity_type == 'users':
                if document.get('id') in user_context.get('connections', []):
                    boost += 10.0
            
            # 2. Shared hub boost
            if 'hub_id' in document:
                if document['hub_id'] in user_context.get('hubs', []):
                    boost += 5.0
            
            # 3. Skills match (solutions/missions)
            if entity_type in ['solutions', 'missions']:
                required_skills = set(document.get('skills_required', []))
                user_skills = set(user_context.get('skills', []))
                if required_skills and user_skills:
                    overlap = len(required_skills & user_skills) / len(required_skills)
                    boost += overlap * 5.0
            
            # 4. Sector preference
            if document.get('sector') == user_context.get('sector'):
                boost += 3.0
            
            # 5. Geographic proximity
            if document.get('country') == user_context.get('country'):
                boost += 2.0
            
            # 6. Past interactions
            interaction_score = await self._get_interaction_score(user_id, document)
            boost += interaction_score
            
        except Exception as e:
            logger.error(f"Personalization calculation error: {e}")
        
        return boost
    
    async def _get_interaction_score(self, user_id: str, document: Dict) -> float:
        """Get score based on user's past interactions with similar content"""
        try:
            entity_type = document.get('entity_type')
            doc_id = document.get('id')
            
            # Check for past interactions
            interaction = await db.user_interactions.find_one({
                'user_id': user_id,
                'target_type': entity_type,
                'target_id': doc_id
            })
            
            if not interaction:
                # Check for interactions with similar content (same author/hub)
                similar_score = await self._get_similar_interaction_score(user_id, document)
                return similar_score
            
            action = interaction.get('action', 'view')
            recency = interaction.get('timestamp', datetime.utcnow())
            
            # Base weights by action
            weights = {
                'view': 1.0,
                'like': 2.0,
                'comment': 3.0,
                'bookmark': 4.0,
                'collaborate': 5.0,
                'vote': 3.0
            }
            
            base_score = weights.get(action, 0) * 0.5
            
            # Recency decay (newer interactions matter more)
            if isinstance(recency, str):
                recency = datetime.fromisoformat(recency.replace('Z', '+00:00'))
            hours_old = (datetime.utcnow() - recency).total_seconds() / 3600
            decay = max(0.5, 1.0 - (hours_old / 168))  # 1 week half-life
            
            return base_score * decay
            
        except Exception as e:
            logger.error(f"Interaction score error: {e}")
            return 0.0
    
    async def _get_similar_interaction_score(self, user_id: str, document: Dict) -> float:
        """Get score based on interactions with similar content"""
        try:
            # Check interactions with same author
            if 'author_name' in document or 'organizer_name' in document:
                author_name = document.get('author_name') or document.get('organizer_name')
                if author_name:
                    # Find other content by same author that user interacted with
                    similar = await db.user_interactions.find({
                        'user_id': user_id,
                        'target_author': author_name
                    }).sort('timestamp', -1).limit(1).to_list(1)
                    if similar:
                        return 1.0  # Small boost for familiar author
            
            # Check interactions with same hub
            if 'hub_id' in document:
                hub_interactions = await db.user_interactions.find({
                    'user_id': user_id,
                    'target_hub_id': document['hub_id']
                }).count()
                if hub_interactions > 0:
                    return hub_interactions * 0.2  # Small boost per interaction
            
        except Exception as e:
            logger.error(f"Similar interaction error: {e}")
        
        return 0.0
    
    async def record_interaction(
        self,
        user_id: str,
        target_type: str,
        target_id: str,
        action: str,
        metadata: Optional[Dict] = None
    ):
        """Record user interaction for future personalization"""
        try:
            interaction = {
                'user_id': user_id,
                'target_type': target_type,
                'target_id': target_id,
                'action': action,
                'timestamp': datetime.utcnow(),
                'metadata': metadata or {}
            }
            
            await db.user_interactions.insert_one(interaction)
            
            # Update cache
            cache_key = f"personalization:{user_id}"
            if redis_client:
                await redis_client.delete(cache_key)
                
        except Exception as e:
            logger.error(f"Failed to record interaction: {e}")


# Singleton
personalization_engine = PersonalizationEngine()
