#!/usr/bin/env python3
import json, os, time, pickle
from deep_translator import GoogleTranslator

en = json.load(open('en.json'))
def flatten(d, prefix=''):
    out = {}
    if isinstance(d, dict):
        for k,v in d.items():
            if isinstance(v, (dict, list)):
                out.update(flatten(v, f'{prefix}.{k}' if prefix else k))
            else:
                out[f'{prefix}.{k}' if prefix else k] = v
    return out
en_flat = flatten(en)

def is_intentional(v, k):
    if '$' in v or '{' in v: return True
    if v in ['s', '']: return True
    if k.startswith('toast.') and '.' in v and not v.startswith('http') and ' ' not in v: return True
    if v.startswith(('http://', 'https://', 'noreply@', 'you@', '${')): return True
    if any(x in v for x in ['example.com', 'amazon.com', 'zoom.us', 'linkedin.com', 'yourwebsite', 'hooks.slack.com', 'yourdomain.com', 'OpenStreetMap', 'Cisco Webex', 'AI Pulse', 'Outlook / Office 365', 'Cross-Sector Network', 'Pulse AI', 'TBD', 'RSVP', 'URL', 'Postal/Zip code', 'Postal Code']): return True
    if v.isupper() and len(v) <= 5: return True
    return False

locales = ['ar.json', 'es.json', 'ro.json', 'ru.json', 'tg.json', 'tr.json', 'uz.json', 'yo.json']
ckpt_file = f'translate_worker{gi+1}.ckpt'
ckpt = {}
if os.path.exists(ckpt_file):
    with open(ckpt_file, 'rb') as f:
        ckpt = pickle.load(f)

total_translated = 0
for locale_file in locales:
    if locale_file in ckpt and ckpt[locale_file] >= 1000:
        print(f'✓ {locale_file}: already done')
        continue
    lang = locale_file.replace('.json', '')
    target = {'zh': 'zh-CN', 'he': 'iw', 'fil': 'tl', 'ha': 'ha', 'uz': 'uz'}.get(lang, lang)
    with open(locale_file) as f:
        data = json.load(f)
    flat = flatten(data)
    to_translate = [(k, flat[k]) for k in flat if k in en_flat and isinstance(flat[k], str) and flat[k] == en_flat[k] and flat[k].isascii() and not is_intentional(flat[k], k)]
    total = len(to_translate)
    done = ckpt.get(locale_file, 0)
    remaining = to_translate[done:]
    print(f'\n{locale_file}: {done}/{total} done, {len(remaining)} remaining')
    translator = GoogleTranslator(source='en', target=target)
    file_done = 0
    for i, (k, v) in enumerate(remaining):
        try:
            result = translator.translate(v)
            if result and result != v:
                flat[k] = result
                file_done += 1
                total_translated += 1
                if (done + file_done) % 10 == 0:
                    ckpt[locale_file] = done + file_done
                    with open(ckpt_file, 'wb') as f:
                        pickle.dump(ckpt, f)
                    def unflatten(d):
                        r = {}
                        for key, value in d.items():
                            if '.' not in key:
                                r[key] = value
                            else:
                                parts = key.split('.')
                                c = r
                                for part in parts[:-1]:
                                    if part not in c: c[part] = {}
                                    c = c[part]
                                c[parts[-1]] = value
                        return r
                    with open(locale_file, 'w', encoding='utf-8') as f:
                        json.dump(unflatten(flat), f, ensure_ascii=False, indent=2)
                    print(f'  Checkpoint: {done+file_done}/{total}')
        except Exception as e:
            if file_done % 50 == 0:
                print(f'  Error: {e}')
        time.sleep(0.02)
    ckpt[locale_file] = total
    with open(ckpt_file, 'wb') as f:
        pickle.dump(ckpt, f)
    def unflatten(d):
        r = {}
        for key, value in d.items():
            if '.' not in key:
                r[key] = value
            else:
                parts = key.split('.')
                c = r
                for part in parts[:-1]:
                    if part not in c: c[part] = {}
                    c = c[part]
                c[parts[-1]] = value
        return r
    with open(locale_file, 'w', encoding='utf-8') as f:
        json.dump(unflatten(flat), f, ensure_ascii=False, indent=2)
    print(f'✓ {locale_file} complete: {file_done} translated')
print(f'\nWorker {gi+1} done: {total_translated} translations')