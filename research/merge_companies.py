"""Merge research outputs into the repo's source files.
  out_*.json (new companies)        -> data/source/expansion.json
  out_founders_existing.json         -> data/source/founders.json
Prints a report of problems found."""
import json, glob, re, pathlib, collections

REPO = pathlib.Path('data/source')
TAX = json.loads((REPO / 'taxonomy.json').read_text())
IND = {k for L in TAX['layers'] for k, _ in L['industries']}
STAGES = {'seed', 'early', 'late', 'pipeline', 'public', 'acq', 'big', 'undisc', 'gov', 'dead'}
STATUS = {'c', 't', 'u', 'x', 'p', 'b', 'd', 'r'}
import sys
sys.path.insert(0, str(REPO))
import additions as _AD
core = set(_AD.CORE)  # the curated core edition, not the agents' exclusion list
nk = lambda s: re.sub(r'[^a-z0-9]', '', re.sub(r'\(.*?\)', '', (s or '').lower()))
core_k = {nk(x) for x in core}


def clean(v):
    if isinstance(v, str):
        v = re.sub(r'\s*;\s*', '. ', v).strip()
        return v
    if isinstance(v, list):
        return [clean(x) for x in v]
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items()}
    return v


recs, seen, problems = [], {}, collections.defaultdict(list)
# start from the records already in the repository, so a local run adds to them instead of replacing them
_base = REPO / 'expansion.json'
if _base.exists():
    for r in json.loads(_base.read_text()):
        seen[nk(r['name'])] = 'existing'
        recs.append(r)
_by = {nk(r['name']): i for i, r in enumerate(recs)}
for f in sorted(glob.glob('research/out/out_*.json')):
    if any(x in f for x in ('founders_', 'update_', 'key_people_', 'people_links_', 'profiles_')):
        continue  # outputs of other passes, merged by their own scripts
    try:
        rows = json.load(open(f))
    except Exception as e:
        problems[f].append(f'unreadable: {e}')
        continue
    if not isinstance(rows, list):
        problems[f].append('not a list of companies, skipped')
        continue
    for r in rows:
        if not isinstance(r, dict):
            continue
        r = clean(r)
        k = nk(r.get('name'))
        if not k:
            continue
        if k in core_k:
            problems[f].append(f"already in core: {r['name']}")
            continue
        if k in seen and seen[k] != 'existing':
            problems[f].append(f"duplicate of {seen[k]}: {r['name']}")
            continue
        if r.get('industry') not in IND:
            problems[f].append(f"bad industry {r.get('industry')}: {r['name']}")
            continue
        if r.get('stage') not in STAGES:
            r['stage'] = 'public' if r.get('listed') else 'undisc'
        if r.get('status') not in STATUS:
            r['status'] = 'p' if r.get('listed') else 'u'
        if not r.get('sources'):
            problems[f].append(f"no sources, dropped: {r['name']}")
            continue
        if r.get('ticker') in ('null', '', None):
            r['ticker'] = None
        if all('wikipedia.org' in (x[1] if len(x) > 1 else '') for x in r['sources']):
            r['verify'] = 'B'
            r['wiki_only'] = True
        if seen.get(k) == 'existing':
            recs[_by[k]] = r  # a fresh record replaces the stored one
            problems[f].append(f"refreshed existing: {r['name']}")
        else:
            recs.append(r)
        seen[k] = f.rsplit('/', 1)[-1]

# refreshed records replace earlier ones by name
up = 'research/out/out_update_wiki.json'
if pathlib.Path(up).exists():
    by = {nk(r['name']): i for i, r in enumerate(recs)}
    for r in json.load(open(up)):
        r = clean(r)
        r.pop('wiki_only', None)
        i = by.get(nk(r.get('name')))
        if i is not None and r.get('sources') and r.get('industry') in IND:
            recs[i] = r
            problems['update'].append('refreshed ' + r['name'])
(REPO / 'expansion.json').write_text(json.dumps(recs, ensure_ascii=False, indent=1))
fo = {}
if (REPO / 'founders.json').exists():
    fo = json.loads((REPO / 'founders.json').read_text())
for fe in ['research/out/out_founders_existing.json', 'research/out/out_founders_cn.json']:
    if not pathlib.Path(fe).exists():
        continue
    for r in json.load(open(fe)):
        r = clean(r)
        if r.get('founders'):
            fo[r.get('id') or r['name']] = dict(founders=r['founders'], founded=r.get('founded'), sources=r.get('sources', []))
    (REPO / 'founders.json').write_text(json.dumps(fo, ensure_ascii=False, indent=1))
print('new companies:', len(recs), collections.Counter(r['industry'].split('_')[0] for r in recs))
print('by region:', collections.Counter(r.get('region') for r in recs), 'verify:', collections.Counter(r.get('verify') for r in recs))
print('founder profiles for existing companies:', len(fo))
for f, ps in problems.items():
    print(f.rsplit('/', 1)[-1], len(ps), ps[:12])
