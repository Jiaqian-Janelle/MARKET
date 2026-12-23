"""Check one part file. Usage: python3 research/robot_market/check_part.py FILE   (exit code 1 on errors)"""
import json, re, sys
D = json.load(open(sys.argv[1])); err = []; warn = []
KEYS = 'name segment listed ticker hq country founded stage share revenue shipments valuation funding_total one_line products technology customers manufacturing recent strengths risks sources verify image'.split()
TYPES = {'humanoid', 'wheeled two-arm', 'hand', 'arm', 'cobot', 'AMR', 'quadruped', 'delivery', 'surgical', 'vacuum', 'service'}
DATE = re.compile(r'^\d{4}(-\d{2}(-\d{2})?)?$')
def ok(s): return isinstance(s, dict) and s.get('title') and str(s.get('url', '')).startswith('http') and DATE.match(str(s.get('date', ''))) and str(s['date']) <= '2026-12-23'
def walk(x, p):
    if isinstance(x, str) and ';' in x: err.append(f'semicolon in {p}')
    elif isinstance(x, dict): [walk(v, f'{p}.{k}') for k, v in x.items()]
    elif isinstance(x, list): [walk(v, f'{p}[{i}]') for i, v in enumerate(x)]
for c in D['companies']:
    n = c.get('name'); walk(c, n)
    err += [f'{n}: missing key {k}' for k in KEYS if k not in c]
    if bool(c.get('listed')) != bool(c.get('ticker')): err.append(f'{n}: listed and ticker disagree')
    if c.get('stage') not in ('listed', 'late', 'growth', 'early'): err.append(f'{n}: stage')
    if c.get('verify') not in ('A', 'B', 'S'): err.append(f'{n}: verify')
    for f in ('share', 'revenue', 'shipments', 'valuation', 'funding_total'):
        v = c.get(f) or {}
        if v.get('value') is None: continue
        if not isinstance(v['value'], (int, float)): err.append(f'{n}: {f} is not a number')
        elif f == 'share' and not 0 < v['value'] < 1: err.append(f'{n}: share must be a fraction')
        elif f in ('revenue', 'valuation', 'funding_total') and v['value'] < 1e5: err.append(f'{n}: {f} not in full USD')
        if not ok(v.get('source')): err.append(f'{n}: {f} source')
    for p in c.get('products') or []:
        if p.get('type') not in TYPES: err.append(f"{n}: type {p.get('type')}")
        if p.get('status') not in ('shipping', 'pilot', 'announced'): err.append(f"{n}: status {p.get('status')}")
        if p.get('price_usd') is not None and not ok(p.get('price_source')): err.append(f"{n}: price source {p.get('name')}")
        for k, v in (p.get('specs') or {}).items():
            if v is not None and not isinstance(v, (int, float)): err.append(f"{n}: spec {k} is not a number")
    if not c.get('products'): warn.append(f'{n}: no products')
    if not c.get('sources'): err.append(f'{n}: no sources')
    err += [f"{n}: source {s.get('url')}" for s in c.get('sources') or [] if not ok(s)]
    err += [f'{n}: customer source' for x in c.get('customers') or [] if not ok(x.get('source'))]
    m = c.get('manufacturing') or {}
    if m.get('capacity') and not ok(m.get('source')): err.append(f'{n}: manufacturing source')
    err += [f'{n}: recent event' for r in c.get('recent') or [] if not DATE.match(str(r.get('date', ''))) or not str(r.get('url', '')).startswith('http')]
print(len(D['companies']), 'companies', len(err), 'errors', len(warn), 'warnings')
for e in err[:40]: print('ERROR', e)
for w in warn: print('warn ', w)
sys.exit(1 if err else 0)
