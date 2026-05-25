#!/usr/bin/env python3
"""
Fix hardcoded toast messages by adding missing keys to en.json and replacing
hardcoded strings with t() calls. Handles static string literals in toast calls.
Dynamic template literals are not handled by this script and must be done manually.
"""
import json
import re
from pathlib import Path

# Paths
script_dir = Path(__file__).parent
en_path = script_dir / 'en.json'
components_dir = script_dir.parent / 'components'

# Load en.json
with open(en_path, encoding='utf-8') as f:
    en_data = json.load(f)

# Ensure toast section exists
if 'toast' not in en_data:
    en_data['toast'] = {}

# Helper: slugify string to key
def slugify(s):
    s = s.lower()
    s = re.sub(r'[^a-z0-9]+', '_', s)
    s = s.strip('_')
    return s

# Step 1: Scan all .jsx files for static toast strings (quoted) not using t()
static_strings = set()
# Pattern to find toast calls and capture method and argument content
toast_call_pattern = re.compile(r'toast\.(success|error|info|warning)\s*\(([^)]*)\)', re.IGNORECASE)

for jsx_path in components_dir.rglob('*.jsx'):
    try:
        with open(jsx_path, encoding='utf-8') as f:
            content = f.read()
    except Exception:
        continue
    # Find all toast calls
    for m in toast_call_pattern.finditer(content):
        args = m.group(2).strip()
        # Skip if argument starts with t( (already translated)
        if re.match(r'^t\s*\(', args):
            continue
        # Find all quoted strings within args
        for qm in re.finditer(r'([\'"])([^\1]+?)\1', args):
            quoted = qm.group(2)
            if len(quoted) > 0 and re.search(r'[a-zA-Z]', quoted):
                static_strings.add(quoted)

print(f"Discovered {len(static_strings)} static toast strings")

# Step 2: Add keys to en.json toast section
new_keys_map = {}  # string -> key
for s in sorted(static_strings):
    key = slugify(s)
    # Ensure uniqueness
    base = key
    counter = 1
    while key in en_data['toast'] and en_data['toast'][key] != s:
        key = f"{base}_{counter}"
        counter += 1
    if key not in en_data['toast']:
        en_data['toast'][key] = s
    new_keys_map[s] = key

print(f"Added {len(new_keys_map)} new toast keys to en.json")

# Save en.json
with open(en_path, 'w', encoding='utf-8') as f:
    json.dump(en_data, f, ensure_ascii=False, indent=2)

# Step 3: Replace in .jsx files
files_updated = 0
for jsx_path in components_dir.rglob('*.jsx'):
    try:
        with open(jsx_path, encoding='utf-8') as f:
            content = f.read()
    except Exception:
        continue
    original = content
    # Function to replace each toast call's args
    def replace_toast_call(m):
        method = m.group(1)
        args = m.group(2)
        new_args = args
        # Replace each static string with t('toast.key')
        for s, key in new_keys_map.items():
            # Replace single-quoted
            if f"'{s}'" in new_args:
                new_args = new_args.replace(f"'{s}'", f"t('toast.{key}')")
            # Replace double-quoted
            if f'"{s}"' in new_args:
                new_args = new_args.replace(f'"{s}"', f"t('toast.{key}')")
        return f"toast.{method}({new_args})"
    new_content = toast_call_pattern.sub(replace_toast_call, content)
    if new_content != content:
        with open(jsx_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        files_updated += 1
        print(f"Updated {jsx_path}")

print(f"Total files updated: {files_updated}")
print("Toast static strings fixed. Next steps: manually handle dynamic toast messages, non-toast hardcoded strings, remove t() fallbacks, add missing non-toast keys, propagate, and prune.")
