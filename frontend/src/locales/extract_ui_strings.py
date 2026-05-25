#!/usr/bin/env python3
"""
Extract user-visible UI strings from JSX files that need translation.
Only captures meaningful UI text - not CSS classes or technical strings.
"""
import os
import re
import json
from pathlib import Path

def load_existing_keys():
    """Load all existing translation keys from en.json"""
    with open('en.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
        all_keys = set()
        def extract_keys(obj, prefix=''):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    extract_keys(v, f"{prefix}{k}.")
            elif isinstance(obj, list):
                for v in obj:
                    extract_keys(v, prefix)
        extract_keys(data)
        return all_keys

def is_meaningful_ui_text(text):
    """Check if text is a meaningful UI string that should be translated."""
    if not text or len(text.strip()) < 2:
        return False
    
    text_stripped = text.strip()
    text_lower = text_stripped.lower()
    
    # Skip patterns
    skip_patterns = [
        r'^https?://',
        r'^www\.',
        r'^[a-z0-9]+@[a-z0-9]+\.[a-z]+$',
        r'^[\d\s.,:;!?\'"()-]+$',
        r'^[a-z0-9_.-]+\.[a-z]+$',
        r'^[a-f0-9-]{20,}$',
        r'^[A-Z_]{2,}$',
        r'^@',
        r'^\.\./',
        r'^\.{1,2}/',
        r'^\{.*\}$',
        r'^#[a-f0-9]{3,8}$',
        r'^(text|bg|flex|grid|block|hidden|absolute|relative|fixed|sticky|animate|transition|opacity|shadow|cursor|overflow|whitespace|border|outline|backdrop|min|max|w|h|p|m|pt|pb|pl|pr|px|py|mx|my|mt|mb|ml|mr|gap|space|items|justify|self|order|rounded|font|leading|tracking|z-index|capitalize|uppercase|lowercase|line-clamp|truncate|decoration|break)',
        r'^-',  # starts with hyphen (CSS)
        r'^sm:',
        r'^md:',
        r'^lg:',
        r'^dark:',
        r'^hover:',
        r'^focus:',
        r'^active:',
        r'^group-hover:',
        r'^last:',
        r'^first:',
        r'^rgba?\(',
        r'^url\(',
        r'^\$[\w\{\}]+',  # Template variables
        r'^/[\w-]+$',  # URL paths
        r'^\d+$',  # Numbers only
        r'^\d+\.\d+$',  # Decimals
        r'^\d+px$',  # Pixel values
        r'^\d+rem$',
        r'^\d+%',
    ]
    
    for pattern in skip_patterns:
        if re.match(pattern, text_lower):
            return False
    
    # Must have at least 2 alphabetic characters in sequence
    if not re.search(r'[a-zA-Z]{2,}', text):
        return False
    
    # Skip strings that look like CSS classes
    # Pattern: many CSS-like words separated by spaces
    css_words = ['text', 'bg', 'flex', 'grid', 'block', 'hidden', 'absolute', 'rounded', 
                 'border', 'shadow', 'w-', 'h-', 'p-', 'm-', 'items', 'justify', 'gap',
                 'dark', 'sm', 'md', 'lg', 'hover', 'focus', 'active']
    words = text_lower.split()
    css_count = sum(1 for w in words if any(w.startswith(cw) or w == cw for cw in css_words))
    if len(words) > 2 and css_count >= len(words) - 1:
        return False
    
    # Skip if more than 40% of characters are hyphens or numbers
    if len(text_stripped) > 10:
        hyphen_num_count = sum(1 for c in text_stripped if c in '-0123456789')
        if hyphen_num_count > len(text_stripped) * 0.4:
            return False
    
    return True

def extract_ui_strings(filepath):
    """Extract user-visible UI strings from a JSX file."""
    missing = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        lines = content.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Skip import lines
            if re.match(r'^\s*import\s+', line):
                continue
            # Skip lines with t() calls
            if re.search(r'\bt\s*\(', line):
                continue
            # Skip comments
            if re.match(r'^\s*//', line) or re.match(r'^\s*/\*', line):
                continue
            
            # Find string literals
            strings = re.findall(r'"([^"]{2,100})"', line)
            strings.extend(re.findall(r"'([^']{2,100})'", line))
            
            for s in strings:
                s = s.strip()
                if is_meaningful_ui_text(s):
                    key = re.sub(r'[^a-zA-Z0-9\s]', ' ', s.lower())
                    key = '_'.join(key.split())[:40]
                    if key:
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
        'common/ConsensusRing.jsx',
        'common/SecurityDashboardPanel.jsx',
        'common/RealtimeMonitor.jsx',
        'common/OfflineSyncIndicator.jsx',
        'common/PWAInstallPrompt.jsx',
        'common/TrendingTopicsWidget.jsx',
        'common/APISettingsPanel.jsx',
        'common/E2EKeyManagement.jsx',
        'common/ImageLightbox.jsx',
        'common/QuickTour.jsx',
        'common/MeetingScheduler.jsx',
        'common/TicketQRCode.jsx',
        'common/ShareButton.jsx',
        'common/Footer.jsx',
        'common/QRScanner.jsx',
        'common/ShareMeta.jsx',
        'pages/ReferralPage.jsx',
        'pages/AuthPages.jsx',
        'pages/BlockchainCertificatesPage.jsx',
        'pages/DigitalBusinessCardPage.jsx',
        'pages/FeedPage.jsx',
        'pages/PublicProfilePage.jsx',
        'pages/SearchPage.jsx',
        'pages/WarRoomDetailPage.jsx',
        'common/GeoBlockingPanel.jsx',
        'common/SearchModal.jsx',
    ]
    
    all_missing = []
    for file in files_to_scan:
        filepath = components_dir / file
        if filepath.exists():
            found = extract_ui_strings(filepath)
            all_missing.extend(found)
    
    # Deduplicate by string value
    seen = {}
    unique_missing = []
    for item in all_missing:
        if item['string'] not in seen:
            seen[item['string']] = True
            unique_missing.append(item)
    
    print(f"Found {len(unique_missing)} potential UI strings needing translation\n")
    
    # Group by category
    categories = {}
    for item in unique_missing:
        file = str(item['file'])
        if 'VRChambers' in file:
            cat = 'VRChambers'
        elif 'Network' in file:
            cat = 'Network'
        elif 'Admin' in file:
            cat = 'Admin'
        elif 'Event' in file:
            cat = 'Events'
        elif 'Solution' in file:
            cat = 'Solutions'
        elif 'CouncilRoom' in file:
            cat = 'CouncilRooms'
        elif 'Privacy' in file:
            cat = 'Privacy'
        elif 'Profile' in file or 'Achievement' in file:
            cat = 'Profile'
        elif 'Referral' in file:
            cat = 'Referral'
        elif 'Certificate' in file or 'Badge' in file or 'Achievement' in file:
            cat = 'Badges'
        elif 'Auth' in file:
            cat = 'Auth'
        elif 'Security' in file or 'Moderation' in file or 'Compliance' in file:
            cat = 'Security'
        else:
            cat = 'General'
        
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(item)
    
    for cat, items in sorted(categories.items(), key=lambda x: -len(x[1])):
        if items:
            print(f"\n=== {cat} ({len(items)}) ===")
            for item in items[:30]:
                print(f"  '{item['key']}': '{item['string']}'")
            if len(items) > 30:
                print(f"  ... and {len(items)-30} more")

if __name__ == '__main__':
    main()