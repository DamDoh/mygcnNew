
with open('services/search_service.py', 'r') as f:
    content = f.read()

# Find the multi-entity search section
# We need to replace from "all_results = []" to just before "for collection in search_collections:"

import re

# Pattern: all_results = [] then entity_counts then old search_collections then for loop
pattern = r'''(all_results = \[\].*?entity_counts = \{\}.*?)(\s+search_collections = entities if entities else \[\s+'users', 'solutions', 'missions', 'hubs', 'events',\s+'council_rooms', 'posts', 'tags', 'organisations'\s+\])(\s+for collection in search_collections:)'''

replacement = '''\\1
        # Map frontend types to actual MongoDB collection names
        COLLECTION_MAP = {
            'users': 'users',
            'solutions': 'solutions',
            'missions': 'missions',
            'hubs': 'hubs',
            'events': 'events',
            'council_rooms': 'council_rooms',
            'posts': 'feed_posts',
            'tags': 'tags',
            'organisations': 'organisations',
        }
        
        search_collections = entities if entities else list(COLLECTION_MAP.keys())
        
        # Translate to actual collection names
        actual_collections = [COLLECTION_MAP.get(c, c) for c in search_collections]
        
        for actual_collection, entity_type in zip(actual_collections, search_collections):'''

content = re.sub(pattern, replacement, content, flags=re.DOTALL)

# Fix the function call parameter
content = content.replace(
    'items = await self._search_collection_mongo(\n                    collection, query, filters, sort, page, per_page',
    'items = await self._search_collection_mongo(\n                    actual_collection, query, filters, sort, page, per_page'
)

# Fix entity_counts key
content = content.replace('entity_counts[collection] = len(items)', 'entity_counts[entity_type] = len(items)')

# Fix error message  
content = content.replace('MongoDB search error for {collection}', 'MongoDB search error for {actual_collection}')

# Fix upsert call
content = content.replace(
    "self.client.collections[collection].documents.upsert(\n                document.get('id', document.get('_id')),\n                document\n            )",
    "self.client.collections[collection].documents.upsert(document)"
)

# Remove pinned_hits
content = content.replace("'pinned_hits': None,\n                ", "")

with open('services/search_service.py', 'w') as f:
    f.write(content)

print('Fixed!')
