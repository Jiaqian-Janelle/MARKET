import json, glob, re, collections
def clean(v):
    if isinstance(v, str): return re.sub(r'\s*;\s*', '. ', v).strip()
    if isinstance(v, list): return [clean(x) for x in v]
    if isinstance(v, dict): return {k: clean(x) for k, x in v.items()}
    return v
out, n = {}, collections.Counter()
try:  # keep the profiles already in the repository and update them
    out = json.load(open('data/source/profiles.json'))
except FileNotFoundError:
    pass
for f in sorted(glob.glob('research/out/out_profile_*.json')):
    try: rows = json.load(open(f))
    except Exception as e: print('unreadable', f, e); continue
    for r in rows:
        r = clean(r)
        if not r.get('id'): continue
        if not r.get('sources'):  # unsourced text is not published
            n['skipped_unsourced'] += 1
            continue
        out[r['id']] = r
        n['products'] += bool(r.get('products')); n['core_tech'] += bool(r.get('core_tech'))
        n['financials'] += bool((r.get('financials') or {}).get('revenue')); n['website'] += bool(r.get('website'))
json.dump(out, open('data/source/profiles.json', 'w'), ensure_ascii=False, indent=1)
print(len(out), dict(n))
