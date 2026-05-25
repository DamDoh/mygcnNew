import json
from pathlib import Path

def flatten(d, p=''):
    r = {}
    if isinstance(d, dict):
        for k, v in d.items():
            np = f'{p}.{k}' if p else k
            if isinstance(v, dict):
                r.update(flatten(v, np))
            else:
                r[np] = v
    return r

locales = ['ar', 'bg', 'cs', 'de', 'es', 'fil', 'fr', 'ha', 'he', 'hi', 'hu', 'kk', 'km', 'ko', 'ky', 'mn', 'ms', 'ne', 'pl', 'pt', 'ro', 'ru', 'sw', 'tg', 'th', 'tk', 'tr', 'uk', 'uz', 'vi', 'yo', 'zh', 'zu']

for lang in locales:
    fp = Path(f'frontend/src/locales/{lang}.json')
    if fp.exists():
        data = json.load(open(fp))
        flat = flatten(data)
        # Check crisis keys
        crisis_keys = [k for k in flat if k.startswith('crisis.')]
        # Check empty common keys
        empty_common = [k for k in flat if k.startswith('common.') and (not flat[k] or not str(flat[k]).strip())]
        print(f"{lang}: total={len(flat)}, crisis={len(crisis_keys)}, empty_common={len(empty_common)}")
    else:
        print(f"{lang}: FILE MISSING")
