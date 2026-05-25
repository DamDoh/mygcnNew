"""
Faceted Navigation System for Search
Provides dynamic filtering and facet counts
"""
from typing import Dict, List, Any, Optional
from core.database import db
from services.search_service import search_service
import logging

logger = logging.getLogger(__name__)


class FacetManager:
    """Manages faceted search navigation"""
    
    # Define available facets per entity type
    FACET_DEFINITIONS = {
        'users': [
            {'field': 'sector', 'type': 'string', 'label': 'Sector', 'icon': 'building'},
            {'field': 'country', 'type': 'string', 'label': 'Country', 'icon': 'globe'},
            {'field': 'trust_tier', 'type': 'string', 'label': 'Trust Tier', 'icon': 'shield'},
            {'field': 'is_verified', 'type': 'bool', 'label': 'Verified', 'icon': 'check'},
        ],
        'solutions': [
            {'field': 'sector', 'type': 'string', 'label': 'Sector', 'icon': 'tag'},
            {'field': 'status', 'type': 'string', 'label': 'Status', 'icon': 'circle'},
            {'field': 'tags', 'type': 'string[]', 'label': 'Tags', 'icon': 'hash'},
            {'field': 'is_featured', 'type': 'bool', 'label': 'Featured', 'icon': 'star'},
        ],
        'events': [
            {'field': 'event_type', 'type': 'string', 'label': 'Event Type', 'icon': 'calendar'},
            {'field': 'country', 'type': 'string', 'label': 'Location', 'icon': 'map-pin'},
            {'field': 'tags', 'type': 'string[]', 'label': 'Tags', 'icon': 'hash'},
        ],
        'posts': [
            {'field': 'tags', 'type': 'string[]', 'label': 'Hashtags', 'icon': 'hash'},
        ],
        'council_rooms': [
            {'field': 'sector', 'type': 'string', 'label': 'Sector', 'icon': 'users'},
            {'field': 'status', 'type': 'string', 'label': 'Status', 'icon': 'activity'},
        ],
        'missions': [
            {'field': 'sector', 'type': 'string', 'label': 'Sector', 'icon': 'target'},
            {'field': 'status', 'type': 'string', 'label': 'Status', 'icon': 'circle'},
            {'field': 'skills_required', 'type': 'string[]', 'label': 'Skills', 'icon': 'lightning'},
        ],
        'hubs': [
            {'field': 'sector', 'type': 'string', 'label': 'Sector', 'icon': 'network'},
            {'field': 'country', 'type': 'string', 'label': 'Country', 'icon': 'globe'},
            {'field': 'topics', 'type': 'string[]', 'label': 'Topics', 'icon': 'bookmark'},
        ]
    }
    
    @classmethod
    def get_facets_for_entity(cls, entity_type: str) -> List[Dict]:
        """Get available facets for an entity type"""
        return cls.FACET_DEFINITIONS.get(entity_type, [])
    
    @classmethod
    def get_all_facets(cls) -> Dict[str, List[Dict]]:
        """Get all available facets grouped by entity"""
        return cls.FACET_DEFINITIONS
    
    async def get_facet_counts(
        self,
        entity_type: str,
        facet_field: str,
        query: Optional[str] = None,
        current_filters: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """
        Get count of values for a specific facet field.
        Used to populate filter dropdowns with counts.
        """
        try:
            if not search_service._initialized:
                return []
            
            # Build search params for facet query
            search_params = {
                'q': query or '*',
                'per_page': 0,  # We only want facets
                'facet_by': facet_field,
            }
            
            # Build filter string
            filter_parts = ['visibility:public']
            
            if current_filters:
                for key, value in current_filters.items():
                    if key != facet_field and value:
                        if isinstance(value, list):
                            filter_parts.append(f"({key}:[{' OR '.join(value)}])")
                        else:
                            filter_parts.append(f"{key}:{value}")
            
            search_params['filter_by'] = ' && '.join(filter_parts)
            
            # Execute search with facets
            result = search_service.client.collections[entity_type].documents.search(search_params)
            
            # Format facet results
            facets = []
            if result.get('facets') and facet_field in result['facets']:
                for facet in result['facets'][facet_field]:
                    facets.append({
                        'value': facet['value'],
                        'count': facet['count'],
                        'selected': current_filters and current_filters.get(facet_field) == facet['value']
                    })
            
            return facets
            
        except Exception as e:
            logger.error(f"Facet error for {entity_type}.{facet_field}: {e}")
            return []
    
    async def get_multi_facet_counts(
        self,
        entity_type: str,
        facet_fields: List[str],
        query: Optional[str] = None,
        current_filters: Optional[Dict] = None
    ) -> Dict[str, List[Dict]]:
        """
        Get counts for multiple facet fields in one query.
        More efficient than separate queries.
        """
        try:
            if not search_service._initialized:
                return {}
            
            search_params = {
                'q': query or '*',
                'per_page': 0,
                'facet_by': ','.join(facet_fields),
            }
            
            filter_parts = ['visibility:public']
            if current_filters:
                for key, value in current_filters.items():
                    if key not in facet_fields and value:
                        if isinstance(value, list):
                            filter_parts.append(f"({key}:[{' OR '.join(value)}])")
                        else:
                            filter_parts.append(f"{key}:{value}")
            
            search_params['filter_by'] = ' && '.join(filter_parts)
            
            result = search_service.client.collections[entity_type].documents.search(search_params)
            
            facets_result = {}
            if result.get('facets'):
                for field in facet_fields:
                    if field in result['facets']:
                        facets_result[field] = [
                            {
                                'value': f['value'],
                                'count': f['count'],
                                'selected': current_filters and current_filters.get(field) == f['value']
                            }
                            for f in result['facets'][field]
                        ]
            
            return facets_result
            
        except Exception as e:
            logger.error(f"Multi-facet error: {e}")
            return {}
    
    def build_filter_string(self, filters: Dict[str, Any]) -> Optional[str]:
        """
        Build Typesense filter string from filter dict.
        Handles lists (OR), ranges, and exact matches.
        """
        if not filters:
            return None
        
        filter_parts = []
        
        for key, value in filters.items():
            if value is None or value == '':
                continue
            
            if isinstance(value, list):
                # OR condition for list values
                or_parts = [f"{key}:{v}" for v in value if v]
                if or_parts:
                    filter_parts.append(f"({' OR '.join(or_parts)})")
            elif isinstance(value, dict):
                # Range filters
                for op, val in value.items():
                    if op in ['gte', 'lte', 'gt', 'lt']:
                        filter_parts.append(f"{key}:{op}{val}")
            else:
                # Exact match
                filter_parts.append(f"{key}:{value}")
        
        return ' && '.join(filter_parts) if filter_parts else None
    
    def parse_filter_string(self, filter_str: str) -> Dict[str, Any]:
        """
        Parse Typesense filter string back to dict.
        Used for UI state management.
        """
        if not filter_str:
            return {}
        
        filters = {}
        # Simple parsing - split by && and process each part
        parts = filter_str.split(' && ')
        for part in parts:
            part = part.strip()
            if ':' in part:
                key, value = part.split(':', 1)
                # Handle OR lists
                if value.startswith('(') and ' OR ' in value:
                    values = [v.split(':')[-1] for v in value[1:-1].split(' OR ')]
                    filters[key] = values
                else:
                    filters[key] = value
        
        return filters


# Singleton
facet_manager = FacetManager()
