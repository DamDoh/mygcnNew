#!/usr/bin/env python3
import sys, json, time, re
from pathlib import Path
from deep_translator import GoogleTranslator

LOCALE_DIR = Path('/app/frontend/src/locales')
EN_FILE = LOCALE_DIR / 'en.json'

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

lang = sys.argv[1]
target = {'ar':'ar','bg':'bg','cs':'cs','de':'de','es':'es','fil':'tl','fr':'fr','ha':'ha','he':'iw','hi':'hi','hu':'hu','kk':'kk','km':'km','ko':'ko','ky':'ky','mn':'mn','ms':'ms','ne':'ne','pl':'pl','pt':'pt','ro':'ro','ru':'ru','sw':'sw','tg':'tg','th':'th','tk':'tk','tr':'tr','uk':'uk','uz':'uz','vi':'vi','yo':'yo','zh':'zh-CN','zu':'zu'}[lang]

with open(EN_FILE) as f: en_data = json.load(f)
en_flat = flatten(en_data)

filepath = LOCALE_DIR / f'{lang}.json'
with open(filepath) as f: data = json.load(f)
flat = flatten(data)

missing = [k for k in en_flat if k not in flat]
print(f"[{lang}] Missing keys: {len(missing)}")

if not missing:
    print(f"[{lang}] Already complete!")
    sys.exit(0)

translator = GoogleTranslator(source='en', target=target)
translated = 0
for key in missing:
    en_text = en_flat[key]
    try:
        tr = translator.translate(en_text)
        if tr:
            flat[key] = tr
            translated += 1
        time.sleep(0.05)
    except Exception as e:
        print(f"  Error on '{key}': {e}")

with open(filepath, 'w', encoding='utf-8') as f:
    json.dump(unflatten(flat), f, ensure_ascii=False, indent=2)

print(f"[{lang}] ✓ Added {translated}/{len(missing)} translations")
