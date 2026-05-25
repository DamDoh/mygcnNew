#!/usr/bin/env python3
"""
Propagate missing common and councilRooms keys to all locale files.

This script adds any missing keys from en.json's common and councilRooms 
sections to all other locale files, using English text as placeholder.
"""
import json
import os
from pathlib import Path

# Locale files to process (excluding en.json and km.json which are already done)
LOCALE_DIR = Path(__file__).parent
LOCALE_FILES = [
    'ar.json', 'bg.json', 'cs.json', 'de.json', 'es.json', 
    'fil.json', 'fr.json', 'ha.json', 'he.json', 'hi.json', 
    'hu.json', 'kk.json', 'ko.json', 'ky.json', 'mn.json', 
    'ms.json', 'ne.json', 'pl.json', 'pt.json', 'ro.json', 
    'ru.json', 'sw.json', 'tg.json', 'th.json', 'tk.json', 
    'tr.json', 'uk.json', 'uz.json', 'vi.json', 'yo.json', 
    'zh.json', 'zu.json'
]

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

def set_nested_value(data, path, value):
    """Set a value in nested dict using dot notation path, creating intermediate dicts.
    Handles case where intermediate path exists but is a string - replaces it."""
    keys = path.split('.')
    current = data
    
    for i, key in enumerate(keys[:-1]):
        if key not in current:
            current[key] = {}
        elif not isinstance(current[key], dict):
            # Intermediate exists but is not a dict - replace with dict
            current[key] = {}
        current = current[key]
    
    # Set the final key
    current[keys[-1]] = value
    return True

def check_and_set_nested(data, path, value):
    """Check if path exists. If not, set it. Returns True if set, False if already exists."""
    keys = path.split('.')
    current = data
    
    # Navigate to parent
    for key in keys[:-1]:
        if key not in current:
            current[key] = {}
            return set_nested_value(data, path, value)
        if not isinstance(current[key], dict):
            return False  # Can't nest into a string
        current = current[key]
    
    # Check if final key exists
    if keys[-1] not in current:
        current[keys[-1]] = value
        return True
    return False

def extract_section_keys(en_data, section_name):
    """Extract all keys from a section (common, councilRooms) as flat dict."""
    if section_name not in en_data:
        return {}
    
    section = en_data[section_name]
    result = {}
    
    def flatten(d, prefix=''):
        for k, v in d.items():
            new_key = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict):
                flatten(v, new_key)
            else:
                result[new_key] = v
    
    flatten(section)
    return result

def main():
    # Load English source of truth
    with open(LOCALE_DIR / 'en.json', 'r', encoding='utf-8') as f:
        en_data = json.load(f)
    
    # Extract keys from common and councilRooms sections
    common_keys = extract_section_keys(en_data, 'common')
    councilrooms_keys = extract_section_keys(en_data, 'councilRooms')
    
    print(f"Found {len(common_keys)} keys in en.json 'common' section")
    print(f"Found {len(councilrooms_keys)} keys in en.json 'councilRooms' section")
    
    total_missing = 0
    
    for locale_file in LOCALE_FILES:
        locale_path = LOCALE_DIR / locale_file
        if not locale_path.exists():
            print(f"\n⚠ Skipping {locale_file} - file not found")
            continue
        
        # Load locale file
        with open(locale_path, 'r', encoding='utf-8') as f:
            locale_data = json.load(f)
        
        file_missing = 0
        
        # Check and add missing common keys
        for key_path, en_value in common_keys.items():
            if check_and_set_nested(locale_data, f"common.{key_path}", en_value):
                file_missing += 1
        
        # Check and add missing councilRooms keys  
        for key_path, en_value in councilrooms_keys.items():
            if check_and_set_nested(locale_data, f"councilRooms.{key_path}", en_value):
                file_missing += 1
        
        if file_missing > 0:
            # Write updated locale file
            with open(locale_path, 'w', encoding='utf-8') as f:
                json.dump(locale_data, f, ensure_ascii=False, indent=2)
            print(f"\n✓ {locale_file}: Added {file_missing} missing keys")
            total_missing += file_missing
        else:
            print(f"\n✓ {locale_file}: No missing keys (already up to date)")
    
    print(f"\n=== COMPLETE ===")
    print(f"Total keys added across all files: {total_missing}")

if __name__ == '__main__':
    main()