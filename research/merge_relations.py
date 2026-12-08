"""Add researched relationships to data/source/relations.json (additive, de-duplicated)."""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
P = ROOT / 'data' / 'source' / 'relations.json'
TYPES = {'parent', 'stake', 'acquired', 'spinout', 'customer', 'partner', 'invest'}
d = json.loads(P.read_text())
have = {(r[0], r[1], r[2]) for r in d['relations']}
targets = {t['name'] for t in json.loads((ROOT / 'research' / 'inputs' / 'relations_targets.json').read_text())}
added = skipped = 0
for f in sys.argv[1:]:
    for r in json.loads(pathlib.Path(f).read_text()):
        if len(r) < 4 or r[2] not in TYPES or r[0] not in targets or ';' in r[3] or not str(r[4] if len(r) > 4 else '').startswith('http'):
            skipped += 1; continue
        if (r[0], r[1], r[2]) in have:
            continue
        d['relations'].append([r[0], r[1], r[2], r[3]] + ([r[4]] if len(r) > 4 else []))
        have.add((r[0], r[1], r[2])); added += 1
P.write_text(json.dumps(d, ensure_ascii=False, indent=1))
print(f'added {added}, skipped {skipped} malformed rows')
