"""Find freely licensed photos on Wikimedia Commons for companies that have no image yet. No LLM needed.
For each company without an image it searches Commons files for the flagship product and the company name, keeps
only CC0, public domain, CC BY and CC BY-SA files, and writes candidates to research/robot_market/image_candidates.json
(top 3 per company, with licence, author, size and a thumbnail URL). A person or Claude then looks at each candidate
and accepts it with: python3 research/robot_market/find_images.py --accept "<company>" <n>
which downloads a 640 px version to assets/robots/<id>.jpg and writes the image block into robot_market.json.
"""
import json, pathlib, re, sys, time, urllib.parse, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[2]
F = ROOT / 'data/source/robot_market.json'; CF = ROOT / 'research/robot_market/image_candidates.json'
API = 'https://commons.wikimedia.org/w/api.php'
UA = {'User-Agent': 'PhysicalAIAtlas/1.0 (hello@repererobotics.com)'}
OK = re.compile(r'^(CC0|Public domain|PD|CC BY(-SA)? [0-9.]+)', re.I)


def api(**q):
    q.update(format='json', formatversion=2)
    with urllib.request.urlopen(urllib.request.Request(API + '?' + urllib.parse.urlencode(q), headers=UA), timeout=30) as r:
        return json.loads(r.read())


def norm_lic(s):
    s = re.sub(r'<[^>]+>', '', s or '').strip()
    if re.match(r'^(cc0)', s, re.I): return 'CC0'
    if re.match(r'^(public domain|pd)', s, re.I): return 'public domain'
    m = re.match(r'^CC BY(-SA)? ([0-9.]+)', s, re.I)
    return f"CC BY{(m.group(1) or '').upper()} {m.group(2)}" if m else None


def search(term):
    r = api(action='query', generator='search', gsrsearch=f'{term} filetype:bitmap', gsrnamespace=6, gsrlimit=8,
            prop='imageinfo', iiprop='url|extmetadata|size', iiurlwidth=640)
    out = []
    for p in (r.get('query') or {}).get('pages', []):
        ii = (p.get('imageinfo') or [{}])[0]; md = ii.get('extmetadata') or {}
        lic = norm_lic((md.get('LicenseShortName') or {}).get('value'))
        if not lic or (md.get('NonFree') or {}).get('value') == 'true':
            continue
        out.append(dict(title=p['title'], page=ii.get('descriptionurl'), thumb=ii.get('thumburl'), width=ii.get('width'), height=ii.get('height'),
                        licence=lic, credit=re.sub(r'<[^>]+>', '', (md.get('Artist') or {}).get('value', '')).strip()[:120], term=term))
    return out


def slug(n): return re.sub(r'[^a-z0-9]+', '-', n.lower()).strip('-')


def find():
    D = json.loads(F.read_text()); C = {}
    for c in D['companies']:
        if c.get('image'): continue
        prod = ((c.get('products') or [{}])[0] or {}).get('name') or ''
        seen, cand = set(), []
        for t in [f'{c["name"]} {prod}'.strip(), prod and f'{prod} robot', f'{c["name"]} robot']:
            if not t: continue
            try:
                for x in search(t):
                    if x['title'] not in seen and min(x['width'] or 0, x['height'] or 0) >= 300:
                        seen.add(x['title']); cand.append(x)
            except Exception as e:
                print('  search failed', t, e)
            time.sleep(0.5)
        C[c['name']] = cand[:3]
        print(c['name'], len(cand[:3]), flush=True)
    CF.write_text(json.dumps(C, indent=1, ensure_ascii=False))
    print('companies searched', len(C), 'with candidates', sum(bool(v) for v in C.values()))


def accept(name, n):
    D = json.loads(F.read_text()); C = json.loads(CF.read_text()); x = C[name][int(n)]
    c = next(c for c in D['companies'] if c['name'] == name)
    ext = '.png' if x['thumb'].lower().endswith('.png') else '.jpg'
    path = f'assets/robots/{slug(name)}{ext}'
    with urllib.request.urlopen(urllib.request.Request(x['thumb'], headers=UA), timeout=60) as r:
        (ROOT / path).write_bytes(r.read())
    c['image'] = dict(file=path, page=x['page'], licence=x['licence'], credit=x['credit'] or 'Wikimedia Commons contributor',
                      product=((c.get('products') or [{}])[0] or {}).get('name') or name)
    F.write_text(json.dumps(D, indent=1, ensure_ascii=False))
    print('accepted', name, path, x['licence'])


if __name__ == '__main__':
    if len(sys.argv) > 3 and sys.argv[1] == '--accept':
        accept(sys.argv[2], sys.argv[3])
    else:
        find()
