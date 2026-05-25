#!/usr/bin/env node
/**
 * Khmer Translation - Replace English values with Khmer
 */

const fs = require('fs');
const path = require('path');

const LOCALES_DIR = path.join(__dirname, '../src/locales');
const filePath = path.join(LOCALES_DIR, 'km.json');

const content = fs.readFileSync(filePath, 'utf8');
const data = JSON.parse(content);

// Khmer translations dictionary
const translations = {
  "Type a message... Use @ to mention": "វាយបញ្ចូលសារ... ប្រើ @ ដើម្បីក្រាប",
  "No digest data available": "គ្មានទិន័យសេចក្តីរីកចំរើន",
  "No recent activity": "គ្មានសកម្មភាពថ្មី",
  "OpenStreetMap": "OpenStreetMap",
  "Order": "លំដាប់",
  "Paste QR code data here...": "បិទភ្ជាប់ទិន័យ QR នៅទីនេះ...",
  "Add a personal note to your request...": "បន្ថែមកំណាយផាសយាទទៅការស្នើ...",
  "Search connections...": "ស្វែងរកទំនាក់ទំនង...",
  "Search languages...": "ស្វែងរកភាសា...",
  "Select category": "ជ្រើសរើសប្រភេទ",
  "Select a language to edit": "ជ្រើសរើសភាសាដើម្បីកែសេ",
  "Show less": "បង្ហាញតិច",
  "Show more": "បង្ហាញច្រើន",
  "Type a message...": "វាយបញ្ចូលសារ...",
  "All Sectors": "គ្រប់វិសាភិក",
  "Appearance": "រូបរាង",
  "City": "ទីក្រុង",
  "Country": "ប្រទេស",
  "Create a strong password": "បង្កើតពាក្យសំងាត់ខ្លាំង",
  "Select Your Sector": "ជ្រើសរើសវិសាភិក",
  "Your full name": "ឈ្មោះពេម៉ាស៊ូបអ្នក",
  "QR Code": "កូដ QR",
  "Light": "ភ្លឺ",
  "Dark": "ងងឹត",
  "System": "ប្រព័ន្ធ",
  "Registered": "បានចុះឈ្មោះ",
  "Upcoming": "នាពេលអនាគសត",
  "Sectors": "វិសាភិក",
  "you@organization.com": "អ្នក@អង្គភាព.com"
};

let count = 0;

function replaceValues(obj) {
  for (const key of Object.keys(obj)) {
    if (typeof obj[key] === 'object' && obj[key] !== null) {
      replaceValues(obj[key]);
    } else if (typeof obj[key] === 'string' && translations[obj[key]]) {
      const oldValue = obj[key];
      obj[key] = translations[obj[key]];
      console.log(`  ${key}: "${oldValue}" → "${obj[key]}"`);
      count++;
    }
  }
}

replaceValues(data);

fs.writeFileSync(filePath, JSON.stringify(data, null, 2) + '\n');
console.log(`\n✅ Replaced ${count} values in km.json`);