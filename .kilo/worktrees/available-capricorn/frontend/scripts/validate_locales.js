#!/usr/bin/env node
const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const files = ['km','ar','he','th','zh','ko','hi','ru','uk','bg','kk','ky','mn','tg','uz','ne'];

console.log('Validating JSON files...');
console.log('='.repeat(50));

let allValid = true;

files.forEach(f => {
  const filePath = path.join(LOCALES_DIR, f + '.json');
  try {
    const content = fs.readFileSync(filePath, 'utf8');
    const json = JSON.parse(content);
    console.log(`${f}.json: ✅ Valid (${Object.keys(json).length} top keys)`);
  } catch (e) {
    console.log(`${f}.json: ❌ ERROR - ${e.message}`);
    allValid = false;
  }
});

console.log('='.repeat(50));
console.log(allValid ? 'All files valid ✅' : 'Some files have errors ❌');
process.exit(allValid ? 0 : 1);