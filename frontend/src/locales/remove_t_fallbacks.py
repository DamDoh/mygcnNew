#!/usr/bin/env python3
"""
Remove second argument (fallback string) from t() function calls where present.
Assumes that all keys exist in en.json after previous steps.
"""
import re
from pathlib import Path

script_dir = Path(__file__).parent
components_dir = script_dir.parent / 'components'

# Pattern to match t('key', 'fallback') or t("key", "fallback")
# We'll replace with t('key')
pattern = re.compile(r"t\(\s*(['\"])([^'\"]+)\1\s*,\s*(['\"])([^'\"]*)\3\s*\)")

files_updated = 0
for jsx_path in components_dir.rglob('*.jsx'):
    try:
        with open(jsx_path, encoding='utf-8') as f:
            content = f.read()
    except Exception:
        continue
    original = content
    # Replace all occurrences
    new_content = pattern.sub(r"t(\1\2\1)", content)
    if new_content != content:
        with open(jsx_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        files_updated += 1
        print(f"Updated {jsx_path}")

print(f"Total files updated: {files_updated}")
print("Removed t() fallback arguments.")
