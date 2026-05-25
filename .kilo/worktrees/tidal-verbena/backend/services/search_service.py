"""
GCN Universal Search Service
Enterprise-grade search using Typesense
Built for production scale with fuzzy matching, typo tolerance, and relevance scoring
"""
import os
import logging
import json
import hashlib
from typing import Optional, List, Dict, Any
from datetime import datetime

import typesense
from typesense.exceptions import ObjectNotFound, ObjectAlreadyExists

from core.config import settings
from core.cache import redis_client

logger = logging.getLogger(__name__)


class SearchService:
    """
    Universal search service for GCN platform.
    Provides search across all entity types with enterprise-grade features.
    """
    
    def __init__(self):
        self.client = None
        self.api_key = os.getenv("TYPESENSE_API_KEY", "gcn_typesense_key_2024")
        self.host = os.getenv("TYPESENSE_HOST", "typesense")
        self.port = os.getenv("TYPESENSE_PORT", "8108")
        self.protocol = os.getenv("TYPESENSE_PROTOCOL", "http")
        self._initialized = False
        # Circuit breaker state
        self.circuit_failures = 0
        self.circuit_open_until = 0
        self.circuit_threshold = 3  # Open after 3 consecutive failures
        self.circuit_timeout = 60  # 60 second cooldown
    
    async def initialize(self):
        """Initialize Typesense client and create schemas"""
        try:
            self.client = typesense.Client({
                'api_key': self.api_key,
                'host': self.host,
                'port': self.port,
                'protocol': self.protocol,
                'connection_timeout': 30
            })
            # Create schemas for all entity types
            await self._create_schemas()
            self._initialized = True
            logger.info("SearchService initialized with Typesense")
        except Exception as e:
            logger.warning(f"Typesense not available, search will use fallback: {e}")
            self._initialized = False
    
    async def _create_schemas(self):
        """Create search schemas for all entity types"""
        schemas = {
            # Users collection schema
            'users': {
                'name': 'users',
                'fields': [
                    {'name': 'id', 'type': 'string'},
                    {'name': 'entity_type', 'type': 'string', 'facet': True},
                    {'name': 'display_name', 'type': 'string', 'weight': 10},
                    {'name': 'username', 'type': 'string', 'weight': 9},
                    {'name': 'bio', 'type': 'string', 'weight': 5},
                    {'name': 'skills', 'type': 'string[]', 'weight': 7},
                    {'name': 'job_title', 'type': 'string', 'weight': 6},
                    {'name': 'organisation', 'type': 'string', 'weight': 6},
                    {'name': 'country', 'type': 'string', 'weight': 3, 'facet': True},
                    {'name': 'sector', 'type': 'string', 'weight': 4, 'facet': True},
                    {'name': 'trust_tier', 'type': 'string', 'facet': True},
                    {'name': 'is_verified', 'type': 'bool'},
                    {'name': 'avatar_url', 'type': 'string'},
                    {'name': 'profile_url', 'type': 'string'},
                    {'name': 'visibility', 'type': 'string', 'facet': True},
                    {'name': 'connections_count', 'type': 'int64'},
                    {'name': 'ngrams', 'type': 'string[]', 'weight': 3},
                    {'name': 'phonetic', 'type': 'string[]', 'weight': 2},
                    {'name': 'indexed_at', 'type': 'int64'}
                ],
                'default_sorting_field': 'connections_count'
            },
            
            # Solutions collection schema
            'solutions': {
                'name': 'solutions',
                'fields': [
                    {'name': 'id', 'type': 'string'},
                    {'name': 'entity_type', 'type': 'string', 'facet': True},
                    {'name': 'title', 'type': 'string', 'weight': 10},
                    {'name': 'excerpt', 'type': 'string', 'weight': 7},
                    {'name': 'tags', 'type': 'string[]', 'weight': 8, 'facet': True},
                    {'name': 'author_name', 'type': 'string', 'weight': 5},
                    {'name': 'hub_name', 'type': 'string', 'weight': 4},
                    {'name': 'mission_title', 'type': 'string', 'weight': 4},
                    {'name': 'status', 'type': 'string', 'facet': True},
                    {'name': 'vote_count', 'type': 'int64'},
                    {'name': 'comment_count', 'type': 'int64'},
                    {'name': 'is_featured', 'type': 'bool'},
                    {'name': 'visibility', 'type': 'string', 'facet': True},
                    {'name': 'sector', 'type': 'string', 'facet': True},
                    {'name': 'hub_id', 'type': 'string'},
                    {'name': 'published_at', 'type': 'int64'},
                    {'name': 'ngrams', 'type': 'string[]', 'weight': 3},
                    {'name': 'phonetic', 'type': 'string[]', 'weight': 2},
                    {'name': 'indexed_at', 'type': 'int64'}
                ],
                'default_sorting_field': 'vote_count'
            },
            
            # Missions collection schema
            'missions': {
                'name': 'missions',
                'fields': [
                    {'name': 'id', 'type': 'string'},
                    {'name': 'entity_type', 'type': 'string', 'facet': True},
                    {'name': 'title', 'type': 'string', 'weight': 10},
                    {'name': 'description', 'type': 'string', 'weight': 7},
                    {'name': 'skills_required', 'type': 'string[]', 'weight': 8, 'facet': True},
                    {'name': 'status', 'type': 'string', 'facet': True},
                    {'name': 'hub_name', 'type': 'string', 'weight': 4},
                    {'name': 'country', 'type': 'string', 'weight': 3, 'facet': True},
                    {'name': 'contributors_count', 'type': 'int64'},
                    {'name': 'visibility', 'type': 'string', 'facet': True},
                    {'name': 'deadline', 'type': 'int64'},
                    {'name': 'ngrams', 'type': 'string[]', 'weight': 3},
                    {'name': 'phonetic', 'type': 'string[]', 'weight': 2},
                    {'name': 'indexed_at', 'type': 'int64'}
                ],
                'default_sorting_field': 'contributors_count'
            },
            
            # Hubs collection schema
            'hubs': {
                'name': 'hubs',
                'fields': [
                    {'name': 'id', 'type': 'string'},
                    {'name': 'entity_type', 'type': 'string', 'facet': True},
                    {'name': 'name', 'type': 'string', 'weight': 10},
                    {'name': 'description', 'type': 'string', 'weight': 7},
                    {'name': 'topics', 'type': 'string[]', 'weight': 8, 'facet': True},
                    {'name': 'members_count', 'type': 'int64'},
                    {'name': 'country', 'type': 'string', 'weight': 3, 'facet': True},
                    {'name': 'sector', 'type': 'string', 'facet': True},
                    {'name': 'visibility', 'type': 'string', 'facet': True},
                    {'name': 'ngrams', 'type': 'string[]', 'weight': 3},
                    {'name': 'phonetic', 'type': 'string[]', 'weight': 2},
                    {'name': 'indexed_at', 'type': 'int64'}
                ],
                'default_sorting_field': 'members_count'
            },
            
            # Events collection schema
            'events': {
                'name': 'events',
                'fields': [
                    {'name': 'id', 'type': 'string'},
                    {'name': 'entity_type', 'type': 'string', 'facet': True},
                    {'name': 'title', 'type': 'string', 'weight': 10},
                    {'name': 'description', 'type': 'string', 'weight': 7},
                    {'name': 'location_name', 'type': 'string', 'weight': 4},
                    {'name': 'organizer_name', 'type': 'string', 'weight': 5},
                    {'name': 'tags', 'type': 'string[]', 'weight': 8, 'facet': True},
                    {'name': 'event_type', 'type': 'string', 'facet': True},
                    {'name': 'country', 'type': 'string', 'weight': 3, 'facet': True},
                    {'name': 'starts_at', 'type': 'int64'},
                    {'name': 'attendees_count', 'type': 'int64'},
                    {'name': 'visibility', 'type': 'string', 'facet': True},
                    {'name': 'ngrams', 'type': 'string[]', 'weight': 3},
                    {'name': 'phonetic', 'type': 'string[]', 'weight': 2},
                    {'name': 'indexed_at', 'type': 'int64'}
                ],
                'default_sorting_field': 'starts_at'
            },
            
            # Council Rooms collection schema
            'council_rooms': {
                'name': 'council_rooms',
                'fields': [
                    {'name': 'id', 'type': 'string'},
                    {'name': 'entity_type', 'type': 'string', 'facet': True},
                    {'name': 'title', 'type': 'string', 'weight': 10},
                    {'name': 'description', 'type': 'string', 'weight': 7},
                    {'name': 'topic', 'type': 'string', 'weight': 8},
                    {'name': 'sector', 'type': 'string', 'facet': True},
                    {'name': 'status', 'type': 'string', 'facet': True},
                    {'name': 'participants_count', 'type': 'int64'},
                    {'name': 'visibility', 'type': 'string', 'facet': True},
                    {'name': 'ngrams', 'type': 'string[]', 'weight': 3},
                    {'name': 'phonetic', 'type': 'string[]', 'weight': 2},
                    {'name': 'indexed_at', 'type': 'int64'}
                ],
                'default_sorting_field': 'participants_count'
            },
            
            # Posts collection schema
            'posts': {
                'name': 'posts',
                'fields': [
                    {'name': 'id', 'type': 'string'},
                    {'name': 'entity_type', 'type': 'string', 'facet': True},
                    {'name': 'title', 'type': 'string', 'weight': 10},
                    {'name': 'excerpt', 'type': 'string', 'weight': 7},
                    {'name': 'author_name', 'type': 'string', 'weight': 5},
                    {'name': 'tags', 'type': 'string[]', 'weight': 8, 'facet': True},
                    {'name': 'likes_count', 'type': 'int64'},
                    {'name': 'comments_count', 'type': 'int64'},
                    {'name': 'visibility', 'type': 'string', 'facet': True},
                    {'name': 'created_at', 'type': 'int64'},
                    {'name': 'ngrams', 'type': 'string[]', 'weight': 3},
                    {'name': 'phonetic', 'type': 'string[]', 'weight': 2},
                    {'name': 'indexed_at', 'type': 'int64'}
                ],
                'default_sorting_field': 'created_at'
            },
            
            # Tags collection schema
            'tags': {
                'name': 'tags',
                'fields': [
                    {'name': 'id', 'type': 'string'},
                    {'name': 'entity_type', 'type': 'string', 'facet': True},
                    {'name': 'name', 'type': 'string', 'weight': 10},
                    {'name': 'category', 'type': 'string', 'facet': True},
                    {'name': 'usage_count', 'type': 'int64'},
                    {'name': 'ngrams', 'type': 'string[]', 'weight': 3},
                    {'name': 'phonetic', 'type': 'string[]', 'weight': 2},
                    {'name': 'indexed_at', 'type': 'int64'}
                ],
                'default_sorting_field': 'usage_count'
            },
            
            # Organisations collection schema
            'organisations': {
                'name': 'organisations',
                'fields': [
                    {'name': 'id', 'type': 'string'},
                    {'name': 'entity_type', 'type': 'string', 'facet': True},
                    {'name': 'name', 'type': 'string', 'weight': 10},
                    {'name': 'description', 'type': 'string', 'weight': 7},
                    {'name': 'industry', 'type': 'string', 'weight': 6, 'facet': True},
                    {'name': 'country', 'type': 'string', 'weight': 3, 'facet': True},
                    {'name': 'size', 'type': 'string', 'facet': True},
                    {'name': 'visibility', 'type': 'string', 'facet': True},
                    {'name': 'ngrams', 'type': 'string[]', 'weight': 3},
                    {'name': 'phonetic', 'type': 'string[]', 'weight': 2},
                    {'name': 'indexed_at', 'type': 'int64'}
                ],
                'default_sorting_field': 'name'
            }
        }
        
        for schema in schemas.values():
            try:
                self.client.collections.create(schema)
                logger.info(f"  Created collection: {schema['name']}")
            except ObjectAlreadyExists:
                logger.debug(f"  Collection already exists: {schema['name']}")
            except Exception as e:
                logger.warning(f"  Could not create {schema['name']}: {e}")
    
    def _get_cache_key(self, query: str, entities: List = None, filters: Dict = None, sort: str = 'relevance', page: int = 1) -> str:
        """Generate cache key for search query"""
        key_parts = [query, str(entities), str(sorted(filters.items())) if filters else '', sort, str(page)]
        key_str = '|'.join(key_parts)
        return f"search:{hashlib.sha256(key_str.encode()).hexdigest()[:16]}"
    
    async def _get_cached_results(self, cache_key: str) -> Optional[Dict]:
        """Get cached search results"""
        try:
            if redis_client:
                cached = await redis_client.get(cache_key)
                if cached:
                    return json.loads(cached)
        except:
            pass
        return None
    
    async def _set_cached_results(self, cache_key: str, results: Dict, ttl: int = 300):
        """Cache search results (default 5 minutes)"""
        try:
            if redis_client:
                await redis_client.setex(cache_key, ttl, json.dumps(results))
        except:
            pass
    
    async def _search_mongodb_fallback(
        self,
        query: str,
        entities: Optional[List[str]] = None,
        filters: Optional[Dict[str, Any]] = None,
        sort: str = "relevance",
        page: int = 1,
        per_page: int = 20,
        requester_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        MongoDB fallback search when Typesense is unavailable.
        Uses $text search where available, regex as last resort.
        """
        logger.info(f"Using MongoDB fallback for query: {query}")
        all_results = []
        entity_counts = {}
        
        search_collections = entities if entities else [
            'users', 'solutions', 'missions', 'hubs', 'events',
            'council_rooms', 'posts', 'tags', 'organisations'
        ]
        
        for collection in search_collections:
            try:
                # Use collection-specific search logic
                items = await self._search_collection_mongo(
                    collection, query, filters, sort, page, per_page
                )
                if items:
                    entity_counts[collection] = len(items)
                    all_results.extend(items)
            except Exception as e:
                logger.debug(f"MongoDB search error for {collection}: {e}")
        
        # Sort results
        if sort == "newest":
            all_results.sort(key=lambda x: x.get('indexed_at', 0), reverse=True)
        elif sort == "most_voted":
            all_results.sort(key=lambda x: x.get('vote_count', 0), reverse=True)
        else:
            # relevance - use score if available, otherwise keep order
            all_results.sort(key=lambda x: x.get('score', 0), reverse=True)
        
        # Paginate
        start = (page - 1) * per_page
        end = start + per_page
        paginated_results = all_results[start:end]
        
        return {
            'query': query,
            'total_results': len(all_results),
            'search_time_ms': 0,
            'page': page,
            'per_page': per_page,
            'total_pages': (len(all_results) + per_page - 1) // per_page,
            'entity_counts': entity_counts,
            'results': paginated_results,
            'facets': {},
            'from_fallback': True
        }
    
    async def _search_collection_mongo(
        self,
        collection: str,
        query: str,
        filters: Optional[Dict],
        sort: str,
        page: int,
        per_page: int
    ) -> List[Dict]:
        """Search a single collection using MongoDB"""
        from core.database import db
        
        # Build base query with visibility filter
        base_filter = {"visibility": "public"}
        
        # Add custom filters
        if filters:
            for key, value in filters.items():
                if isinstance(value, list):
                    base_filter[key] = {"$in": value}
                else:
                    base_filter[key] = value
        
        # Try text search first if text index exists
        text_fields = {
            'users': ['display_name', 'username', 'bio', 'skills', 'job_title', 'organisation'],
            'solutions': ['title', 'excerpt', 'tags'],
            'posts': ['content', 'hashtags'],
            'hubs': ['name', 'description'],
            'events': ['title', 'description', 'location'],
            'council_rooms': ['title', 'description'],
            'missions': ['title', 'description'],
            'organisations': ['name', 'description'],
            'tags': ['name']
        }
        
        fields = text_fields.get(collection, [])
        if fields:
            # Use $text search
            pipeline = [
                {"$match": base_filter},
                {"$match": {
                    "$text": {"$search": query}
                }},
                {"$addFields": {
                    "score": {"$meta": "textScore"}
                }},
                {"$sort": {"score": -1}},
                {"$skip": (page - 1) * per_page},
                {"$limit": per_page}
            ]
        else:
            # Fallback to regex search (less efficient)
            regex_query = {"$regex": query, "$options": "i"}
            or_conditions = []
            if collection == 'users':
                or_conditions = [
                    {"display_name": regex_query},
                    {"username": regex_query},
                    {"bio": regex_query}
                ]
            elif collection == 'solutions':
                or_conditions = [
                    {"title": regex_query},
                    {"excerpt": regex_query}
                ]
            elif collection == 'posts':
                or_conditions = [{"content": regex_query}]
            
            pipeline = [
                {"$match": {**base_filter, "$or": or_conditions}},
                {"$skip": (page - 1) * per_page},
                {"$limit": per_page}
            ]
        
        try:
            collection_obj = getattr(db, collection)
            results = await collection_obj.aggregate(pipeline).to_list(length=per_page)
            return results
        except Exception as e:
            logger.debug(f"MongoDB search failed for {collection}: {e}")
            return []
    
    async def search(
        self,
        query: str,
        entities: Optional[List[str]] = None,
        filters: Optional[Dict[str, Any]] = None,
        sort: str = "relevance",
        page: int = 1,
        per_page: int = 20,
        requester_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Universal search across all entity types.
        With caching for popular queries.
        
        Args:
            query: Raw search string from user
            entities: Filter to specific types ['user','solution',...]
            filters: Secondary filters {country, skills, status, dateRange}
            sort: 'relevance' | 'newest' | 'most_voted' | 'most_active'
            page: Page number (1-indexed)
            per_page: Results per page (max 50)
            requester_id: Current user ID for visibility filtering
        
        Returns:
            SearchResults with result count, items, facets
        """
        # Check cache for first page of popular queries (even for authenticated users)
        # This significantly improves performance for common searches
        cache_key = None
        if page == 1:
            cache_key = self._get_cache_key(query, entities, filters, sort, page)
            cached = await self._get_cached_results(cache_key)
            if cached:
                cached['from_cache'] = True
                return cached
        
        # Check circuit breaker
        import time
        now = time.time()
        if self.circuit_open_until > now:
            logger.warning("Circuit breaker open, using MongoDB fallback")
            return await self._search_mongodb_fallback(
                query, entities, filters, sort, page, per_page, requester_id
            )
        
        if not self._initialized:
            # Typesense not initialized, use MongoDB fallback
            return await self._search_mongodb_fallback(
                query, entities, filters, sort, page, per_page, requester_id
            )
        
        try:
            # Build filter string for visibility
            # CRITICAL: Always filter to public content for both authenticated and anonymous users
            # Hub-specific filtering would require looking up user's hub memberships
            filter_parts = []
            filter_parts.append("visibility:public")
            
            # Add custom filters
            if filters:
                for key, value in filters.items():
                    if isinstance(value, list):
                        filter_parts.append(f"({key}:[{(' OR ').join(value)}])")
                    elif value:
                        filter_parts.append(f"{key}:{value}")
            
            filter_str = " && ".join(filter_parts) if filter_parts else None
            
            # Build search parameters
            search_params = {
                'q': query,
                'per_page': min(per_page, 50),
                'page': page,
                'typo_tokens_threshold': 1,  # Enable typo tolerance
                'pinned_hits': None,
                'include_fields': '$everything',
                'exhaustive_search': True,
                # Enable phonetic search for typo tolerance on names and words
                '_phonetic': True,
                # Enable highlighting for search term highlighting in results
                'highlight_fields': 'title,display_name,name,excerpt,description,bio',
                'highlight_prefix': '<mark>',
                'highlight_suffix': '</mark>'
            }
            
            if filter_str:
                search_params['filter_by'] = filter_str
            
            # If specific entities requested, search each collection
            if entities and len(entities) == 1:
                # Single entity - search directly
                collection = entities[0]
                results = self.client.collections[collection].documents.search(search_params)
                return self._format_single_results(collection, results, query)
            
            # Multi-entity or all - search across collections
            all_results = []
            entity_counts = {}
            
            search_collections = entities if entities else [
                'users', 'solutions', 'missions', 'hubs', 'events',
                'council_rooms', 'posts', 'tags', 'organisations'
            ]
            
            for collection in search_collections:
                try:
                    collection_results = self.client.collections[collection].documents.search(search_params)
                    items = self._format_results(collection, collection_results.get('hits', []))
                    entity_counts[collection] = collection_results.get('found_docs', 0)
                    all_results.extend(items)
                except Exception as e:
                    logger.debug(f"Search error for {collection}: {e}")
            
            # Sort combined results by score
            if sort == "newest":
                all_results.sort(key=lambda x: x.get('indexed_at', 0), reverse=True)
            elif sort == "most_voted":
                all_results.sort(key=lambda x: x.get('vote_count', 0), reverse=True)
            else:  # relevance - already sorted by Typesense
                all_results.sort(key=lambda x: x.get('score', 0), reverse=True)
            
            # Paginate
            start = (page - 1) * per_page
            end = start + per_page
            paginated_results = all_results[start:end]
            
            # Reset circuit breaker on success
            self.circuit_failures = 0
            
            return {
                'query': query,
                'total_results': len(all_results),
                'search_time_ms': 0,  # Typesense doesn't return this
                'page': page,
                'per_page': per_page,
                'total_pages': (len(all_results) + per_page - 1) // per_page,
                'entity_counts': entity_counts,
                'results': paginated_results,
                'facets': {}  # Typesense facets
            }
            
        except Exception as e:
            # CRITICAL: Log with full context for debugging
            logger.error(
                f"Search error for query '{query}': {e}",
                extra={
                    'query': query,
                    'entities': entities,
                    'filters': filters,
                    'sort': sort,
                    'page': page,
                    'per_page': per_page,
                    'requester_id': requester_id[:8] + '...' if requester_id else None
                }
            )
            # Increment circuit breaker failure count
            self.circuit_failures += 1
            if self.circuit_failures >= self.circuit_threshold:
                self.circuit_open_until = now + self.circuit_timeout
                logger.error(f"Circuit breaker opened for {self.circuit_timeout}s")
            
            # Return error (no fallback here - fallback already attempted via _initialized check)
            return {"error": str(e), "results": [], "total_results": 0}
    
    def _format_single_results(self, collection: str, results: Dict, query: str) -> Dict:
        """Format results from a single collection"""
        items = self._format_results(collection, results.get('hits', []))
        return {
            'query': query,
            'total_results': results.get('found_docs', 0),
            'search_time_ms': 0,
            'page': results.get('page', 1),
            'per_page': results.get('per_page', 20),
            'total_pages': (results.get('found_docs', 0) + results.get('per_page', 20) - 1) // results.get('per_page', 20),
            'entity_counts': {collection: results.get('found_docs', 0)},
            'results': items,
            'facets': results.get('facets', {})
        }
    
    def _format_results(self, collection: str, hits: List[Dict]) -> List[Dict]:
        """Format search hits into result items with highlighting support"""
        results = []
        for hit in hits:
            doc = hit.get('document', {})
            
            # Extract highlighting if present
            highlighted_title = None
            highlighted_excerpt = None
            if hit.get('hits'):
                for h in hit['hits']:
                    if h.get('field') in ['title', 'display_name', 'name']:
                        highlighted_title = h.get('snippet')
                    if h.get('field') in ['excerpt', 'description', 'bio']:
                        highlighted_excerpt = h.get('snippet')
            
            # Check for highlighting in top-level document
            if doc.get('_highlight'):
                highlighted_title = highlighted_title or doc.get('_highlight', {}).get('title') or doc.get('_highlight', {}).get('display_name')
                highlighted_excerpt = highlighted_excerpt or doc.get('_highlight', {}).get('excerpt') or doc.get('_highlight', {}).get('description')
            
            results.append({
                'id': doc.get('id'),
                'entity_type': collection,
                'score': hit.get('score', 0),
                'title': highlighted_title or doc.get('title') or doc.get('name') or doc.get('display_name'),
                'excerpt': highlighted_excerpt or doc.get('excerpt') or doc.get('description') or doc.get('bio', '')[:100],
                'url': doc.get('profile_url') or f"/{collection}/{doc.get('id')}",
                'image_url': doc.get('avatar_url') or doc.get('cover_image'),
                'metadata': {
                    'author_name': doc.get('author_name'),
                    'hub_name': doc.get('hub_name'),
                    'vote_count': doc.get('vote_count'),
                    'connections_count': doc.get('connections_count'),
                    'status': doc.get('status'),
                    'published_at': doc.get('published_at'),
                    'indexed_at': doc.get('indexed_at')
                }
            })
        return results
    
    async def autocomplete(
        self,
        prefix: str,
        requester_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Typeahead autocomplete - returns top 5 suggestions per entity type.
        Must respond in <100ms. Uses prefix matching.
        
        Args:
            prefix: Partial search string (min 2 chars)
            requester_id: For visibility filtering
        
        Returns:
            AutocompleteResults grouped by entity type
        """
        if not self._initialized or len(prefix) < 2:
            return {"suggestions": []}
        
        try:
            search_params = {
                'q': prefix,
                'per_page': 5,
                'typo_tokens_threshold': 0,  # Exact prefix match for autocomplete
                '_phonetic': True,  # Enable phonetic matching for names
            }
            
            # Filter to public only for autocomplete
            search_params['filter_by'] = 'visibility:public'
            
            suggestions = {}
            
            # Search top collections for autocomplete
            for collection in ['users', 'solutions', 'events', 'missions', 'hubs']:
                try:
                    results = self.client.collections[collection].documents.search(search_params)
                    suggestions[collection] = [
                        {
                            'type': collection,
                            'text': doc.get('title') or doc.get('name') or doc.get('display_name'),
                            'url': f"/{collection}/{doc.get('id')}"
                        }
                        for doc in results.get('hits', [])[:3]
                    ]
                except:
                    pass
            
            return {"suggestions": suggestions}
            
        except Exception as e:
            logger.error(f"Autocomplete error: {e}")
            return {"suggestions": {}}
    
    async def index_document(self, collection: str, document: Dict) -> bool:
        """
        Add or update a document in the search index.
        
        Args:
            collection: Entity type collection name
            document: Document to index
        
        Returns:
            True if successful
        """
        if not self._initialized:
            return False
        
        try:
            # Add indexed_at timestamp
            document['indexed_at'] = int(datetime.utcnow().timestamp())
            document['entity_type'] = collection
            
            self.client.collections[collection].documents.upsert(
                document.get('id', document.get('_id')),
                document
            )
            logger.debug(f"Indexed document in {collection}: {document.get('id')}")
            return True
        except Exception as e:
            logger.error(f"Index error for {collection}: {e}")
            return False
    
    async def delete_document(self, collection: str, doc_id: str) -> bool:
        """
        Remove a document from the search index.
        
        Args:
            collection: Entity type
            doc_id: Document ID to remove
        
        Returns:
            True if successful
        """
        if not self._initialized:
            return False
        
        try:
            self.client.collections[collection].documents[doc_id].delete()
            logger.debug(f"Deleted document from {collection}: {doc_id}")
            return True
        except ObjectNotFound:
            return True  # Already deleted
        except Exception as e:
            logger.error(f"Delete error for {collection}: {e}")
            return False
    
    async def suggest_correction(self, query: str) -> Optional[str]:
        """
        Spelling correction - return corrected query if original has no/few results.
        
        Args:
            query: Original search query
        
        Returns:
            Corrected query or None
        """
        # Typesense handles typo tolerance automatically
        # This is a placeholder for explicit spell-check feature
        return None
    
    async def log_search(
        self,
        query: str,
        requester_id: str,
        result_count: int,
        filters: Optional[Dict] = None
    ):
        """
        Log a search event for analytics.
        Tracks zero-result queries for content gaps analysis.
        
        Args:
            query: Search query
            requester_id: User ID (anonymized)
            result_count: Number of results returned
            filters: Filters applied
        """
        try:
            from core.database import db
            from datetime import datetime
            import uuid
            
            # Log search event
            search_event = {
                'id': str(uuid.uuid4()),
                'query': query.lower().strip(),
                'user_id': requester_id,
                'result_count': result_count,
                'zero_result': result_count == 0,
                'filters': filters or {},
                'timestamp': datetime.utcnow().isoformat()
            }
            
            await db.search_history.insert_one(search_event)
            
            # Log zero-result queries separately for easier analysis
            if result_count == 0:
                await db.search_zero_results.insert_one({
                    'id': str(uuid.uuid4()),
                    'query': query.lower().strip(),
                    'filters': filters or {},
                    'timestamp': datetime.utcnow().isoformat()
                })
        except Exception as e:
            # Don't fail search if logging fails
            pass
    
    async def get_trending_searches(self, limit: int = 10) -> List[str]:
        """
        Return trending searches in the last 24 hours.
        
        Args:
            limit: Number of trending terms to return
        
        Returns:
            List of trending search terms
        """
        try:
            from core.database import db
            from datetime import datetime, timedelta
            from collections import Counter
            
            since = datetime.utcnow() - timedelta(hours=24)
            
            # Aggregate search queries
            pipeline = [
                {'$match': {'timestamp': {'$gte': since.isoformat()}}},
                {'$group': {'_id': '$query', 'count': {'$sum': 1}}},
                {'$sort': {'count': -1}},
                {'$limit': limit}
            ]
            
            results = await db.search_history.aggregate(pipeline).to_list(limit)
            return [r['_id'] for r in results if r.get('_id')]
        except:
            return []
    
    async def get_zero_result_queries(self, limit: int = 50) -> List[Dict]:
        """
        Get most common zero-result queries for content gap analysis.
        
        Args:
            limit: Number of queries to return
        
        Returns:
            List of zero-result queries with counts
        """
        try:
            from core.database import db
            
            pipeline = [
                {'$group': {'_id': '$query', 'count': {'$sum': 1}}},
                {'$sort': {'count': -1}},
                {'$limit': limit}
            ]
            
            results = await db.search_zero_results.aggregate(pipeline).to_list(limit)
            return [{'query': r['_id'], 'count': r['count']} for r in results]
        except:
            return []
    
    async def get_personalised_suggestions(self, user_id: str) -> List[str]:
        """
        Return personalised search suggestions for a user.
        Based on their hubs, skills, connections.
        
        Args:
            user_id: Current user ID
        
        Returns:
            List of personalized suggestion strings
        """
        # This would query user's profile and connections
        return []


# Singleton instance
search_service = SearchService()