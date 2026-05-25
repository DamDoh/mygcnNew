"""
Real-time Search Indexer using MongoDB Change Streams
Captures database changes in real-time and updates Typesense index
Ensures search results are always fresh with sub-second latency
"""
import asyncio
import logging
import re
from typing import Dict, Any, Optional
from datetime import datetime

from core.database import db
from services.search_service import search_service
from services.search_fuzzy import FuzzyMatcher

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RealTimeSearchIndexer:
    """
    Real-time search indexer using MongoDB Change Streams.
    Listens for database changes and updates Typesense index immediately.
    Provides eventual consistency with sub-second latency.
    """
    
    def __init__(self):
        self.running = False
        self.resume_token = None
        self.entities_config = {
            'users': {
                'collection': db.users,
                'transform': self._transform_user,
                'filter': {'deleted_at': {'$exists': False}}
            },
            'solutions': {
                'collection': db.solutions,
                'transform': self._transform_solution,
                'filter': {'deleted_at': {'$exists': False}, 'visibility': 'public'}
            },
            'events': {
                'collection': db.events,
                'transform': self._transform_event,
                'filter': {'deleted_at': {'$exists': False}}
            },
            'posts': {
                'collection': db.feed_posts,
                'transform': self._transform_post,
                'filter': {'deleted_at': {'$exists': False}, 'visibility': 'public'}
            },
            'council_rooms': {
                'collection': db.council_rooms,
                'transform': self._transform_council_room,
                'filter': {'deleted_at': {'$exists': False}}
            },
            'missions': {
                'collection': db.missions,
                'transform': self._transform_mission,
                'filter': {'deleted_at': {'$exists': False}, 'visibility': 'public'}
            },
            'hubs': {
                'collection': db.hubs,
                'transform': self._transform_hub,
                'filter': {'deleted_at': {'$exists': False}, 'visibility': 'public'}
            }
        }
    
    async def start(self):
        """Start watching all configured collections"""
        self.running = True
        logger.info("Starting real-time search indexer...")
        
        # Create tasks for each entity
        tasks = []
        for entity_name, config in self.entities_config.items():
            task = asyncio.create_task(
                self._watch_entity(entity_name, config)
            )
            tasks.append(task)
        
        # Wait for all tasks
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def stop(self):
        """Stop all change stream listeners"""
        self.running = False
        logger.info("Real-time search indexer stopped")
    
    async def _watch_entity(self, entity_name: str, config: Dict[str, Any]):
        """
        Watch a specific collection for changes.
        
        Args:
            entity_name: Name of the entity type
            config: Configuration with collection, transform, and filter
        """
        collection = config['collection']
        transform = config['transform']
        base_filter = config['filter']
        
        while self.running:
            try:
                # Build pipeline with base filter and change types
                pipeline = [
                    {'$match': {
                        'operationType': {'$in': ['insert', 'update', 'replace', 'delete']}
                    }},
                    {'$match': base_filter}
                ]
                
                # Add resume token if available
                options = {}
                if self.resume_token:
                    options['resumeAfter'] = self.resume_token
                
                async with collection.watch(
                    pipeline,
                    full_document='updateLookup',
                    **options
                ) as stream:
                    logger.info(f"Watching {entity_name} collection for changes")
                    
                    async for change in stream:
                        if not self.running:
                            break
                        
                        try:
                            await self._process_change(entity_name, change, transform)
                            # Save resume token for recovery
                            self.resume_token = change['_id']
                        except Exception as e:
                            logger.error(f"Error processing {entity_name} change: {e}", exc_info=True)
                            
            except Exception as e:
                logger.error(f"Change stream error for {entity_name}: {e}", exc_info=True)
                # Wait before reconnecting
                await asyncio.sleep(5)
    
    async def _process_change(self, entity_name: str, change: Dict[str, Any], transform):
        """Process a single change event"""
        op_type = change['operationType']
        document = change.get('fullDocument')
        
        if op_type == 'delete':
            # Remove from index
            doc_id = str(change['documentKey']['_id'])
            await search_service.delete_document(entity_name, doc_id)
            logger.debug(f"Removed {entity_name} {doc_id} from search index")
        else:
            # Insert or update
            if document:
                indexed_doc = transform(document)
                if indexed_doc:
                    await search_service.index_document(entity_name, indexed_doc)
                    logger.debug(f"Indexed {entity_name} {indexed_doc['id']}")
    
    def _generate_ngrams(self, text_fields: list) -> list:
        """
        Generate n-grams from multiple text fields.
        
        Args:
            text_fields: List of strings to generate n-grams from
            
        Returns:
            List of unique n-grams
        """
        all_ngrams = set()
        
        for text in text_fields:
            if text and isinstance(text, str):
                # Generate n-grams from this field
                ngrams = FuzzyMatcher.generate_ngrams(text)
                all_ngrams.update(ngrams)
        
        return list(all_ngrams)
    
    # Transform methods
    def _transform_user(self, doc: dict) -> dict:
        """Transform user document for search indexing"""
        # Collect searchable text for n-gram generation
        searchable_text = [
            doc.get('full_name', ''),
            doc.get('username', ''),
            doc.get('bio', ''),
            doc.get('headline', ''),
            doc.get('organization', ''),
            doc.get('country', ''),
            doc.get('sector', '')
        ]
        
        # Add skills if present
        skills = doc.get('skills', [])
        if isinstance(skills, list):
            searchable_text.extend(skills)
        
        ngrams = self._generate_ngrams(searchable_text)
        
        return {
            'id': str(doc.get('_id')),
            'display_name': doc.get('full_name', ''),
            'username': doc.get('username', ''),
            'bio': doc.get('bio', ''),
            'skills': skills,
            'job_title': doc.get('headline', ''),
            'organisation': doc.get('organization', ''),
            'country': doc.get('country', ''),
            'sector': doc.get('sector', ''),
            'trust_tier': doc.get('membership_tier', 'observer'),
            'is_verified': doc.get('verified', False),
            'avatar_url': doc.get('avatar_url'),
            'profile_url': f"/u/{doc.get('id')}",
            'visibility': doc.get('visibility', 'public'),
            'connections_count': doc.get('connections_count', 0),
            'indexed_at': int(datetime.utcnow().timestamp()),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_solution(self, doc: dict) -> dict:
        """Transform solution document for search indexing"""
        body = doc.get('body', '')
        author_name = doc.get('author_name', '')
        hub_name = doc.get('hub_name', '')
        published_at = doc.get('created_at', '')
        if published_at and isinstance(published_at, str):
            try:
                from datetime import datetime
                dt = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
                published_at = int(dt.timestamp())
            except:
                published_at = 0
        
        # Collect searchable text
        searchable_text = [
            doc.get('title', ''),
            body[:300] if body else '',
            author_name,
            hub_name,
            doc.get('mission_title', ''),
            doc.get('sector', '')
        ]
        
        # Add tags
        tags = doc.get('tags', []) + doc.get('sector_tags', [])
        if isinstance(tags, list):
            searchable_text.extend([str(t) for t in tags])
        
        ngrams = self._generate_ngrams(searchable_text)
        
        return {
            'id': str(doc.get('_id')),
            'title': doc.get('title', ''),
            'excerpt': body[:300] if body else '',
            'tags': tags,
            'author_name': author_name,
            'hub_name': hub_name,
            'mission_title': doc.get('mission_title', ''),
            'status': doc.get('status', 'published'),
            'vote_count': doc.get('consensus_score', 0),
            'comment_count': doc.get('comments_count', 0),
            'is_featured': doc.get('is_featured', False),
            'visibility': doc.get('visibility', 'public'),
            'sector': doc.get('sector_tags', [''])[0] if doc.get('sector_tags') else '',
            'hub_id': doc.get('hub_id', ''),
            'published_at': published_at,
            'indexed_at': int(datetime.utcnow().timestamp()),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_event(self, doc: dict) -> dict:
        """Transform event document for search indexing"""
        # Collect searchable text
        tags = doc.get('tags', [])
        searchable_text = [
            doc.get('title', ''),
            doc.get('description', ''),
            doc.get('location_name', ''),
            doc.get('organizer_name', ''),
            doc.get('event_type', ''),
            doc.get('country', '')
        ]
        
        if isinstance(tags, list):
            searchable_text.extend([str(t) for t in tags])
        
        ngrams = self._generate_ngrams(searchable_text)
        
        return {
            'id': str(doc.get('_id')),
            'title': doc.get('title', ''),
            'description': doc.get('description', ''),
            'location_name': doc.get('location_name', ''),
            'organizer_name': doc.get('organizer_name', ''),
            'tags': tags,
            'event_type': doc.get('event_type', 'event'),
            'country': doc.get('country', ''),
            'starts_at': doc.get('start_time', 0),
            'attendees_count': doc.get('attendees_count', 0),
            'visibility': doc.get('visibility', 'public'),
            'indexed_at': int(datetime.utcnow().timestamp()),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_post(self, doc: dict) -> dict:
        """Transform post document for search indexing"""
        # Extract hashtags from content
        tags = []
        content = doc.get('content', '')
        if content:
            tags = re.findall(r'#(\w+)', content)
        
        author_name = doc.get('author_name', '')
        
        # Collect searchable text
        searchable_text = [
            doc.get('title', ''),
            content[:300] if content else '',
            author_name
        ]
        
        if tags:
            searchable_text.extend(tags)
        
        ngrams = self._generate_ngrams(searchable_text)
        
        return {
            'id': str(doc.get('_id')),
            'title': doc.get('title', ''),
            'excerpt': content[:300] if content else '',
            'author_name': author_name,
            'tags': tags,
            'visibility': doc.get('visibility', 'public'),
            'likes_count': doc.get('likes_count', 0),
            'comments_count': doc.get('comments_count', 0),
            'created_at': doc.get('created_at', 0),
            'indexed_at': int(datetime.utcnow().timestamp()),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_council_room(self, doc: dict) -> dict:
        """Transform council room document for search indexing"""
        # Collect searchable text
        searchable_text = [
            doc.get('name', ''),
            doc.get('description', ''),
            doc.get('topic', ''),
            doc.get('sector', ''),
            'active' if doc.get('is_active') else 'inactive'
        ]
        
        ngrams = self._generate_ngrams(searchable_text)
        
        return {
            'id': str(doc.get('_id')),
            'title': doc.get('name', ''),
            'description': doc.get('description', ''),
            'topic': doc.get('topic', ''),
            'sector': doc.get('sector', ''),
            'status': 'active' if doc.get('is_active') else 'inactive',
            'visibility': doc.get('visibility', 'public'),
            'participants_count': doc.get('members_count', 0),
            'indexed_at': int(datetime.utcnow().timestamp()),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_mission(self, doc: dict) -> dict:
        """Transform mission document for search indexing"""
        # Collect searchable text
        skills = doc.get('skills_required', [])
        searchable_text = [
            doc.get('title', ''),
            doc.get('description', ''),
            doc.get('country', ''),
            doc.get('status', '')
        ]
        
        if isinstance(skills, list):
            searchable_text.extend([str(s) for s in skills])
        
        ngrams = self._generate_ngrams(searchable_text)
        
        return {
            'id': str(doc.get('_id')),
            'title': doc.get('title', ''),
            'description': doc.get('description', ''),
            'skills_required': skills,
            'status': doc.get('status', 'planning'),
            'country': doc.get('country', ''),
            'visibility': doc.get('visibility', 'public'),
            'contributors_count': doc.get('contributors_count', 0),
            'indexed_at': int(datetime.utcnow().timestamp()),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_hub(self, doc: dict) -> dict:
        """Transform hub document for search indexing"""
        # Collect searchable text
        topics = doc.get('topics', [])
        searchable_text = [
            doc.get('name', ''),
            doc.get('description', ''),
            doc.get('sector', ''),
            doc.get('country', '')
        ]
        
        if isinstance(topics, list):
            searchable_text.extend([str(t) for t in topics])
        
        ngrams = self._generate_ngrams(searchable_text)
        
        return {
            'id': str(doc.get('_id')),
            'name': doc.get('name', ''),
            'description': doc.get('description', ''),
            'topics': topics,
            'sector': doc.get('sector', ''),
            'country': doc.get('country', ''),
            'visibility': doc.get('visibility', 'public'),
            'members_count': doc.get('members_count', 0),
            'indexed_at': int(datetime.utcnow().timestamp()),
            'ngrams': ngrams,
            'phonetic': phonetic
        }


# Global instance
realtime_indexer = RealTimeSearchIndexer()
