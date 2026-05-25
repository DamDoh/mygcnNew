#!/usr/bin/env python3
"""
Propagate ALL missing keys to all locale files from en.json.

This script adds ANY missing keys from en.json to all other locale files,
using English text as placeholder.
"""
import json
import os
from pathlib import Path

LOCALE_DIR = Path(__file__).parent
EXCLUDE_FILES = {'en.json', 'propagate_all_keys.py', 'propagate_keys.py', 'translate_all.py', 'translate_all_ckpt.pkl', 'translate_output.log', 'translate_all_full.log', 'translate_all_r2.log', 'translate_all_r3.log', 'translate_all_r4.log', 'finish_remaining_all.py'}

def get_nested_value(data, path):
    """Get a value from nested dict using dot notation path."""
    keys = path.split('.')
    result = data
    for key in keys:
        if isinstance(result, dict) and key in result:
            result = result[key]
        else:
            return None
    return result

def check_and_set_nested(data, path, value):
    """Check if path exists. If not, set it. Returns True if set, False if already exists."""
    keys = path.split('.')
    current = data
    
    # Navigate to parent
    for i, key in enumerate(keys[:-1]):
        # Check if current is a dict
        if not isinstance(current, dict):
            return False  # Can't navigate through a list or string
        if key not in current:
            # Create intermediate dict
            current[key] = {}
            current = current[key]
        else:
            # Check if we can navigate into it
            if not isinstance(current[key], dict):
                # It's a string or list - can't nest under it
                return False
            current = current[key]
    
    # Set the final key
    if not isinstance(current, dict):
        return False
    if keys[-1] not in current:
        current[keys[-1]] = value
        return True
    return False

def flatten(d, p=''):
    """Flatten nested dict to dot-notation."""
    r = {}
    if isinstance(d, dict):
        for k, v in d.items():
            np = f'{p}.{k}' if p else k
            if isinstance(v, dict):
                r.update(flatten(v, np))
            else:
                r[np] = v
    return r

def main():
    # Load English source of truth
    with open(LOCALE_DIR / 'en.json', 'r', encoding='utf-8') as f:
        en_data = json.load(f)
    
    # Flatten en.json to get all keys
    en_flat = flatten(en_data)
    print(f"en.json has {len(en_flat)} total keys")
    
    # Get all locale files
    locale_files = [f for f in LOCALE_DIR.glob('*.json') if f.name not in EXCLUDE_FILES]
    
    total_added = 0
    
    for locale_path in sorted(locale_files):
        locale_file = locale_path.name
        
        # Load locale file
        with open(locale_path, 'r', encoding='utf-8') as f:
            locale_data = json.load(f)
        
        file_added = 0
        
        # Add any missing keys from en.json
        for key_path, en_value in en_flat.items():
            try:
                if check_and_set_nested(locale_data, key_path, en_value):
                    file_added += 1
            except Exception as e:
                pass  # Skip problematic paths
        
        if file_added > 0:
            # Write updated locale file
            with open(locale_path, 'w', encoding='utf-8') as f:
                json.dump(locale_data, f, ensure_ascii=False, indent=2)
            print(f"\n✓ {locale_file}: Added {file_added} missing keys")
            total_added += file_added
        else:
            print(f"✓ {locale_file}: No missing keys")
    
    print(f"\n=== COMPLETE ===")
    print(f"Total keys added across all files: {total_added}")

if __name__ == '__main__':
    main()