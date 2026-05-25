#!/usr/bin/env python3
import sys

with open('jobs/search_indexer.py', 'r') as f:
    content = f.read()

# Replace doc.get('field', '') pattern for string fields with or '' to handle None values
import re
# Pattern: doc\.get\('(\w+)', ''\)  where the key exists but value might be None
# Replace with: (doc.get('\1') or '')
content = re.sub(r"doc\.get\(('[^']+'), ''\)", r"(doc.get(\1) or '')", content)

# Also need to handle skills = doc.get('skills', []) -> use or []
content = re.sub(r"doc\.get\(('\w+'), \[\]\)", r"(doc.get(\1) or [])", content)

# Handle False defaults
content = re.sub(r"doc\.get\(('\w+'), False\)", r"(doc.get(\1) or False)", content)

# Handle 0 defaults  
content = re.sub(r"doc\.get\(('\w+'), 0\)", r"(doc.get(\1) or 0)", content)

with open('jobs/search_indexer.py', 'w') as f:
    f.write(content)

print("Fixed None handling in search_indexer.py")
