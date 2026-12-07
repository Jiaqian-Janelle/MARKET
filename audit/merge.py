"""Merge audit/out_*.json into data/source/audit_fixes.json (keyed by company name)."""
import json, glob, pathlib
R = pathlib.Path(__file__).resolve().parents[1]
out = {}
for f in sorted(glob.glob(str(R / 'audit' / 'out_*.json'))):
    for r in json.load(open(f)):
        out[r['name']] = r
json.dump(out, open(R / 'data' / 'source' / 'audit_fixes.json', 'w'), ensure_ascii=False, indent=1)
import collections
print(len(out), collections.Counter(r['verify'] for r in out.values()), sum(1 for r in out.values() if r.get('fixes')))
