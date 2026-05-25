#!/usr/bin/env python3
"""
Script to scan React component files for hardcoded English strings
that are missing translation keys.
"""
import os
import re
import json
from pathlib import Path

# Patterns to identify strings that should NOT be translated
# (URLs, emails, code, technical values, etc.)
SKIP_PATTERNS = [
    r'^https?://',
    r'^www\.',
    r'@.+\..+',  # email-like
    r'^[\w.-]+@[\w.-]+\.\w+$',  # email
    r'::[A-Z_]+',  # CSS variables like ::before
    r'^[A-Z_]+$',  # All caps constants
    r'^\d+$',  # Numbers only
    r'^\d+\.\d+$',  # Decimal numbers
    r'^\d{1,3}[/\\]\d',  # Path patterns
    r'^[A-Za-z0-9_-]+\.[A-Za-z]+$',  # Filenames
    r'^Bearer\s',  # Auth headers
    r'^Bearer ',  # Auth headers
    r'^zoom\.us/',
    r'^meet\.google\.com/',
    r'^[a-f0-9-]{36}$',  # UUIDs
    r'^\d{4}-\d{2}-\d{2}',  # Date formats
    r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}',  # IP addresses
    r'^\+?\d[\d\s-]{8,}$',  # Phone numbers
    r'^\$\{',  # Template literals
    r'^\{.*\}$',  # Already a variable
    r'^[\w.]+\.[\w.]+\([\s\S]*\)$',  # Function calls
]

# Minimum string length to consider (filter out very short ones)
MIN_LENGTH = 3

def should_skip(text):
    """Check if string should be skipped from translation."""
    if not text or len(text.strip()) < MIN_LENGTH:
        return True
    for pattern in SKIP_PATTERNS:
        if re.match(pattern, text.strip()):
            return True
    # Skip if contains only numbers and special chars
    if re.match(r'^[\d\s.,:;!?-]+$', text.strip()):
        return True
    return False

def extract_strings_from_file(filepath):
    """Extract string literals from a JSX/JS file."""
    strings_found = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Pattern to match JSX text content (not in t() calls)
        # This matches strings that appear outside translation functions
        
        # First, let's find all t() calls and their default values
        t_calls = re.findall(r"t\(['\"]([^'\"]+)['\"](?:,\s*['\"]([^'\"]*)['\"])?\)", content)
        translated_keys = set()
        for key, default in t_calls:
            translated_keys.add(key)
        
        # Now find strings in JSX that are NOT in t() calls
        # Look for patterns like: {text} or >text< where text is a string literal
        
        # Simple string extraction from the file
        # Match single and double quoted strings
        all_strings = re.findall(r"['\"]([^'\"]{3,200})['\"]", content)
        
        for s in all_strings:
            if should_skip(s):
                continue
            # Check if it's part of a t() call already (by looking at context)
            # This is a heuristic - check if there's a t('key', 'default') pattern
            key_pattern = re.search(rf"t\s*\(\s*['\"]?\s*{re.escape(s[:30])}\s*['\"]?", content[:2000])
            strings_found.append(s)
            
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
    
    return strings_found

def find_hardcoded_strings():
    """Find all hardcoded strings in component files."""
    components_dir = Path('/app/frontend/src/components')
    hardcoded = {}
    
    # Focus on key files that have UI strings
    priority_files = [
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
    
    for filepath in priority_files:
        full_path = components_dir / filepath
        if full_path.exists():
            strings = extract_strings_from_file(full_path)
            if strings:
                hardcoded[str(filepath)] = strings
    
    return hardcoded

if __name__ == '__main__':
    hardcoded = find_hardcoded_strings()
    print("=" * 60)
    print("HARDCODED STRINGS FOUND IN COMPONENTS")
    print("=" * 60)
    for file, strings in hardcoded.items():
        print(f"\n{file}:")
        for s in strings[:20]:  # Limit output
            print(f"  - {s[:80]}")
        if len(strings) > 20:
            print(f"  ... and {len(strings) - 20} more")