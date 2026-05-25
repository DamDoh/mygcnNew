
# Read the file
with open('services/search_service.py', 'r') as f:
    lines = f.readlines()

# Find the search method's multi-entity section (around line 313)
# and the single-entity section (around line 540)
# We need to fix the multi-entity section (the try block after "except Exception as e:")

# Find the line with "all_results = []" after the except block
in_except_multi = False
fixed_lines = []
skip_next = 0
for i, line in enumerate(lines):
    if skip_next > 0:
        skip_next -= 1
        continue
    
    # Look for the multi-entity section's search_collections list
    # It's inside a try block, after the except that catches Typesense errors
    if i > 300 and 'all_results = []' in line and 'entity_counts = {}' in lines[i+1]:
        # This is the multi-entity section start
        # Replace the next few lines
        fixed_lines.append(line)  # all_results = []
        fixed_lines.append(lines[i+1])  # entity_counts = {}
        # Add our new code
        fixed_lines.append('        # Map frontend types to actual MongoDB collection names\n')
        fixed_lines.append('        COLLECTION_MAP = {\n')
        fixed_lines.append("            'users': 'users',\n")
        fixed_lines.append("            'solutions': 'solutions',\n")
        fixed_lines.append("            'missions': 'missions',\n")
        fixed_lines.append("            'hubs': 'hubs',\n")
        fixed_lines.append("            'events': 'events',\n")
        fixed_lines.append("            'council_rooms': 'council_rooms',\n")
        fixed_lines.append("            'posts': 'feed_posts',\n")
        fixed_lines.append("            'tags': 'tags',\n")
        fixed_lines.append("            'organisations': 'organisations',\n")
        fixed_lines.append('        }\n')
        fixed_lines.append('\n')
        fixed_lines.append('        search_collections = entities if entities else list(COLLECTION_MAP.keys())\n')
        fixed_lines.append('\n')
        fixed_lines.append('        # Translate to actual collection names\n')
        fixed_lines.append('        actual_collections = [COLLECTION_MAP.get(c, c) for c in search_collections]\n')
        fixed_lines.append('\n')
        # Skip the original search_collections lines and the for loop line
        # The loop body starts at i+5 (for collection in search_collections:)
        # We need to replace 'collection' parameter with 'actual_collection' 
        # and 'collection' key with 'entity_type' in entity_counts
        # We'll handle this in the next pass
        skip_next = 2  # Skip 'all_results = []' already added, and next line (entity_counts) already added
        # We need to skip the 3 search_collections lines too, but we'll handle by pattern
        continue
    
    fixed_lines.append(line)

# Now do a second pass to fix the loop body
final_lines = []
in_multi_loop = False
for i, line in enumerate(fixed_lines):
    # Replace the for loop line
    if 'for collection in search_collections:' in line:
        final_lines.append('        for actual_collection, entity_type in zip(actual_collections, search_collections):\n')
        in_multi_loop = True
    elif in_multi_loop and 'entity_counts[collection] = len(items)' in line:
        final_lines.append('                    entity_counts[entity_type] = len(items)\n')
    elif in_multi_loop and '_search_collection_mongo(\n                    collection,' in line:
        final_lines.append('                items = await self._search_collection_mongo(\n                    actual_collection, query, filters, sort, page, per_page\n')
        skip_next = 2  # Skip the next 2 lines (the continuation)
    elif in_multi_loop and 'MongoDB search error for {collection}' in line:
        final_lines.append('                logger.debug(f"MongoDB search error for {actual_collection}: {e}")\n')
        in_multi_loop = False
    elif skip_next > 0:
        skip_next -= 1
    elif 'self.client.collections[collection].documents.upsert(' in line and 'document.get' in fixed_lines[i+1]:
        # Fix upsert call
        final_lines.append('            self.client.collections[collection].documents.upsert(document)\n')
        skip_next = 2  # Skip the next 2 lines
    elif "'pinned_hits': None," in line:
        # Remove this line
        continue
    else:
        final_lines.append(line)

with open('services/search_service.py', 'w') as f:
    f.writelines(final_lines)

print('Fixed search service')
