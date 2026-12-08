"""Merge research/out/out_people_links_*.json into data/source/people_links.json (person id -> links)."""
import json, glob, re
out = {}
try:
    out = json.load(open('data/source/people_links.json'))
except FileNotFoundError:
    pass
ok = re.compile(r'^https://')
for f in sorted(glob.glob('research/out/out_people_links_*.json')):
    for pid, links in json.load(open(f)).items():
        clean = {k: v for k, v in links.items() if isinstance(v, str) and ok.match(v)}
        if 'linkedin.com' in clean.get('photo', '') or 'twimg.com' in clean.get('photo', ''):
            clean.pop('photo', None)  # photos only from official or openly licensed sources
        if clean:
            out.setdefault(pid, {}).update(clean)
json.dump(out, open('data/source/people_links.json', 'w'), ensure_ascii=False, indent=1)
print(len(out), 'people', sum(1 for v in out.values() if v.get('photo')), 'with photo')
