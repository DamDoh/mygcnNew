#!/usr/bin/env python3
"""
Translate all missing and empty keys in locale files.
Uses Google Translate with checkpointing for reliability.
"""
import json, time, pickle, os
from pathlib import Path
from deep_translator import GoogleTranslator

LOCALE_DIR = Path('/app/frontend/src/locales')
EN_FILE = LOCALE_DIR / 'en.json'
AUDIT_FILE = LOCALE_DIR / 'comprehensive_audit_report.json'
CKPT_FILE = LOCALE_DIR / 'translate_ckpt.pkl'

LANG_CODES = {
    'ar':'ar','bg':'bg','cs':'cs','de':'de','es':'es','fil':'tl','fr':'fr',
    'ha':'ha','he':'iw','hi':'hi','hu':'hu','kk':'kk','km':'km','ko':'ko',
    'ky':'ky','mn':'mn','ms':'ms','ne':'ne','pl':'pl','pt':'pt','ro':'ro',
    'ru':'ru','sw':'sw','tg':'tg','th':'th','tk':'tk','tr':'tr','uk':'uk',
    'uz':'uz','vi':'vi','yo':'yo','zh':'zh-CN','zu':'zu'
}

def flatten(d, p=''):
    r = {}
    if isinstance(d, dict):
        for k, v in d.items():
            np = f'{p}.{k}' if p else k
            if isinstance(v, dict): r.update(flatten(v, np))
            else: r[np] = v
    return r

def unflatten(d):
    result = {}
    for key, value in d.items():
        if '.' not in key: result[key] = value
        else:
            parts = key.split('.')
            current = result
            for part in parts[:-1]:
                if part not in current: current[part] = {}
                current = current[part]
            current[parts[-1]] = value
    return result

def is_placeholder(v):
    if not v or not str(v).strip(): return True
    import re
    bad = [r'^TODO.*',r'^FIXME.*',r'^Translate.*',r'^Translat.*',
           r'^[Tt]ranslate me.*',r'^[Nn]eeds translation.*',r'^[Mm]issing.*',
           r'^[Uu]ntranslated.*',r'^.{0,5}$',r'^[\s\W]*$',r'^"+"$',r'^<.*>\s*$']
    s = str(v).strip()
    return any(re.match(p, s) for p in bad)

# Load reference
with open(EN_FILE) as f: en_data = json.load(f)
en_flat = flatten(en_data)
print(f"Loaded {len(en_flat)} reference keys")

# Load audit
with open(AUDIT_FILE) as f: audit = json.load(f)

# Load checkpoint
if os.path.exists(CKPT_FILE):
    with open(CKPT_FILE,'rb') as f: ckpt = pickle.load(f)
    print(f"Resuming from checkpoint: {ckpt}")
else:
    ckpt = {'next_lang': 0}
    print("Starting fresh")

langs = list(LANG_CODES.keys())
start_idx = ckpt.get('next_lang', 0)

for i in range(start_idx, len(langs)):
    lang = langs[i]
    target = LANG_CODES[lang]
    filepath = LOCALE_DIR / f'{lang}.json'
    
    if not filepath.exists():
        print(f"[{lang}] File missing, skipping")
        ckpt['next_lang'] = i + 1
        with open(CKPT_FILE,'wb') as f: pickle.dump(ckpt, f)
        continue
    
    lang_audit = audit['per_language'].get(lang, {})
    missing = lang_audit.get('missing_keys', [])
    empty = lang_audit.get('empty_keys', [])
    
    if not missing and not empty:
        print(f"[{lang}] Already complete")
        ckpt['next_lang'] = i + 1
        with open(CKPT_FILE,'wb') as f: pickle.dump(ckpt, f)
        continue
    
    print(f"\n{'='*60}")
    print(f"[{lang}] {len(missing)} missing + {len(empty)} empty = {len(missing)+len(empty)} total")
    
    with open(filepath) as f: data = json.load(f)
    flat = flatten(data)
    
    translator = GoogleTranslator(source='en', target=target)
    translated = 0
    
    # Translate missing keys
    for key in missing:
        if key not in en_flat: continue
        try:
            tr = translator.translate(en_flat[key])
            if tr and not is_placeholder(tr):
                flat[key] = tr
                translated += 1
            time.sleep(0.05)
        except Exception as e:
            print(f"  Error '{key}': {e}")
    
    # Translate empty keys
    for key in empty:
        if key not in en_flat: continue
        try:
            tr = translator.translate(en_flat[key])
            if tr and not is_placeholder(tr):
                flat[key] = tr
                translated += 1
            time.sleep(0.05)
        except Exception as e:
            print(f"  Error '{key}': {e}")
    
    # Save
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(unflatten(flat), f, ensure_ascii=False, indent=2)
    
    print(f"[{lang}] ✓ Done: {translated} keys translated")
    ckpt['next_lang'] = i + 1
    with open(CKPT_FILE,'wb') as f: pickle.dump(ckpt, f)

# Cleanup
if os.path.exists(CKPT_FILE):
    os.remove(CKPT_FILE)

print("\n" + "="*60)
print("ALL LANGUAGES TRANSLATED SUCCESSFULLY!")
print("="*60)
