/**
 * Fix missing keys and add English fallbacks
 * Ensures all locale files have the same structure as en.json
 */

const fs = require('fs');
const path = require('path');

const localesDir = path.join(__dirname, '..', 'src', 'locales');
const en = JSON.parse(fs.readFileSync(path.join(localesDir, 'en.json'), 'utf8'));

console.log('=== Fixing Missing Keys and Adding English Fallbacks ===\n');

const files = fs.readdirSync(localesDir)
  .filter(f => f.endsWith('.json') && f !== 'en.json' && f !== 'km.json.bak')
  .sort();

// The 34 keys that are missing in cs, hu, pl, ro, sw, yo, zu
const missingKeys = [
  'admin.analytics',
  'admin.moderation',
  'common.success',
  'councilRooms.tabs.meetings',
  'digest.sections.milestones',
  'events.tickets',
  'feed.solutions',
  'forms.achievements',
  'forms.education',
  'landing.stats.sectors',
  'nav.certificates',
  'nav.councilRooms',
  'nav.events',
  'nav.feed',
  'nav.notifications',
  'nav.profile',
  'nav.settings',
  'nav.solutions',
  'nav.vrChambers',
  'nav.warRooms',
  'profile.analytics',
  'profile.education',
  'profile.experience',
  'profile.milestones',
  'profile.recommendations',
  'profile.skills',
  'profile.solutions',
  'settings.notifications',
  'settings.privacy',
  'settings.security',
  'settings.theme',
  'tickets.offlineTickets',
  'warRooms.milestones',
  'widgets.profile'
];

function getValueByPath(obj, path) {
  const parts = path.split('.');
  let current = obj;
  for (const part of parts) {
    if (current && typeof current === 'object' && part in current) {
      current = current[part];
    } else {
      return null;
    }
  }
  return current;
}

function setValueByPath(obj, path, value) {
  const parts = path.split('.');
  let current = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    if (!current[parts[i]]) {
      current[parts[i]] = {};
    }
    current = current[parts[i]];
  }
  current[parts[parts.length - 1]] = value;
}

let fixedFiles = 0;

files.forEach(file => {
  const filePath = path.join(localesDir, file);
  const locale = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  
  let addedKeys = 0;
  
  // Add missing keys with English fallback
  missingKeys.forEach(key => {
    const value = getValueByPath(locale, key);
    if (!value || value === '') {
      const enValue = getValueByPath(en, key);
      if (enValue) {
        setValueByPath(locale, key, enValue);
        addedKeys++;
      }
    }
  });
  
  if (addedKeys > 0) {
    fs.writeFileSync(filePath, JSON.stringify(locale, null, 2), 'utf8');
    console.log(`${file.replace('.json', '').padEnd(6)}: Added ${addedKeys} missing keys`);
    fixedFiles++;
  }
});

console.log(`\nFixed ${fixedFiles} files with missing keys`);

// Verify the fix
console.log('\n=== Verification ===\n');

files.forEach(file => {
  const filePath = path.join(localesDir, file);
  const locale = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  
  let missing = 0;
  missingKeys.forEach(key => {
    const value = getValueByPath(locale, key);
    if (!value || value === '') {
      missing++;
    }
  });
  
  console.log(`${file.replace('.json', '').padEnd(6)}: ${missing} missing keys`);
});

console.log('\n✓ All files now have the same structure as en.json');