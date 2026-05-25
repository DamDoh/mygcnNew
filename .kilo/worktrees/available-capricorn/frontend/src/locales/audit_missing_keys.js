#!/usr/bin/env node
/**
 * Audit script: Find all t() calls in the codebase and identify which keys
 * are missing from en.json.
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname);
const SRC_DIR = path.join(__dirname, '..');
const EN_PATH = path.join(LOCALES_DIR, 'en.json');

// Load en.json
const en = JSON.parse(fs.readFileSync(EN_PATH, 'utf8'));

// Recursively get all keys
function getAllKeys(obj, prefix = '') {
  let keys = new Set();
  for (const k of Object.keys(obj)) {
    const full = prefix ? `${prefix}.${k}` : k;
    if (typeof obj[k] === 'object' && obj[k] !== null && !Array.isArray(obj[k])) {
      for (const sub of getAllKeys(obj[k], full)) keys.add(sub);
    } else {
      keys.add(full);
    }
  }
  return keys;
}

const enKeys = getAllKeys(en);

// Collect all source files (.jsx, .js in src, excluding locales)
function walk(dir, results = []) {
  for (const item of fs.readdirSync(dir)) {
    const full = path.join(dir, item);
    const stat = fs.statSync(full);
    if (stat.isDirectory()) {
      if (item === 'node_modules' || item === 'locales' || item === '__tests__') continue;
      walk(full, results);
    } else if (/\.(jsx|js)$/.test(item) && !item.endsWith('.test.js') && !item.endsWith('.test.jsx')) {
      results.push(full);
    }
  }
  return results;
}

const files = walk(SRC_DIR);

// Extract all t('...') calls - supporting both single and double quotes
// Matches: t('key'), t("key"), t('key', 'default'), t(`key`)
// Also matches: i18n.t('key')
const tCallPatterns = [
  /\bt\s*\(\s*['"`]([a-zA-Z][\w.]+)['"`]/g,
  /\bi18n\.t\s*\(\s*['"`]([a-zA-Z][\w.]+)['"`]/g,
];

const usedKeys = new Map(); // key -> [files]

for (const file of files) {
  const content = fs.readFileSync(file, 'utf8');
  const relPath = path.relative(SRC_DIR, file);
  for (const pat of tCallPatterns) {
    pat.lastIndex = 0;
    let m;
    while ((m = pat.exec(content)) !== null) {
      const key = m[1];
      if (!usedKeys.has(key)) usedKeys.set(key, new Set());
      usedKeys.get(key).add(relPath);
    }
  }
}

console.log(`Total unique t() keys used in codebase: ${usedKeys.size}`);
console.log(`Total keys in en.json: ${enKeys.size}`);

// Find missing: used in code but not in en.json
// Exclude plural base keys (i18next automatically resolves them via _one/_other suffixes)
const missing = [];
for (const [key, fileSet] of usedKeys) {
  if (enKeys.has(key)) continue;
  // Check plural variants: if <key>_one or <key>_other exists, skip
  if (enKeys.has(`${key}_one`) || enKeys.has(`${key}_other`)) continue;
  missing.push({ key, files: Array.from(fileSet) });
}

console.log(`\n=== MISSING KEYS: ${missing.length} ===\n`);
missing.sort((a, b) => a.key.localeCompare(b.key));
for (const m of missing) {
  console.log(`${m.key}`);
  for (const f of m.files) console.log(`   - ${f}`);
}

// Save to file
fs.writeFileSync(
  path.join(LOCALES_DIR, 'missing_in_en.json'),
  JSON.stringify(
    { total: missing.length, keys: missing.map(m => ({ key: m.key, files: m.files })) },
    null,
    2
  )
);
console.log(`\nSaved results to: missing_in_en.json`);
