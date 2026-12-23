"""Validate data/source/robot_market.json before it is published.
Usage: python3 research/robot_market/validate.py   (exit code 1 on errors)"""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
D = json.loads((ROOT / 'data/source/robot_market.json').read_text())
SEG = {'humanoid', 'industrial_arm', 'mobile', 'service'}
err, warn = [], []
def src_ok(s): return isinstance(s, dict) and str(s.get('url', '')).startswith('http') and re.match(r'^\d{4}(-\d{2}(-\d{2})?)?$', str(s.get('date', '')))
def walk(x, path=''):
    if isinstance(x, str) and ';' in x: err.append(f'semicolon in {path}')
    elif isinstance(x, dict): [walk(v, f'{path}.{k}') for k, v in x.items()]
    elif isinstance(x, list): [walk(v, f'{path}[{i}]') for i, v in enumerate(x)]
walk(D)
names = set()
for s in D['segments']:
    if s['key'] not in SEG: err.append(f"unknown segment {s['key']}")
    for k in ('name', 'share_basis', 'note'):
        if not s.get(k): warn.append(f"segment {s['key']} missing {k}")
for c in D['companies']:
    n = c.get('name'); tag = f'{n}'
    if n in names: err.append(f'duplicate {n}')
    names.add(n)
    if c.get('segment') not in SEG: err.append(f'{tag}: segment')
    if c.get('listed') is True and not c.get('ticker'): err.append(f'{tag}: listed without ticker')
    if c.get('listed') is False and c.get('ticker'): err.append(f'{tag}: ticker but listed false')
    sh = c.get('share') or {}
    if sh.get('value') is not None and not src_ok(sh.get('source')): err.append(f'{tag}: share without dated source')
    for f in ('revenue', 'shipments', 'valuation', 'funding_total'):
        v = c.get(f) or {}
        if isinstance(v, dict) and v.get('value') is not None and not src_ok(v.get('source')): err.append(f'{tag}: {f} without dated source')
    for p in c.get('products') or []:
        if p.get('price_usd') is not None and not src_ok(p.get('price_source')): err.append(f"{tag}: price of {p.get('name')} without source")
    if not c.get('products'): warn.append(f'{tag}: no products')
    if not c.get('sources'): err.append(f'{tag}: no sources')
    im = c.get('image')
    if im:
        LIC = ('CC0', 'public domain', 'CC BY 4.0', 'CC BY 3.0', 'CC BY 2.0', 'CC BY-SA 4.0', 'CC BY-SA 3.0', 'CC BY-SA 2.0', 'press kit')
        if im.get('licence') not in LIC: err.append(f"{tag}: image licence {im.get('licence')!r} not allowed")
        if not str(im.get('page', '')).startswith('http') or not im.get('credit'): err.append(f'{tag}: image needs page and credit')
        f = ROOT / str(im.get('file', ''))
        if not f.is_file(): err.append(f'{tag}: image file missing {f.name}')
        elif f.stat().st_size > 300_000: warn.append(f'{tag}: image over 300 KB')
print(f"{len(D['companies'])} companies, {len(D['segments'])} segments, {len(err)} errors, {len(warn)} warnings")
for e in err[:40]: print('ERROR', e)
for w in warn[:15]: print('warn ', w)
sys.exit(1 if err else 0)
