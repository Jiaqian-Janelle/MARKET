"""Merge research/out/out_key_people_*.json into data/source/key_people.json (company id -> people)."""
import json, glob, re
out = {}
try:
    out = json.load(open('data/source/key_people.json'))
except FileNotFoundError:
    pass
for f in sorted(glob.glob('research/out/out_key_people_*.json')):
    for cid, people in json.load(open(f)).items():
        have = {p['name'] for p in out.get(cid, [])}
        for p in people:
            p = {k: (re.sub(r'\s*;\s*', '. ', v) if isinstance(v, str) else v) for k, v in p.items()}
            if p.get('name') and p['name'] not in have:
                out.setdefault(cid, []).append(p)
json.dump(out, open('data/source/key_people.json', 'w'), ensure_ascii=False, indent=1)
print(len(out), 'companies', sum(len(v) for v in out.values()), 'people')
