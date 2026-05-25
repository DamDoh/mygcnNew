#!/usr/bin/env python3
"""
Extract button text from JSX files that need translation.
Focuses specifically on button elements and their content.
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

def extract_button_strings(filepath):
    """Extract button text from a JSX file."""
    buttons = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        lines = content.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Skip import lines
            if re.match(r'^\s*import\s+', line):
                continue
            # Skip comments
            if re.match(r'^\s*//', line) or re.match(r'^\s*/\*', line):
                continue
            
            # Look for button elements: <button> or self-closing <Button ... />
            # Pattern 1: <button ...> ... </button>
            button_matches = re.findall(r'<button[^>]*>(.*?)</button>', line, re.IGNORECASE | re.DOTALL)
            for match in button_matches:
                # Extract text content, removing JSX tags and expressions
                clean_text = re.sub(r'<[^>]*>', ' ', match)  # Remove JSX tags
                clean_text = re.sub(r'\{[^}]*\}', ' ', clean_text)  # Remove JSX expressions
                clean_text = clean_text.strip()
                if clean_text and is_meaningful_ui_text(clean_text):
                    buttons.append({
                        'string': clean_text,
                        'key': generate_key(clean_text),
                        'file': filepath,
                        'line': i,
                        'type': 'html_button'
                    })
            
            # Pattern 2: Self-closing button components: <Button ... /> or <button ... />
            self_closing_matches = re.findall(r'<(?:Button|button)[^/>]*/>', line, re.IGNORECASE)
            for match in self_closing_matches:
                # Extract props to find children or label props
                # Look for children prop or content between tags in multiline scenarios
                pass  # We'll handle multiline below
            
            # Pattern 3: Look for t() calls that might be button text (common pattern)
            t_call_matches = re.findall(r't\([\'"]([^\'"]+)[\'"]\)', line)
            for match in t_call_matches:
                # Check if this t() call is likely used in a button context
                # Look for button-related context on the same line or nearby
                if is_button_context(line, lines, i):
                    if is_meaningful_ui_text(match):
                        buttons.append({
                            'string': match,
                            'key': generate_key(match),
                            'file': filepath,
                            'line': i,
                            'type': 'translation_call'
                        })
            
            # Pattern 4: Hardcoded text in button-like contexts
            # Look for patterns like value="text" or aria-label="text" in button elements
            prop_matches = re.findall(r'(?:value|aria-label|label|title)=[\'"]([^\'"]+)[\'"]', line, re.IGNORECASE)
            for match in prop_matches:
                if is_button_context(line, lines, i) and is_meaningful_ui_text(match):
                    buttons.append({
                        'string': match,
                        'key': generate_key(match),
                        'file': filepath,
                        'line': i,
                        'type': 'button_property'
                    })
        
        # Also look for multiline button elements
        content_str = '\n'.join(lines)
        # Find multiline button elements
        multiline_button_pattern = r'<(?:Button|button)[^>]*>.*?</(?:Button|button)>'
        multiline_matches = re.findall(multiline_button_pattern, content_str, re.IGNORECASE | re.DOTALL)
        for match in multiline_matches:
            # Extract text content
            clean_text = re.sub(r'<[^>]*>', ' ', match)  # Remove JSX tags
            clean_text = re.sub(r'\{[^}]*\}', ' ', clean_text)  # Remove JSX expressions
            clean_text = clean_text.strip()
            # Clean up extra whitespace
            clean_text = ' '.join(clean_text.split())
            if clean_text and is_meaningful_ui_text(clean_text):
                # Find line number (approximate)
                line_num = content_str[:content_str.find(match)].count('\n') + 1
                buttons.append({
                    'string': clean_text,
                    'key': generate_key(clean_text),
                    'file': filepath,
                    'line': line_num,
                    'type': 'multiline_button'
                })
                
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
    
    return buttons

def is_button_context(line, lines, line_index):
    """Check if the given line is in a button context."""
    # Check current line for button indicators
    line_lower = line.lower()
    if any(indicator in line_lower for indicator in ['<button', '<button ', 'variant=', 'size=', 'classname=', 'onclick=', 'onClick']):
        return True
    
    # Check nearby lines (within 2 lines) for button context
    start = max(0, line_index - 3)
    end = min(len(lines), line_index + 3)
    for i in range(start, end):
        if i == line_index - 1:  # Adjust for 0-based indexing
            continue
        line_content = lines[i].lower()
        if any(indicator in line_content for indicator in ['<button', '<button ', '</button>', 'variant=', 'size=', 'classname=', 'onclick=', 'onClick']):
            return True
    
    return False

def generate_key(text):
    """Generate a translation key from text."""
    key = re.sub(r'[^a-zA-Z0-9\s]', ' ', text.lower())
    key = '_'.join(key.split())[:40]
    return key

def main():
    components_dir = Path('/app/frontend/src/components')
    
    # Extended list of files to scan for buttons
    files_to_scan = [
        # Pages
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
        'pages/ReferralPage.jsx',
        'pages/AuthPages.jsx',
        'pages/BlockchainCertificatesPage.jsx',
        'pages/DigitalBusinessCardPage.jsx',
        'pages/FeedPage.jsx',
        'pages/PublicProfilePage.jsx',
        'pages/SearchPage.jsx',
        'pages/WarRoomDetailPage.jsx',
        # Common components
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
        'common/Navigation.jsx',
        'common/SearchModal.jsx',
        'common/GeoBlockingPanel.jsx',
        'common/ThemeToggle.jsx',
        # UI components
        'ui/button.jsx',
        'ui/dropdown-menu.jsx',
        'ui/dialog.jsx',
        'ui/popover.jsx',
    ]
    
    all_buttons = []
    for file in files_to_scan:
        filepath = components_dir / file
        if filepath.exists():
            found = extract_button_strings(filepath)
            all_buttons.extend(found)
            print(f"Scanned {filepath}: found {len(found)} button texts")
        else:
            print(f"File not found: {filepath}")
    
    # Deduplicate by string value
    seen = {}
    unique_buttons = []
    for item in all_buttons:
        if item['string'] not in seen:
            seen[item['string']] = True
            unique_buttons.append(item)
    
    print(f"\nFound {len(unique_buttons)} unique button texts needing translation\n")
    
    # Load existing keys to check which ones are already translated
    existing_keys = load_existing_keys()
    
    # Separate translated and missing
    translated_buttons = []
    missing_buttons = []
    
    for item in unique_buttons:
        # Check if the key exists in en.json
        key_exists = False
        # Try direct key match
        if item['key'] in existing_keys:
            key_exists = True
        else:
            # Try to find it in nested structure
            key_parts = item['key'].split('.')
            temp_data = {}
            try:
                with open('en.json', 'r', encoding='utf-8') as f:
                    temp_data = json.load(f)
                # Navigate through the key parts
                current = temp_data
                for part in key_parts:
                    if isinstance(current, dict) and part in current:
                        current = current[part]
                    else:
                        current = None
                        break
                if current is not None and isinstance(current, str):
                    key_exists = True
            except:
                pass
        
        if key_exists:
            translated_buttons.append(item)
        else:
            missing_buttons.append(item)
    
    # Group by category
    categories = {}
    for item in unique_buttons:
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
        elif 'ui' in file:
            cat = 'UI'
        else:
            cat = 'General'
        
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(item)
    
    print("=== SUMMARY ===")
    print(f"Total button texts found: {len(unique_buttons)}")
    print(f"Already translated: {len(translated_buttons)}")
    print(f"Missing translations: {len(missing_buttons)}")
    
    if missing_buttons:
        print("\n=== MISSING TRANSLATIONS ===")
        for item in missing_buttons[:20]:  # Show first 20
            print(f"  '{item['key']}': '{item['string']}' (in {item['file']}:{item['line']})")
        if len(missing_buttons) > 20:
            print(f"  ... and {len(missing_buttons)-20} more")
    
    # Save results to files
    output_data = {
        'summary': {
            'total': len(unique_buttons),
            'translated': len(translated_buttons),
            'missing': len(missing_buttons)
        },
        'translated': [{'string': b['string'], 'key': b['key'], 'file': str(b['file']), 'line': b['line']} for b in translated_buttons],
        'missing': [{'string': b['string'], 'key': b['key'], 'file': str(b['file']), 'line': b['line']} for b in missing_buttons]
    }
    
    with open('button_audit_report.json', 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2)
    
    # Generate markdown report
    with open('BUTTON_AUDIT_REPORT.md', 'w', encoding='utf-8') as f:
        f.write("# Button Translation Audit Report\n\n")
        f.write(f"**Audit Date:** {__import__('datetime').datetime.now().strftime('%Y-%m-%d')}\n\n")
        f.write(f"## Summary\n")
        f.write(f"- Total button texts found: {len(unique_buttons)}\n")
        f.write(f"- Already translated: {len(translated_buttons)}\n")
        f.write(f"- Missing translations: {len(missing_buttons)}\n\n")
        
        if missing_buttons:
            f.write("## Missing Translations\n\n")
            for item in missing_buttons:
                f.write(f"- **Key:** `{item['key']}`\n")
                f.write(f"  - **Text:** `{item['string']}`\n")
                f.write(f"  - **File:** `{item['file']}`\n")
                f.write(f"  - **Line:** {item['line']}\n\n")
        
        f.write("## By Category\n\n")
        for cat, items in sorted(categories.items(), key=lambda x: -len(x[1])):
            missing_in_cat = [item for item in items if item in missing_buttons]
            f.write(f"### {cat} ({len(items)} total, {len(missing_in_cat)} missing)\n")
            for item in missing_in_cat[:10]:
                f.write(f"- `{item['key']}`: `{item['string']}`\n")
            if len(missing_in_cat) > 10:
                f.write(f"- ... and {len(missing_in_cat)-10} more\n")
            f.write("\n")
    
    print("\nReports saved to button_audit_report.json and BUTTON_AUDIT_REPORT.md")

if __name__ == '__main__':
    main()