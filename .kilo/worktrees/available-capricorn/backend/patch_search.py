#!/usr/bin/env python3
import sys

with open('services/search_service.py', 'r') as f:
    lines = f.readlines()

# Fix 1: Remove invalid Typesense params from main search search_params
# Find and replace the search_params dict
for i, line in enumerate(lines):
    if "'pinned_hits': None," in line:
        # Delete this line and the _phonetic and exhaustive_search lines
        # Search backwards for the start of this dict and forwards for the end
        for j in range(i, len(lines)):
            if "'include_fields': '$everything'," in lines[j]:
                # Found include_fields, insert after it
                # Remove lines for pinned_hits, exhaustive_search, _phonetic
                to_delete = []
                for k in range(j+1, min(j+10, len(lines))):
                    if "'pinned_hits'" in lines[k] or "'exhaustive_search'" in lines[k] or "'_phonetic'" in lines[k]:
                        to_delete.append(k)
                # Delete in reverse order
                for k in reversed(to_delete):
                    del lines[k]
                print(f"Removed invalid params at line {k}")
                break
        break

# Fix 2: Remove _phonetic from autocomplete
for i, line in enumerate(lines):
    if "'_phonetic': True,  # Enable phonetic matching for names" in line:
        # Check context - should be in autocomplete
        for offset in range(-5, 5):
            if 0 <= i+offset < len(lines) and 'autocomplete' in lines[i+offset]:
                del lines[i]
                # Also delete trailing comma from previous line if needed
                if lines[i-1].strip().endswith(','):
                    lines[i-1] = lines[i-1].rstrip()[:-1] + '\n'
                print("Removed _phonetic from autocomplete")
                break
        break

# Fix 3: Fix index_document to use new Typesense client API
for i, line in enumerate(lines):
    if "self.client.collections[collection].documents.upsert(" in line:
        # Check next line for two-argument pattern
        if i+1 < len(lines) and 'document.get' in lines[i+1]:
            # This is the old style - need to fix
            # Find the closing paren
            for j in range(i, min(i+10, len(lines))):
                if ')' in lines[j] and lines[j].strip().endswith(')'):
                    # Replace the whole upsert block
                    indent = ' ' * (len(lines[i]) - len(lines[i].lstrip()))
                    new_code = f"{indent}self.client.collections[collection].documents.upsert(document)\n"
                    # Keep the lines before, replace the upsert call
                    lines[i] = new_code
                    # Remove the next line (the doc_id)
                    del lines[i+1]
                    # The closing paren line - remove it
                    if i+1 < len(lines) and lines[i+1].strip() == ')':
                        del lines[i+1]
                    print("Fixed upsert call to use new API")
                    break
            break

# Also need to ensure document has 'id' field and remove fields that aren't in schema
# from the index_document method
for i, line in enumerate(lines):
    if 'document[\'indexed_at\'] = int(datetime.utcnow().timestamp())' in line:
        # Find the upsert call that follows
        for j in range(i, min(i+15, len(lines))):
            if 'collections[collection].documents.upsert' in lines[j]:
                # Insert before the upsert to ensure id field
                indent = ' ' * (len(lines[i]) - len(lines[i].lstrip()))
                # Find the doc_id line
                for k in range(i, j):
                    if 'document.get' in lines[k]:
                        # Replace this section
                        # We need to insert after entity_type but before upsert
                        insert_idx = j  # before upsert
                        new_line = f"{indent}doc_id = document.get('id') or document.get('_id')\n{indent}document['id'] = str(doc_id)  # Ensure id field\n"
                        lines.insert(insert_idx, new_line)
                        # Remove the old doc_id extraction line
                        for l in range(j, j+5):
                            if l < len(lines) and 'document.get' in lines[l] and 'upsert' not in lines[l]:
                                del lines[l]
                                break
                        print("Added id field handling")
                        break
                break
        break

with open('services/search_service.py', 'w') as f:
    f.writelines(lines)

print("File patched successfully")
