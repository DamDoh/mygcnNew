const fs = require('fs');
const https = require('https');

const en = JSON.parse(fs.readFileSync('./src/locales/en.json', 'utf8'));
let sw = JSON.parse(fs.readFileSync('./src/locales/sw.json', 'utf8'));

function getValue(obj, path) {
  const parts = path.split('.');
  let cur = obj;
  for (let p of parts) {
    if (cur && cur[p]) cur = cur[p];
    else return null;
  }
  return cur;
}

function setValue(obj, path, value) {
  const parts = path.split('.');
  let cur = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    if (!cur[parts[i]]) cur[parts[i]] = {};
    cur = cur[parts[i]];
  }
  cur[parts[parts.length - 1]] = value;
}

let untranslated = [];
function check(obj, prefix='') {
  for (let k in obj) {
    const fullKey = prefix ? prefix + '.' + k : k;
    if (typeof obj[k] === 'object' && obj[k] !== null) {
      check(obj[k], fullKey);
    } else {
      const enVal = getValue(en, fullKey);
      if (enVal && obj[k] === enVal && /[a-zA-Z]/.test(enVal)) {
        untranslated.push({key: fullKey, value: enVal});
      }
    }
  }
}
check(sw);
console.log('Found ' + untranslated.length + ' untranslated values');

function translate(text, targetLang) {
  return new Promise((resolve) => {
    const encoded = encodeURIComponent(text);
    const url = 'https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=' + targetLang + '&dt=t&q=' + encoded;
    https.get(url, (res) => {
      let d = '';
      res.on('data', chunk => d += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(d);
          resolve(json[0][0][0] || text);
        } catch (e) { resolve(text); }
      });
    }).on('error', () => resolve(text));
  });
}

async function translateAll() {
  const batchSize = 10;
  let completed = 0;
  
  for (let i = 0; i < untranslated.length; i += batchSize) {
    const batch = untranslated.slice(i, i + batchSize);
    console.log('Translating ' + (i+1) + '-' + Math.min(i+batchSize, untranslated.length) + ' of ' + untranslated.length);
    
    const promises = batch.map(async (item) => {
      const t = await translate(item.value, 'sw');
      setValue(sw, item.key, t);
      return t;
    });
    
    await Promise.all(promises);
    completed += batch.length;
    
    // Save after each batch
    fs.writeFileSync('./src/locales/sw.json', JSON.stringify(sw, null, 2));
    console.log('Saved checkpoint at ' + completed + ' translations');
    
    await new Promise(r => setTimeout(r, 200));
  }
  
  console.log('\n✓ Saved sw.json - COMPLETE');
}

translateAll();