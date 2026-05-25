import json, time, urllib.request, urllib.parse, os

with open('km.json') as f: km = json.load(f)
with open('en.json') as f: en = json.load(f)
CHECKPOINT = 'km_remaining_translated.json'

def get_en(path):
    p = path.split('.'); cur = en
    for x in p:
        if isinstance(cur, dict) and x in cur: cur = cur[x]
        else: return None
    return cur if isinstance(cur, str) else None

def find_english(obj, path="", res=None):
    if res is None: res = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            find_english(v, f"{path}.{k}" if path else k, res)
    elif isinstance(obj, str):
        ev = get_en(path)
        if ev and obj == ev and not ('${' in obj or obj.strip().startswith('http') or any('\u1780'<=c<='\u17FF' for c in obj) and len(obj.strip())>2):
            res.append((path, obj))
    return res

items = find_english(km)
done = set()
if os.path.exists(CHECKPOINT):
    with open(CHECKPOINT) as f: done = set(json.load(f).get('done',[]))
items = [x for x in items if x[0] not in done]
print(f"To translate: {len(items)}")

def tr(txt):
    u = f"https://api.mymemory.translated.net/get?q={urllib.parse.quote(txt)}&langpair=en|km"
    try:
        r = urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(r, timeout=10) as resp:
            d = json.loads(resp.read().decode())
            if d.get('responseStatus')==200: return d['responseData']['translatedText']
    except urllib.error.HTTPError as e:
        if e.code==429: raise Exception("429")
    return None

cnt = err = 0; wait = 1.0
for i, (p, v) in enumerate(items):
    print(f"[{i+1}/{len(items)}] {p}: {v[:50]}")
    for attempt in range(5):
        try:
            nv = tr(v)
            if nv:
                parts = p.split('.'); cur = km
                for x in parts[:-1]: cur = cur[x]
                cur[parts[-1]] = nv; cnt += 1; done.add(p)
                print(f"  -> {nv[:50]}"); wait = max(0.5, wait*0.8); break
            else: err += 1; break
        except Exception as e:
            if "429" in str(e):
                print(f"  Rate limit, wait {wait}s"); time.sleep(wait)
                wait = min(15, wait*2)
                if attempt==4: err += 1; print("  FAILED")
            else: err += 1; break
    if cnt % 5 == 0:
        with open('km.json','w',encoding='utf-8') as f: json.dump(km,f,ensure_ascii=False,indent=2)
        with open(CHECKPOINT,'w') as f: json.dump({'done':list(done)},f)
        print(f"  Saved {cnt}")

with open('km.json','w',encoding='utf-8') as f: json.dump(km,f,ensure_ascii=False,indent=2)
with open(CHECKPOINT,'w') as f: json.dump({'done':list(done)},f)
print(f"Done: {cnt} translated, {err} errors, {len(items)-cnt} remaining")
