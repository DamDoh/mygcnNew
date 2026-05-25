#!/usr/bin/env node
const fs = require('fs');
const d = JSON.parse(fs.readFileSync('src/locales/km.json', 'utf8'));

let count = 0;
const englishValues = [];

function r(obj) {
  for (const k in obj) {
    if (typeof obj[k] === 'object' && obj[k] !== null) {
      r(obj[k]);
    } else if (typeof obj[k] === 'string' && /^[A-Z]/.test(obj[k])) {
      count++;
      englishValues.push(`${k}: ${obj[k]}`);
    }
  }
}

r(d);

console.log('Total English values in km.json:', count);
console.log('\nFirst 30 examples:');
englishValues.slice(0, 30).forEach(v => console.log('  ', v));