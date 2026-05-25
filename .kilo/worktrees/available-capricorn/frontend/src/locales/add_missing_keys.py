#!/usr/bin/env python3
"""
Script to find hardcoded English strings in JSX files that need translation.
This scans files and generates a list of missing translation keys to add to en.json.
"""
import os
import re
import json
from pathlib import Path
from collections import defaultdict

# Common patterns that indicate hardcoded UI strings
# These are strings in JSX text content that should use t()

def load_existing_keys():
    """Load all existing translation keys from en.json"""
    with open('en.json', 'r', encoding='utf-8') as f:
        return set(json.load(f).keys())

def extract_hardcoded_from_file(filepath, existing_keys):
    """Extract potential hardcoded strings from a file."""
    missing = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Pattern: strings not inside t() calls that look like UI text
        # This regex finds string literals that might be missing t()
        
        # Split by lines and look for JSX text patterns
        lines = content.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Skip lines with t() calls
            if re.search(r'\bt\s*\(', line):
                continue
            # Skip lines that are imports/requires
            if re.search(r'^(import|export|const|let|var|function)', line.strip()):
                if '{' not in line and '"' not in line.split('=')[0]:
                    continue
            
            # Find all string literals in the line
            strings = re.findall(r'"([^"]{3,100})"', line)
            strings.extend(re.findall(r"'([^']{3,100})'", line))
            
            for s in strings:
                # Skip patterns that shouldn't be translated
                if any([
                    s.startswith('http'),
                    s.startswith('www'),
                    '@' in s and '.' in s,
                    re.match(r'^[\d\s.,:;!?-]+$', s),
                    re.match(r'^[A-Z_]{2,}$', s),  # Constants
                    s.startswith('{') and s.endswith('}'),
                    re.match(r'^[a-f0-9-]{20,}$', s),  # UUIDs
                    re.match(r'^\d{4}-\d{2}', s),  # Dates
                    re.match(r'^[a-z]+@[a-z.]+', s),  # Simple emails
                    s in ['...', '---', '***'],
                ]):
                    continue
                
                # Check if it's a meaningful UI string (has letters and reasonable length)
                if len(s) >= 3 and re.search(r'[a-zA-Z]{2,}', s):
                    # Create a key from the string
                    key = re.sub(r'[^a-zA-Z0-9\s]', '', s.lower())
                    key = '_'.join(key.split())[:50]
                    if key and key not in existing_keys:
                        missing.append({
                            'string': s,
                            'key': key,
                            'file': filepath,
                            'line': i
                        })
    
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
    
    return missing

def main():
    components_dir = Path('/app/frontend/src/components')
    existing_keys = load_existing_keys()
    
    # Files to scan
    files_to_scan = [
        'pages/VRChambersPage.jsx',
        'pages/NetworkPage.jsx',
        'pages/AdminDashboardPage.jsx',
        'pages/EventCreatePage.jsx',
        'pages/WarRoomsPage.jsx',
        'pages/SettingsPage.jsx',
        'pages/AchievementBadgesPage.jsx',
        'pages/SolutionsPage.jsx',
        'pages/CouncilRoomDetailPage.jsx',
        'pages/ProfilePage.jsx',
        'pages/OnboardingPage.jsx',
        'pages/EventDetailPage.jsx',
        'pages/CouncilRoomsPage.jsx',
        'common/RoomDigestConfig.jsx',
        'common/CompliancePanel.jsx',
        'common/SystemConfigPanel.jsx',
        'common/PrivacyDashboard.jsx',
        'common/CookieConsentBanner.jsx',
        'common/CountrySelector.jsx',
        'common/CouncilRoomCollaboration.jsx',
        'common/BookCard.jsx',
        'common/ProfileAnalyticsSection.jsx',
        'common/SkillsSection.jsx',
        'common/SolutionEngagement.jsx',
        'common/DigestPreferences.jsx',
        'common/TranslationCompletenessPanel.jsx',
        'common/AuditLogsPanel.jsx',
        'common/RoleManagementPanel.jsx',
        'common/council-room/MembersView.jsx',
        'common/council-room/TeamManager.jsx',
        'common/ExperienceSection.jsx',
    ]
    
    all_missing = []
    for file in files_to_scan:
        filepath = components_dir / file
        if filepath.exists():
            found = extract_hardcoded_from_file(filepath, existing_keys)
            all_missing.extend(found)
    
    # Deduplicate by key
    seen = set()
    unique_missing = []
    for item in all_missing:
        if item['key'] not in seen:
            seen.add(item['key'])
            unique_missing.append(item)
    
    print(f"Found {len(unique_missing)} potential hardcoded strings")
    print("\nTop 50 missing keys:")
    for item in unique_missing[:50]:
        print(f"  '{item['key']}': '{item['string']}'")
    
    # Generate a summary JSON for review
    result = {
        'total_found': len(unique_missing),
        'keys': {}
    }
    for item in unique_missing:
        result['keys'][item['key']] = item['string']
    
    with open('missing_translations.json', 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\nFull list saved to missing_translations.json")

if __name__ == '__main__':
    main()