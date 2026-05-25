"""
Role-Based Access Control for Search
Filters results based on user roles and permissions
"""
from typing import Dict, List, Optional
from core.database import db
import logging

logger = logging.getLogger(__name__)


class SearchRBAC:
    """RBAC filter for search results"""
    
    # Entity types that support hub-private visibility
    HUB_RESTRICTED_TYPES = {'solutions', 'events', 'missions', 'posts'}
    
    # Entity types that support member-only visibility
    MEMBER_ONLY_TYPES = {'council_rooms', 'hubs'}
    
    @classmethod
    async def apply_visibility_filters(
        cls,
        user_id: Optional[str],
        entity_type: str,
        base_filter: Optional[Dict] = None
    ) -> Dict:
        """
        Apply RBAC-based visibility filters.
        
        Rules:
        - Anonymous: only public
        - Regular user: public + hub-private for their hubs
        - Premium members: public + hub-private + member-only for joined
        - Admins: all visibility levels
        """
        if base_filter is None:
            base_filter = {}
        
        # No user - only public
        if not user_id:
            return {**base_filter, 'visibility': 'public'}
        
        try:
            # Check if user is admin
            is_admin = await cls._is_admin(user_id)
            
            # Admin bypass
            if is_admin:
                return base_filter  # Admin sees everything
            
            # Check for premium/member roles
            is_premium = await cls._is_premium(user_id)
            
            # Build OR filter for visibility
            visibility_conditions = [{'visibility': 'public'}]
            
            # Add hub-private for entities that support it
            if entity_type in cls.HUB_RESTRICTED_TYPES:
                user_hub_ids = await cls._get_user_hub_ids(user_id)
                if user_hub_ids:
                    visibility_conditions.append({
                        'visibility': 'hub-private',
                        'hub_id': {'$in': user_hub_ids}
                    })
            
            # Add member-only for specific entity types
            if entity_type in cls.MEMBER_ONLY_TYPES:
                if is_premium:
                    # Premium members can see member-only content
                    visibility_conditions.append({'visibility': 'member-only'})
                # Also check if user is specifically a member
                user_memberships = await cls._get_user_memberships(user_id, entity_type)
                if user_memberships:
                    visibility_conditions.append({
                        'visibility': 'member-only',
                        '_id': {'$in': user_memberships}
                    })
            
            # Combine with base filter
            if visibility_conditions:
                if base_filter:
                    return {**base_filter, '$or': visibility_conditions}
                else:
                    return {'$or': visibility_conditions}
            else:
                return base_filter
            
        except Exception as e:
            logger.error(f"RBAC filter error: {e}")
            return {**base_filter, 'visibility': 'public'}
    
    @staticmethod
    async def _is_admin(user_id: str) -> bool:
        """Check if user is an admin"""
        try:
            admin = await db.admin_accounts.find_one({'user_id': user_id})
            return admin is not None
        except:
            return False
    
    @staticmethod
    async def _is_premium(user_id: str) -> bool:
        """Check if user has premium membership (council/gold)"""
        try:
            user = await db.users.find_one({'id': user_id}, {'membership_tier': 1})
            if user:
                tier = user.get('membership_tier', 'bronze')
                return tier in ['council', 'gold']
            return False
        except:
            return False
    
    @staticmethod
    async def _get_user_hub_ids(user_id: str) -> List[str]:
        """Get list of hub IDs user is a member of"""
        try:
            memberships = await db.hub_members.find(
                {'user_id': user_id, 'status': 'active'},
                {'hub_id': 1}
            ).to_list(None)
            return [m['hub_id'] for m in memberships if 'hub_id' in m]
        except:
            return []
    
    @staticmethod
    async def _get_user_memberships(user_id: str, entity_type: str) -> List[str]:
        """Get IDs of entities user is a direct member of"""
        try:
            if entity_type == 'council_rooms':
                memberships = await db.council_room_members.find(
                    {'user_id': user_id, 'status': 'active'},
                    {'room_id': 1}
                ).to_list(None)
                return [m['room_id'] for m in memberships if 'room_id' in m]
            elif entity_type == 'hubs':
                memberships = await db.hub_members.find(
                    {'user_id': user_id, 'status': 'active'},
                    {'hub_id': 1}
                ).to_list(None)
                return [m['hub_id'] for m in memberships if 'hub_id' in m]
        except:
            pass
        return []
    
    @classmethod
    def can_access_entity(
        cls,
        user_id: Optional[str],
        entity_type: str,
        entity: Dict
    ) -> bool:
        """
        Check if user can access a specific entity.
        Used for result-level filtering.
        """
        visibility = entity.get('visibility', 'public')
        
        # Public is always accessible
        if visibility == 'public':
            return True
        
        # No user can't access non-public
        if not user_id:
            return False
        
        # Admin can access everything
        # Note: This is sync check, so we assume admin status is known
        # In practice, this should be cached or passed in
        if entity.get('_user_is_admin'):
            return True
        
        # Check hub-private
        if visibility == 'hub-private':
            user_hub_ids = entity.get('_user_hub_ids', [])
            return entity.get('hub_id') in user_hub_ids
        
        # Check member-only
        if visibility == 'member-only':
            user_memberships = entity.get('_user_memberships', [])
            return entity.get('id') in user_memberships
        
        return False


# Singleton
search_rbac = SearchRBAC()
