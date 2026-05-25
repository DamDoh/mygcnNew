#!/usr/bin/env python3
import json
from pathlib import Path

script_dir = Path(__file__).parent
en_path = script_dir / 'en.json'

with open(en_path, encoding='utf-8') as f:
    en = json.load(f)

# Define missing non-toast keys with their values
# Format: (section, key, value)
new_entries = [
    # From audit Category 2 and missing checks
    ('admin', 'newConnection', 'New connection'),
    ('events', 'noEmail', 'No email'),
    ('solutions', 'count', 'Solutions'),
    ('impact', 'reminderDay', 'Reminder day'),
    ('events', 'leaveEmptyForAllSectors', 'Leave empty for all sectors'),
    # VRChambers activeSession with plural support (i18next plural suffixes)
    ('vrChambers', 'activeSession_one', '{{count}} active session'),
    ('vrChambers', 'activeSession_other', '{{count}} active sessions'),
    # Additional keys for other hardcoded strings identified
    ('events', 'urgentResponse', 'Urgent response'),
    ('events', 'crossSector', 'Cross-sector'),
    ('events', 'allSectorSummit', 'All-sector summit'),
    # Note: 'Solutions' heading might be already covered by solutions.count? But we added solutions.count.
    # 'Reminder day' added above.
]

added = 0
for section, key, value in new_entries:
    if section not in en:
        en[section] = {}
    if key not in en[section]:
        en[section][key] = value
        added += 1

print(f"Added {added} non-toast keys")
with open(en_path, 'w', encoding='utf-8') as f:
    json.dump(en, f, ensure_ascii=False, indent=2)
print("en.json updated.")
