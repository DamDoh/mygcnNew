import json, os, time, pickle
from googletrans import Translator

# Files with remaining untranslated strings
files = ['pt.json', 'tg.json', 'th.json', 'tk.json', 'uk.json', 'uz.json', 'yo.json', 'zh.json', 'zu.json']
langs = {
    'pt.json': 'pt', 'tg.json': 'tg', 'th.json': 'th', 'tk.json': 'tk',
    'uk.json': 'uk', 'uz.json': 'uz', 'yo.json': 'yo', 'zh.json': 'zh-CN', 'zu.json': 'zu'
}

with open('en.json') as f: en = json.load(f)
def flatten(d, p=''):
    r = {}
    if isinstance(d, dict):
        for k, v in d.items():
            np = f'{p}.{k}' if p else k
            if isinstance(v, dict): r.update(flatten(v, np))
            else: r[np] = v
    return r
en_s = flatten(en)

# Checkpoint
ckpt_file = '/tmp/finish_remaining_ckpt.pkl'
if os.path.exists(ckpt_file):
    with open(ckpt_file, 'rb') as f:
        ckpt = pickle.load(f)
    print(f'Resuming from checkpoint')
else:
    ckpt = {f: 0 for f in files}

translator = Translator()
total_translated = 0

for fname in files:
    done = ckpt.get(fname, 0)
    with open(fname) as f: data = json.load(f)
    f_s = flatten(data)
    to_t = [(p, v) for p, v in f_s.items() if p in en_s and v == en_s[p] and isinstance(v, str)]
    total = len(to_t)
    remaining = to_t[done:]
    
    if done >= total:
        print(f'{fname}: complete ({total} total)')
        continue
    
    lang = langs[fname]
    print(f'\n{fname}: {done}/{total} done, {len(remaining)} remaining')
    file_done = 0
    
    for p, text in remaining:
        try:
            res = translator.translate(text, dest=lang)
            parts = p.split('.')
            cur = data
            for part in parts[:-1]:
                cur = cur[part]
            cur[parts[-1]] = res.text
            file_done += 1
            total_translated += 1
            
            if (done + file_done) % 20 == 0:
                ckpt[fname] = done + file_done
                with open(ckpt_file, 'wb') as cf:
                    pickle.dump(ckpt, cf)
                with open(fname, 'w') as wf:
                    json.dump(data, wf, ensure_ascii=False, indent=2)
                print(f'  Checkpoint: {done + file_done}/{total}')
        except Exception as e:
            if file_done % 50 == 0:
                print(f'  Error: {e}')
        time.sleep(0.12)
    
    ckpt[fname] = total
    with open(ckpt_file, 'wb') as cf:
        pickle.dump(ckpt, cf)
    with open(fname, 'w') as wf:
        json.dump(data, wf, ensure_ascii=False, indent=2)
    print(f'  ✓ {fname} finished: {file_done} translated')

print(f'\n=== FINISHED ===')
print(f'Total translated in this run: {total_translated}')
if os.path.exists(ckpt_file):
    os.remove(ckpt_file)
print('All remaining strings translated!')
EOF
