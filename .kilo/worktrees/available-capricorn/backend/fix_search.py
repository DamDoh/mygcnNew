#!/usr/bin/env python3
import re

with open('services/search_service.py', 'r') as f:
    content = f.read()

# Fix 1: Remove invalid Typesense params from main search
old1 = """                'q': query,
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
            }"""

new1 = """                'q': query,
                'per_page': min(per_page, 50),
                'page': page,
                'typo_tokens_threshold': 1,  # Enable typo tolerance
                'include_fields': '$everything',
                # Enable highlighting for search term highlighting in results
                'highlight_fields': 'title,display_name,name,excerpt,description,bio',
                'highlight_prefix': '<mark>',
                'highlight_suffix': '</mark>'
            }"""

content = content.replace(old1, new1)

# Fix 2: Remove _phonetic from autocomplete
old2 = """                search_params = {
                    'q': prefix,
                    'per_page': 5,
                    'typo_tokens_threshold': 0,  # Exact prefix match for autocomplete
                    '_phonetic': True,  # Enable phonetic matching for names
                }
                
                # Filter to public only for autocomplete
                search_params['filter_by'] = 'visibility:public'"""

new2 = """                search_params = {
                    'q': prefix,
                    'per_page': 5,
                    'typo_tokens_threshold': 0,  # Exact prefix match for autocomplete
                }
                
                # Filter to public only for autocomplete
                search_params['filter_by'] = 'visibility:public'"""

content = content.replace(old2, new2)

with open('services/search_service.py', 'w') as f:
    f.write(content)

print("Fixes applied successfully")
