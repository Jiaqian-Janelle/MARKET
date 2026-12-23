"""Merge part files, fixes.json and images.json into data/source/robot_market.json.
Usage: python3 research/robot_market/merge.py"""
import json, pathlib, re
H = pathlib.Path(__file__).resolve().parent; ROOT = H.parents[1]
load = lambda p, d: json.loads(p.read_text()) if p.exists() else d
SEG = load(H / 'segments.json', []); FIX = load(H / 'fixes.json', {}); IMG = load(H / 'images.json', {}); GAP = load(H / 'gaps.json', {})
seen, out = {}, []
for s in SEG:
    for k in ('listed', 'startup'):
        for c in load(H / f"part_{s['key']}_{k}.json", {'companies': []})['companies']:
            n = c['name']
            if n in seen:  # keep the first record, fill its gaps from the second
                a = seen[n]
                a['products'] = (a.get('products') or []) + [p for p in c.get('products') or [] if p['name'] not in {q['name'] for q in a.get('products') or []}]
                for f, v in c.items():
                    old = a.get(f)
                    if old in (None, [], '') or (isinstance(old, dict) and 'value' in old and old['value'] is None): a[f] = v
                continue
            seen[n] = c; out.append(c)
drop = []
# The page labels funding_total "Funding raised", so single rounds and partial totals move to the text instead.
PART = re.compile(r'\bonly\b|\bone\b.*round|IPO proceeds|not all money|not the total|databases differ|^total (at|after) ', re.I)
def partial_funding(c):
    v = c.get('funding_total')
    if v and v.get('value') and PART.search(v.get('note') or ''):
        c['strengths'] = f"{(c.get('strengths') or '').strip()} Disclosed funding of about ${v['value'] / 1e6:,.0f} million ({v['note'][0].lower() + v['note'][1:] if not v['note'].startswith(('Series', 'IPO', 'A2')) else v['note']}, {v['date']}).".strip()
        if v['source']['url'] not in {x['url'] for x in c['sources']}: c['sources'].append(v['source'])
        c['funding_total'] = None
for c in out:
    f = FIX.get(c['name'], {})
    if f.get('_drop'): drop.append(c['name']); continue
    for k, v in GAP.get(c['name'], {}).items():  # second pass facts only fill gaps, sources are appended
        if k == 'sources': c['sources'] = c['sources'] + [x for x in v if x['url'] not in {y['url'] for y in c['sources']}]
        elif k in ('strengths', 'risks', 'one_line'): c[k] = v
        elif not c.get(k) or (isinstance(c[k], dict) and 'value' in c[k] and c[k]['value'] is None): c[k] = v
    c.update(f)
    partial_funding(c)
    c['image'] = IMG.get(c['name'])
    for k in ('revenue', 'shipments', 'share', 'valuation', 'funding_total'):  # no template text on empty facts
        if isinstance(c.get(k), dict) and c[k].get('value') is None: c[k] = None
out = [c for c in out if c['name'] not in drop]
used = {c['segment'] for c in out}
D = {'as_of': '2026-12-23', 'segments': [s for s in SEG if s['key'] in used], 'companies': out}
(ROOT / 'data/source/robot_market.json').write_text(json.dumps(D, ensure_ascii=False, indent=1) + '\n')
for s in D['segments']:
    L = [c for c in out if c['segment'] == s['key']]
    print(s['key'], len(L), 'listed', sum(c['listed'] for c in L), 'private', sum(not c['listed'] for c in L), 'images', sum(bool(c['image']) for c in L))
