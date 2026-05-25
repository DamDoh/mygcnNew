"""
GCN Search Indexing Job
Performs full and incremental reindexing of all searchable entities

Usage:
    python -m jobs.search_indexer                    # Full reindex all
    python -m jobs.search_indexer --entity=users   # Index single entity
    python -m jobs.search_indexer --dry-run       # Count without indexing
    python -m jobs.search_indexer --incremental    # Delta reindex (last 2 hours)
"""
import asyncio
import argparse
import logging
import sys
import re
from datetime import datetime, timedelta
from bson import ObjectId

# Add parent to path
sys.path.insert(0, '../..')

from core.database import db
from services.search_service import search_service
from services.search_fuzzy import FuzzyMatcher

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BATCH_SIZE = 500


class SearchIndexer:
    """Handles indexing of GCN entities to Typesense with n-gram support"""
    
    def __init__(self):
        self.stats = {
            'users': 0,
            'solutions': 0,
            'missions': 0,
            'hubs': 0,
            'events': 0,
            'council_rooms': 0,
            'posts': 0,
            'tags': 0,
            'organisations': 0
        }
    
    async def full_reindex(self, entity: str = None, dry_run: bool = False):
        """
        Perform a full reindex of all entities.
        
        Args:
            entity: Optional specific entity to reindex
            dry_run: If True, count without indexing
        """
        logger.info(f"Starting full reindex (dry_run={dry_run})...")
        
        # Initialize search service
        await search_service.initialize()
        
        entities = [entity] if entity else list(self.stats.keys())
        
        for entity_type in entities:
            logger.info(f"Indexing {entity_type}...")
            count = await self._index_entity(entity_type, dry_run=dry_run)
            self.stats[entity_type] = count
            logger.info(f"  Indexed {count} {entity_type}")
        
        logger.info(f"Full reindex complete: {self.stats}")
        return self.stats
    
    async def incremental_reindex(self, since_hours: int = 2):
        """
        Perform incremental reindex for entities updated recently.
        
        Args:
            since_hours: How far back to look for changes
        """
        logger.info(f"Starting incremental reindex (since={since_hours}h)...")
        
        await search_service.initialize()
        
        since = datetime.utcnow() - timedelta(hours=since_hours)
        timestamp = int(since.timestamp())
        
        for entity_type in self.stats.keys():
            count = await self._index_entity_incremental(entity_type, timestamp)
            logger.info(f"  Incremental {entity_type}: {count} updated")
        
        logger.info("Incremental reindex complete")
        return self.stats
    
    async def _index_entity(self, entity_type: str, dry_run: bool = False) -> int:
        """Index all documents of a specific entity type"""
        
        # Query templates for each entity
        queries = {
            'users': lambda: db.users.find({'visibility': {'$ne': 'private'}}),
            'solutions': lambda: db.solutions.find({'visibility': {'$ne': 'private'}}),
            'missions': lambda: db.missions.find({'visibility': {'$ne': 'private'}}),
            'hubs': lambda: db.hubs.find({'visibility': {'$ne': 'private'}}),
            'events': lambda: db.events.find({}),
            'council_rooms': lambda: db.council_rooms.find({}),
            'posts': lambda: db.feed_posts.find({'visibility': 'public'}),
            'tags': lambda: db.tags.find({}),
            'organisations': lambda: db.organisations.find({})
        }
        
        transform = {
            'users': self._transform_user,
            'solutions': self._transform_solution,
            'missions': self._transform_mission,
            'hubs': self._transform_hub,
            'events': self._transform_event,
            'council_rooms': self._transform_council_room,
            'posts': self._transform_post,
            'tags': self._transform_tag,
            'organisations': self._transform_organisation
        }
        
        query_fn = queries.get(entity_type)
        transform_fn = transform.get(entity_type)
        
        if not query_fn or not transform_fn:
            logger.warning(f"No handler for {entity_type}")
            return 0
        
        count = 0
        cursor = query_fn()
        
        async for doc in cursor:
            if dry_run:
                count += 1
            else:
                try:
                    indexed_doc = transform_fn(doc)
                    if indexed_doc:
                        await search_service.index_document(entity_type, indexed_doc)
                        count += 1
                except Exception as e:
                    logger.error(f"Error indexing {entity_type} {doc.get('_id')}: {e}")
            
            if count % 100 == 0:
                logger.info(f"  Processed {count} {entity_type}")
        
        return count
    
    async def _index_entity_incremental(self, entity_type: str, since_timestamp: int) -> int:
        """Index documents updated since a timestamp"""
        count = 0
        
        # Query templates for incremental updates - filter by updated_at
        queries = {
            'users': lambda: db.users.find({
                'updated_at': {'$gte': since_timestamp},
                'visibility': {'$ne': 'private'}
            }),
            'solutions': lambda: db.solutions.find({
                'updated_at': {'$gte': since_timestamp},
                'visibility': {'$ne': 'private'}
            }),
            'missions': lambda: db.missions.find({
                'updated_at': {'$gte': since_timestamp},
                'visibility': {'$ne': 'private'}
            }),
            'hubs': lambda: db.hubs.find({
                'updated_at': {'$gte': since_timestamp},
                'visibility': {'$ne': 'private'}
            }),
            'events': lambda: db.events.find({
                'updated_at': {'$gte': since_timestamp}
            }),
            'council_rooms': lambda: db.council_rooms.find({
                'updated_at': {'$gte': since_timestamp}
            }),
            'posts': lambda: db.feed_posts.find({
                'updated_at': {'$gte': since_timestamp},
                'visibility': 'public'
            }),
            'tags': lambda: db.tags.find({
                'updated_at': {'$gte': since_timestamp}
            }),
            'organisations': lambda: db.organisations.find({
                'updated_at': {'$gte': since_timestamp}
            })
        }
        
        transform = {
            'users': self._transform_user,
            'solutions': self._transform_solution,
            'missions': self._transform_mission,
            'hubs': self._transform_hub,
            'events': self._transform_event,
            'council_rooms': self._transform_council_room,
            'posts': self._transform_post,
            'tags': self._transform_tag,
            'organisations': self._transform_organisation
        }
        
        query_fn = queries.get(entity_type)
        transform_fn = transform.get(entity_type)
        
        if not query_fn or not transform_fn:
            logger.warning(f"No handler for {entity_type}")
            return 0
        
        cursor = query_fn()
        
        async for doc in cursor:
            try:
                indexed_doc = transform_fn(doc)
                if indexed_doc:
                    await search_service.index_document(entity_type, indexed_doc)
                    count += 1
            except Exception as e:
                logger.error(f"Error incrementally indexing {entity_type} {doc.get('_id')}: {e}")
        
        return count
    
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
    
    def _transform_user(self, doc: dict) -> dict:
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
        
        # Filter out None values before joining
        searchable_text = [s for s in searchable_text if s is not None]
        ngrams = self._generate_ngrams(searchable_text)
        phonetic = FuzzyMatcher.generate_phonetic(" ".join(searchable_text))
        
        return {
            'id': str(doc.get('_id')),
            'display_name': doc.get('full_name') or '',
            'username': doc.get('username') or '',
            'bio': doc.get('bio') or '',
            'skills': doc.get('skills', []),
            'job_title': doc.get('headline') or '',
            'organisation': doc.get('organization') or '',
            'country': doc.get('country') or '',
            'sector': doc.get('sector') or '',
            'trust_tier': doc.get('membership_tier', 'observer'),
            'is_verified': doc.get('verified', False),
            'avatar_url': doc.get('avatar_url') or '',
            'profile_url': f"/u/{doc.get('id')}",
            'visibility': doc.get('visibility', 'public'),
            'connections_count': doc.get('connections_count', 0),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_solution(self, doc: dict) -> dict:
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
        phonetic = FuzzyMatcher.generate_phonetic(" ".join(searchable_text))
        
        return {
            'id': str(doc.get('_id')),
            'title': doc.get('title', ''),
            'excerpt': body[:300] if body else '',
            'tags': tags,
            'author_name': author_name,
            'hub_name': hub_name,
            'mission_title': doc.get('mission_title', ''),
            'status': doc.get('status', 'published'),
            'vote_count': int(doc.get('consensus_score') or 0),
            'comment_count': doc.get('comments_count', 0),
            'is_featured': doc.get('is_featured', False),
            'visibility': doc.get('visibility', 'public'),
            'sector': doc.get('sector_tags', [''])[0] if doc.get('sector_tags') else '',
            'hub_id': doc.get('hub_id', ''),
            'published_at': published_at,
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_mission(self, doc: dict) -> dict:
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
        phonetic = FuzzyMatcher.generate_phonetic(" ".join(searchable_text))
        
        return {
            'id': str(doc.get('_id')),
            'title': doc.get('title', ''),
            'description': doc.get('description', ''),
            'skills_required': skills,
            'status': doc.get('status', 'planning'),
            'country': doc.get('country') or '',
            'visibility': doc.get('visibility', 'public'),
            'contributors_count': doc.get('contributors_count', 0),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_hub(self, doc: dict) -> dict:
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
        phonetic = FuzzyMatcher.generate_phonetic(" ".join(searchable_text))
        
        return {
            'id': str(doc.get('_id')),
            'name': doc.get('name', ''),
            'description': doc.get('description', ''),
            'topics': topics,
            'sector': doc.get('sector') or '',
            'country': doc.get('country') or '',
            'visibility': doc.get('visibility', 'public'),
            'members_count': doc.get('members_count', 0),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_event(self, doc: dict) -> dict:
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
        phonetic = FuzzyMatcher.generate_phonetic(" ".join(searchable_text))
        
        return {
            'id': str(doc.get('_id')),
            'title': doc.get('title', ''),
            'description': doc.get('description', ''),
            'location_name': doc.get('location_name', ''),
            'organizer_name': doc.get('organizer_name', ''),
            'tags': tags,
            'event_type': doc.get('event_type', 'event'),
            'country': doc.get('country') or '',
            'starts_at': doc.get('start_time', 0),
            'attendees_count': doc.get('attendees_count', 0),
            'visibility': doc.get('visibility', 'public'),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_council_room(self, doc: dict) -> dict:
        # Collect searchable text
        searchable_text = [
            doc.get('name', ''),
            doc.get('description', ''),
            doc.get('topic', ''),
            doc.get('sector', ''),
            'active' if doc.get('is_active') else 'inactive'
        ]
        
        ngrams = self._generate_ngrams(searchable_text)
        phonetic = FuzzyMatcher.generate_phonetic(" ".join(searchable_text))
        
        return {
            'id': str(doc.get('_id')),
            'title': doc.get('name', ''),
            'description': doc.get('description', ''),
            'topic': doc.get('topic', ''),
            'sector': doc.get('sector') or '',
            'status': 'active' if doc.get('is_active') else 'inactive',
            'visibility': doc.get('visibility', 'public'),
            'participants_count': doc.get('members_count', 0),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_post(self, doc: dict) -> dict:
        # Extract hashtags from content
        tags = []
        content = doc.get('content', '')
        if content:
            tags = re.findall(r'#(\w+)', content)
        
        author_name = doc.get('author_name', '')
        
        created_at = doc.get('created_at', 0)
        if created_at and isinstance(created_at, str):
            try:
                from datetime import datetime
                dt = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                created_at = int(dt.timestamp())
            except:
                created_at = 0
        
        # Collect searchable text
        searchable_text = [
            doc.get('title', ''),
            content[:300] if content else '',
            author_name
        ]
        
        if tags:
            searchable_text.extend(tags)
        
        ngrams = self._generate_ngrams(searchable_text)
        phonetic = FuzzyMatcher.generate_phonetic(" ".join(searchable_text))
        
        return {
            'id': str(doc.get('_id')),
            'title': doc.get('title', ''),
            'excerpt': content[:300] if content else '',
            'author_name': author_name,
            'tags': tags,
            'visibility': doc.get('visibility', 'public'),
            'likes_count': doc.get('likes_count', 0),
            'comments_count': doc.get('comments_count', 0),
            'created_at': created_at,
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_tag(self, doc: dict) -> dict:
        # Collect searchable text
        searchable_text = [
            doc.get('name', ''),
            doc.get('category', '')
        ]
        
        ngrams = self._generate_ngrams(searchable_text)
        phonetic = FuzzyMatcher.generate_phonetic(" ".join(searchable_text))
        
        return {
            'id': str(doc.get('_id')),
            'name': doc.get('name', ''),
            'category': doc.get('category', ''),
            'usage_count': doc.get('usage_count', 0),
            'ngrams': ngrams,
            'phonetic': phonetic
        }
    
    def _transform_organisation(self, doc: dict) -> dict:
        # Collect searchable text
        searchable_text = [
            doc.get('name', ''),
            doc.get('description', ''),
            doc.get('industry', ''),
            doc.get('country', ''),
            doc.get('size', '')
        ]
        
        ngrams = self._generate_ngrams(searchable_text)
        phonetic = FuzzyMatcher.generate_phonetic(" ".join(searchable_text))
        
        return {
            'id': str(doc.get('_id')),
            'name': doc.get('name', ''),
            'description': doc.get('description', ''),
            'industry': doc.get('industry', ''),
            'country': doc.get('country') or '',
            'size': doc.get('size', ''),
            'visibility': doc.get('visibility', 'public'),
            'ngrams': ngrams,
            'phonetic': phonetic
        }


async def main():
    parser = argparse.ArgumentParser(description='GCN Search Indexer')
    parser.add_argument('--entity', type=str, help='Specific entity to index')
    parser.add_argument('--dry-run', action='store_true', help='Count without indexing')
    parser.add_argument('--incremental', action='store_true', help='Incremental reindex')
    parser.add_argument('--since', type=int, default=2, help='Hours for incremental')
    
    args = parser.parse_args()
    
    indexer = SearchIndexer()
    
    if args.incremental:
        await indexer.incremental_reindex(since_hours=args.since)
    else:
        await indexer.full_reindex(entity=args.entity, dry_run=args.dry_run)


if __name__ == '__main__':
    asyncio.run(main())
