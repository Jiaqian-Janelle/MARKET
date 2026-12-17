"""Build data/atlas.json (companies, investors, corporates, edges, layers) from the master Atlas data.

Usage: python scripts/build_data.py [path/to/data_live.json]
"""
import json, re, sys, collections, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else ROOT / 'data' / 'source' / 'data_live.json'
D = json.load(open(SRC))


LAYERS = [
 # (key, name, description, group)
 ('compute', 'Compute & silicon', 'Robot and edge chips, training and inference clouds, memory', 'infra'),
 ('data', 'Data collection & labeling', 'Teleoperation, egocentric capture, UMI, gloves, marketplaces', 'infra'),
 ('devtools', 'Data & MLOps tooling', 'Logging, visualization, curation', 'infra'),
 ('sim', 'Simulation & world models', 'Physics engines, generative world models, synthetic data', 'infra'),
 ('eval', 'Evaluation, safety & certification', 'Sim-for-eval, red-teaming, safety controllers, certification', 'infra'),
 ('materials', 'Materials', 'Rare-earth and rare-earth-free magnets, advanced materials', 'supply'),
 ('motion', 'Motion components', 'Reducers, motors, screws, bearings, joint actuators', 'supply'),
 ('sensing', 'Sensing', 'Depth cameras, lidar, force/torque and tactile sensors', 'supply'),
 ('hands', 'Hands & end effectors', 'Dexterous hands, grippers, data gloves', 'supply'),
 ('mfg', 'Contract manufacturing', 'Contract manufacturers building robots at scale', 'supply'),
 ('brain', 'Robot foundation models', 'VLAs, generalist policies, world-action models', 'intel'),
 ('mw', 'Middleware, robot OS & RaaS', 'Fleet ops, orchestration, deployment, robots-as-a-service', 'intel'),
 ('industrial', 'Industrial arms & cobots', 'Industrial robot and cobot makers, research robot platforms', 'robots'),
 ('humanoid', 'Humanoids & general-purpose robots', 'Humanoids and home robots', 'robots'),
 ('vertical', 'Vertical-application robots', 'Defense, construction, logistics, agriculture, medical, manufacturing', 'robots'),
 ('bigtech', 'Big-tech programs', 'Robotics programs inside the largest tech companies', 'eco'),
 ('crypto', 'Crypto & decentralised robotics', 'DePIN networks, on-chain robot ownership, crypto-native capital', 'eco'),
 ('research', 'Research institutes & public programs', 'Labs, agencies and national programs', 'eco'),
]
GROUPS = [('infra', 'Infrastructure'), ('supply', 'Hardware supply chain'), ('intel', 'Intelligence & software'), ('robots', 'Robots'), ('eco', 'Ecosystem')]
sys.path.insert(0, str(ROOT / 'data' / 'source'))
import additions as AD
NEW_IND = {}
for c in D['CO']:
    c[1] = AD.RECLASS.get(c[0], AD.LAYER_MAP.get(c[1], c[1]))
    if c[0] in AD.EXTRA_INVESTORS:
        c[6] = (c[6] + ', ' if c[6] and c[6] != '—' else '') + AD.EXTRA_INVESTORS[c[0]]
for n in AD.NEW:
    D['CO'].append(n['row'])
    D['PROF'][n['row'][0]] = dict(sources=[list(x) for x in n['src']])
    for x in n['src']:
        D['SRC'].append(list(x))
# ---- expansion records (data/source/expansion.json, from the Dec 2026 research pass) ----
EXP_VERIFY, EXP_TICK, EXP_FOUNDERS, EXP_NAMES = {}, {}, {}, []
_ex = ROOT / 'data' / 'source' / 'expansion.json'
if _ex.exists():
    _nk = lambda x: re.sub(r'[^a-z0-9]', '', re.sub(r'\(.*?\)', '', x.lower()))
    _core = {_nk(n) for n in AD.CORE}
    _have = {_nk(r[0]) for r in D['CO']}
    for r in json.loads(_ex.read_text()):
        key = re.sub(r'[^a-z0-9]', '', re.sub(r'\(.*?\)', '', r['name'].lower()))
        if key in _core: continue
        if key in _have:  # in the full dataset but not the core edition: the fresh record replaces the old row
            D['CO'] = [x for x in D['CO'] if _nk(x[0]) != key]
        _have.add(key)
        inv_s = ', '.join([x + ' (lead)' for x in r.get('leads', [])] + [x for x in r.get('investors', []) if x not in r.get('leads', [])]) or '—'
        D['CO'].append([r['name'], 'compute', r.get('hq') or '—', 1 if r.get('region') == 'us' else 0, r.get('round') or '—', r.get('valuation') or '—',
                        inv_s, r.get('desc') or '', r.get('status') or 'u', r.get('website') or '', r.get('stage') or 'undisc'])
        D['PROF'][r['name']] = dict(sources=[list(x) for x in r.get('sources', [])])
        D['SRC'].extend([list(x) for x in r.get('sources', [])])
        NEW_IND[r['name']] = r['industry']
        EXP_VERIFY[r['name']] = r.get('verify', 'S')
        if r.get('ticker'): EXP_TICK[r['name']] = r['ticker']
        if r.get('founders') or r.get('founded'): EXP_FOUNDERS[r['name']] = dict(founders=r.get('founders', []), founded=r.get('founded'))
        EXP_NAMES.append(r['name'])
for nm, keys in AD.ATTACH.items():
    if nm in D['PROF'] or True:
        D['PROF'].setdefault(nm, {})['sources'] = [x for x in D['SRC'] if any(k in x[0] for k in keys)]
FIX = {}
fx = ROOT / 'data' / 'source' / 'audit_fixes.json'
if fx.exists():
    FIX = json.load(open(fx))
    COLS = ['name', 'layer', 'hq', 'us', 'round', 'valuation', 'investors', 'desc', 'status', 'website', 'stage']
    for c in D['CO']:
        r = FIX.get(c[0])
        if not r: continue
        for k, v in (r.get('fixes') or {}).items():
            if k in COLS and k not in ('name', 'layer') and v not in (None, ''):
                c[COLS.index(k)] = v
        if r.get('sources'):
            D['PROF'].setdefault(c[0], {})['sources'] = [list(x) for x in r['sources']]
            D['SRC'].extend([list(x) for x in r['sources'] if list(x) not in D['SRC']])
for c in D['CO']:
    for k, v in AD.POST_FIX.get(c[0], {}).items():
        c[['name','layer','hq','us','round','valuation','investors','desc','status','website','stage'].index(k)] = v
    if c[0] in AD.US_FIX: c[3] = AD.US_FIX[c[0]]
missing = [n for n in AD.CORE if n not in {c[0] for c in D['CO']}]
assert not missing, missing
EDITION = 'core' if '--full' not in sys.argv else 'full'
if EDITION == 'core':
    D['CO'] = [c for c in D['CO'] if c[0] in set(AD.CORE) | set(EXP_NAMES)]
bad = [c[0] for c in D['CO'] if c[1] not in {l[0] for l in LAYERS}]
assert not bad, bad
STATUS = {'c': 'Closed round', 't': 'In talks', 'u': 'Unverified', 'x': 'Acquired', 'p': 'Public',
          'd': 'Shut down', 'b': 'Big-tech program', 'r': 'Research / public body'}
STAGES = dict(D['STAGES'])

def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

# ---------- investor name normalisation ----------
ALIAS = {
 'nvidia': 'NVIDIA', 'nventures': 'NVIDIA', 'nvidia nventures': 'NVIDIA',
 'a16z': 'Andreessen Horowitz (a16z)', 'a16z csx': 'Andreessen Horowitz (a16z)', 'a16z speedrun': 'Andreessen Horowitz (a16z)',
 'andreessen horowitz': 'Andreessen Horowitz (a16z)',
 'yc': 'Y Combinator', 'y combinator': 'Y Combinator',
 'bezos': 'Bezos Expeditions', 'radical': 'Radical Ventures', 'lux': 'Lux Capital', 'thrive': 'Thrive Capital',
 'kleiner': 'Kleiner Perkins', 'kleiner perkins': 'Kleiner Perkins', 'index': 'Index Ventures',
 'usv': 'Union Square Ventures', 'union square ventures': 'Union Square Ventures',
 'samsung': 'Samsung', 'samsung next': 'Samsung', 'samsung ventures': 'Samsung',
 'amd ventures': 'AMD', 'amd': 'AMD', 'khosla': 'Khosla Ventures', 'spark': 'Spark Capital',
 'menlo': 'Menlo Ventures', 'premji': 'Premji Invest', 'eclipse': 'Eclipse Ventures',
 'toyota': 'Toyota (Woven Capital / Toyota Ventures)', 'toyota ventures': 'Toyota (Woven Capital / Toyota Ventures)',
 'woven capital': 'Toyota (Woven Capital / Toyota Ventures)',
 'amazon iif': 'Amazon', 'amazon': 'Amazon', 'kindred': 'Kindred Ventures', 'inovia': 'Inovia Capital',
 'initialized': 'Initialized Capital', 'first round': 'First Round Capital', 'xtx': 'XTX Ventures', 'xtx ventures': 'XTX Ventures',
 'vine': 'Vine Ventures', 'vine ventures': 'Vine Ventures', 'wing': 'Wing VC', 'wing vc': 'Wing VC',
 'wellington management': 'Wellington Management', 'qualcomm ventures': 'Qualcomm', 'google': 'Google',
 'm12': 'Microsoft (M12)', 'gv': 'GV', 'eqt ventures': 'EQT', 'abstract': 'Abstract Ventures', 'meta': 'Meta', 'eqt': 'EQT',
 'fidelity': 'Fidelity', 'temasek': 'Temasek', 'vertex growth': 'Temasek', 'sequoia': 'Sequoia Capital',
 'general catalyst': 'General Catalyst', 'lightspeed': 'Lightspeed', 'accel': 'Accel', 'ycombinator': 'Y Combinator',
 'alibaba': 'Alibaba', 'tencent': 'Tencent', 'hillhouse': 'Hillhouse', 'b capital': 'B Capital',
 'samsung venture investment': 'Samsung', 'nea': 'NEA', 'gradient ventures': 'Gradient Ventures',
}
SKIP = {'others', 'undisclosed', 'and others', '—', '', 'public', 'other', 'among others'}
NOT_INVESTOR = re.compile(r'^(public \(|quebec and canadian governments; mila)', re.I)

def split_top(s):
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch == '(': depth += 1
        if ch == ')': depth = max(0, depth - 1)
        if ch in ',;' and depth == 0:
            out.append(cur); cur = ''
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out if x.strip()]

def parse_investors(field):
    res = []
    if not field or field.strip() in ('—', '-'):
        return res
    for tok in split_top(field):
        t = re.sub(r'^(and|plus|strategic|strategics?:)\s+', '', tok.strip(), flags=re.I)
        kind = 'fund'
        m = re.match(r'^angels?\s+(.*)$', t, re.I)
        if m:
            kind = 'angel'; t = m.group(1)
        paren = ' '.join(re.findall(r'\((.*?)\)', t))
        name = re.sub(r'\s*\(.*?\)', '', t).strip(' .')
        name = re.sub(r'\s+and others$', '', name, flags=re.I).strip()
        if name.lower() in SKIP or len(name) < 2:
            continue
        lead = bool(re.search(r'\blead', paren, re.I))
        talks = bool(re.search(r'talks', paren, re.I))
        key = name.lower()
        canon = ALIAS.get(key, name)
        if re.search(r'government|state|fund\b.*(state|soe)|national ai industry|public research', name, re.I):
            kind = 'public'
        res.append(dict(name=canon, lead=lead, talks=talks, kind=kind, note=paren))
    return res

# leads named only in the round text, e.g. "(Founders Fund lead" / "(lead Mirae Asset)"
def leads_from_round(rnd):
    names = set()
    for m in re.finditer(r'\(([^()]*?)\s+lead\b', rnd or ''):
        names.add(m.group(1).split(';')[-1].split(',')[-1].strip())
    for m in re.finditer(r'\(lead\s+([^();,]+)', rnd or ''):
        names.add(m.group(1).strip())
    return {ALIAS.get(n.lower(), n) for n in names if n}

# ---------- corporate relationships (curated from Atlas rows; dated in the row text) ----------
CORP = [
 # (child/target, parent/acquirer, type, note)
 ('Taalas', 'AMD', 'acquired', 'AMD acquisition, Aug 2026'),
 ('Hailo', 'Microchip', 'acquired', 'Microchip acquisition, Jul 2026'),
 ('Weights & Biases', 'CoreWeave', 'acquired', 'Acquired by CoreWeave (~$1.7B), 2025'),
 ('World Labs', 'AMD', 'acquired', 'AMD acquiring for $8.2B all-stock, Oct 2026 (pending)'),
 ('PickNik', 'Qualcomm', 'acquired', 'Acquired by Qualcomm, Sep 2026'),
 ('Fauna Robotics', 'Amazon', 'acquired', 'Acquired by Amazon, Mar 2026'),
 ('Mentee Robotics', 'Mobileye', 'acquired', 'Acquired by Mobileye for $900M, Jan 2026'),
 ('Covariant', 'Amazon', 'acquired', 'Amazon hired the team and licensed the model, Sep 2024'),
 ('D-Robotics', 'Horizon Robotics (地平线)', 'spinout', 'Robotics spin-out of Horizon Robotics (2024)'),
 ('Mind Robotics', 'Rivian', 'spinout', 'Rivian spin-out founded by RJ Scaringe'),
 ('LawZero (Yoshua Bengio)', 'Mila (Quebec AI Institute)', 'spinout', 'Incubated at Mila'),
 ('Gamma Robotics', 'TeleAI (China Telecom AI Institute)', 'spinout', "TeleAI's first spin-out, Oct 2026"),
 ('Intrinsic', 'Google', 'parent', 'Moved from Alphabet Other Bets into Google, Feb 2026'),
 ('Boston Dynamics', 'Hyundai', 'parent', 'Wholly owned by Hyundai'),
 ('Tesla Optimus', 'Tesla', 'parent', 'Internal program'),
 ('XPENG Robotics (IRON)', 'XPENG', 'parent', 'XPENG robotics unit; XPENG subsidiary put ~$200M into the Aug 2026 round'),
 ('NVIDIA GR00T / Isaac', 'NVIDIA', 'parent', 'NVIDIA robotics platform'),
 ('Hugging Face LeRobot', 'Hugging Face', 'parent', 'Hugging Face open-source robotics project'),
 ('Ant Group (Robbyant)', 'Alibaba', 'stake', 'Alibaba holds ~33% of Ant Group'),
 ('Scale AI (Physical AI)', 'Meta', 'stake', 'Meta investment in Scale AI, 2025'),
]

CORP += AD.EXTRA_CORP
CORP += [tuple(r[:4]) for r in json.loads((ROOT / 'data' / 'source' / 'relations.json').read_text())['relations']]
companies, inv_edges = [], []
names = {c[0] for c in D['CO']}
for c in D['CO']:
    name, layer, hq, isus, rnd, val, invs, desc, status, web, stage = c
    p = D['PROF'].get(name, {})
    comp = dict(id='c-' + slug(name), name=name, layer=layer, hq=hq, us=bool(isus), round=rnd, valuation=val,
                investors_raw=invs, desc=desc, status=status, status_label=STATUS.get(status, status),
                website=web, stage=stage, stage_label=STAGES.get(stage, stage),
                profile={k: p.get(k) for k in ('products', 'tech', 'share', 'price', 'model', 'traction', 'moat', 'weak', 'core', 'core_what', 'rank', 'basis') if p.get(k) not in (None, '')},
                sources=p.get('sources', []), tags=AD.TAGS.get(name, []), verify=(FIX.get(name) or {}).get('verify') or AD.VERIFY.get(name) or EXP_VERIFY.get(name) or ('U' if status == 'u' else 'A'), audit_note=(FIX.get(name) or {}).get('notes', ''), std=AD.std_category(name, layer), group=dict((l[0], l[3]) for l in LAYERS)[layer])
    companies.append(comp)
    parsed = parse_investors(invs)
    extra_leads = leads_from_round(rnd)
    seen = set()
    for it in parsed:
        if NOT_INVESTOR.match(it['name']):
            continue
        lead = it['lead'] or it['name'] in extra_leads
        if it['name'] in seen: continue
        seen.add(it['name'])
        inv_edges.append(dict(src=it['name'], dst=comp['id'], type='lead' if lead else 'invest', talks=it['talks'], kind=it['kind'], note=it['note']))
    for ln in extra_leads - seen:
        inv_edges.append(dict(src=ln, dst=comp['id'], type='lead', talks=False, kind='fund', note='named as lead in round text'))

# investor nodes; investors that are also Atlas companies point to the company node
cid = {c['name']: c['id'] for c in companies}
inv = collections.OrderedDict()
for e in inv_edges:
    nm = e['src']
    if nm in cid:
        e['src_id'] = cid[nm]; continue
    i = inv.setdefault(nm, dict(id='i-' + slug(nm), name=nm, kind=e['kind'], deals=0, leads=0, note=AD.INVESTOR_NOTES.get(nm, ('', ''))[0], note_src=AD.INVESTOR_NOTES.get(nm, ('', ''))[1]))
    if e['kind'] == 'public': i['kind'] = 'public'
    e['src_id'] = i['id']
for e in inv_edges:
    nm = e['src']
    if nm in inv:
        inv[nm]['deals'] += 1; inv[nm]['leads'] += e['type'] == 'lead'

corps = collections.OrderedDict()
corp_edges = []
for child, parent, typ, note in CORP:
    if child not in cid:
        continue
    if parent in cid:
        pid = cid[parent]
    else:
        if parent in inv:
            pid = inv[parent]['id']
        else:
            pid = corps.setdefault(parent, dict(id='k-' + slug(parent), name=parent))['id']
    corp_edges.append(dict(src_id=pid, dst=cid[child], type=typ, note=note))

edges = [dict(s=e['src_id'], t=e['dst'], type=e['type'], talks=e['talks'], note=e['note']) for e in inv_edges] + \
        [dict(s=e['src_id'], t=e['dst'], type=e['type'], talks=False, note=e['note']) for e in corp_edges]

# ---- taxonomy: industries grouped into layers (data/source/taxonomy.json) ----
import industry_map as IM
TAX = json.loads((ROOT / 'data' / 'source' / 'taxonomy.json').read_text())
IND = {}  # industry key -> (name, group)
for L in TAX['layers']:
    for k, n in L['industries']:
        IND[k] = (n, L['key'])
GROUPS = [(L['key'], L['name']) for L in TAX['layers']]
for c in companies:
    c['old_layer'] = c['layer']
    c['layer'] = NEW_IND.get(c['name']) or IM.COMPANY.get(c['name']) or IM.DEFAULT[c['layer']]
    assert c['layer'] in IND, (c['name'], c['layer'])
    c['group'] = IND[c['layer']][1]
    c['std'] = re.sub(r'\s*\(.*?\)', '', IND[c['layer']][0]) if c['name'] in NEW_IND else (c['std'] or IND[c['layer']][0])
LAYERS = [(k, re.sub(r'\s*\(.*?\)', '', n), (re.search(r'\((.*?)\)', n) or [None, ''])[1], g) for k, (n, g) in IND.items() if any(c['layer'] == k for c in companies)]

# ---- profiles: website, core technology, products, financials (data/source/profiles.json) ----
_pf = ROOT / 'data' / 'source' / 'profiles.json'
PROFILES = json.loads(_pf.read_text()) if _pf.exists() else {}
for c in companies:
    pr = PROFILES.get(c['id'])
    if not pr: continue
    w = re.sub(r'^https?://(www\.)?', '', (pr.get('website') or '').strip()).rstrip('/')
    if w and (not c.get('website') or c['website'] in ('', '—')): c['website'] = w
    if pr.get('products'): c['profile'] = dict(c.get('profile') or {}, products=c.get('profile', {}).get('products') or pr['products'])
    if pr.get('core_tech'): c['core_tech'] = pr['core_tech']
    fin = {k: v for k, v in (pr.get('financials') or {}).items() if v not in (None, '', '—')}
    if fin.get('revenue') or fin.get('profit') or fin.get('other'): c['financials'] = dict(fin, verify=pr.get('verify', 'S'))
    for src in pr.get('sources', []):
        if list(src) not in c['sources']: c['sources'].append(list(src))
for c in companies:
    if c.get('website'): c['website'] = re.sub(r'^https?://(www\.)?', '', c['website']).rstrip('/')
    if c.get('website') in ('firestormlabs.com',): c['website'] = ''  # domain redirects to an unrelated site (Dec 2026 check)

# ---- audit screen from SEC XBRL data (data/fundamentals.json, refreshed daily) ----
_fd = ROOT / 'data' / 'fundamentals.json'
FUND = json.loads(_fd.read_text()) if _fd.exists() else {}
for c in companies:
    f = (FUND.get('companies') or {}).get(c['id'])
    if f: c['audit'] = f
AUDIT_AS_OF = FUND.get('as_of', '')

# ---- tiers, regions, founders ----
TIER = {'public': 'listed', 'pipeline': 'growth', 'big': 'listed', 'late': 'growth', 'seed': 'early', 'early': 'early'}
CN = re.compile(r'China|Beijing|Shanghai|Shenzhen|Hangzhou|Suzhou|Nanjing|Guangzhou|Hong Kong|Hefei|Wuhan|Chengdu|Xi.an|Dongguan|Ningbo|Changzhou|Tianjin|Changsha|Chongqing|Jinan|Qingdao|Xiamen|Wuxi|Foshan|Zhuhai')
EU = re.compile(r'Germany|France|Paris|Berlin|Munich|London|United Kingdom|\bUK\b|England|Scotland|Switzerland|Zurich|Geneva|Lausanne|Netherlands|Amsterdam|Eindhoven|Sweden|Stockholm|Denmark|Odense|Copenhagen|Norway|Oslo|Finland|Helsinki|Spain|Madrid|Barcelona|Italy|Milan|Turin|Belgium|Austria|Vienna|Poland|Ireland|Dublin|Estonia|Portugal|Lisbon|Czech|Prague|Augsburg|Metzingen|Herzogenaurach|Tübingen|Tubingen|Cambridge, UK|Oxford')
JKT = re.compile(r'Japan|Tokyo|Osaka|Kyoto|Yamanashi|Nagoya|Korea|Seoul|Taiwan|Taipei|Hsinchu')
IL = re.compile(r'Israel|Tel Aviv|Haifa|Jerusalem')
ME = re.compile(r'UAE|Abu Dhabi|Dubai|Saudi|Riyadh|Qatar|Doha|Bahrain|Kuwait|Oman')
FOUNDERS = {}
fe = pathlib.Path(__file__).resolve().parents[1] / 'data' / 'source' / 'founders.json'
if fe.exists():
    FOUNDERS = json.loads(fe.read_text())
for c in companies:
    c['tier'] = TIER.get(c['stage'], 'other')
    hq = c['hq'] or ''
    c['region'] = 'us' if c['us'] else 'cn' if CN.search(hq) else 'jkt' if JKT.search(hq) else 'eu' if EU.search(hq) else 'il' if IL.search(hq) else 'me' if ME.search(hq) else 'other'
    f = FOUNDERS.get(c['id']) or FOUNDERS.get(c['name']) or EXP_FOUNDERS.get(c['name'])
    if f:
        import founder_norm as FN
        c['founders'] = [FN.normalise(dict(x)) for x in f.get('founders', [])]
        if f.get('founded'): c['founded'] = f['founded']
        for src in f.get('sources', []):
            if list(src) not in c['sources']: c['sources'].append(list(src))

# per-layer stats
lay = []
for k, n, d, g in LAYERS:
    cs = [c for c in companies if c['layer'] == k]
    st = collections.Counter(c['stage'] for c in cs)
    invc = collections.Counter()
    ids = {c['id'] for c in cs}
    for e in edges:
        if e['t'] in ids and e['type'] in ('invest', 'lead'): invc[e['s']] += 1
    lay.append(dict(key=k, name=n, desc=d, group=g, count=len(cs), us=sum(c['us'] for c in cs), stages=st,
                    top_investors=invc.most_common(6)))

# ---- daily collection: recent coverage, listings, run date ----
TICK = {k: v for k, v in json.loads((ROOT / 'data' / 'source' / 'tickers.json').read_text()).items() if not k.startswith('_')}
EV = []
for f in sorted((ROOT / 'data' / 'events').glob('*.jsonl')) if (ROOT / 'data' / 'events').exists() else []:
    EV += [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
EV.sort(key=lambda r: (r.get('published') or r['fetched'], r['id']), reverse=True)
cids = {c['id'] for c in companies}
slim = lambda r: dict(t=r['title'], u=r['url'], s=r['source'], d=(r.get('published') or r['fetched'])[:10], k=r['kind'],
                      c=[x for x in r.get('companies', []) if x in cids])
per = collections.defaultdict(list)
for r in EV:
    for x in r.get('companies', []):
        if x in cids and len(per[x]) < 8: per[x].append(slim(r))
for c in companies:
    c['news'] = per.get(c['id'], [])
    t = TICK.get(c['id']) or ({'tv': EXP_TICK[c['name']], 'checked': True} if c['name'] in EXP_TICK else None)
    if t and t.get('tv'): c['ticker'] = dict(tv=t['tv'], parent=t.get('parent', ''), checked=t.get('checked', False))
feed = [slim(r) for r in EV if any(x in cids for x in r.get('companies', []))][:200]

# ---- numeric fields for the terminal view ----
import datetime as _dt
MON = {m: i for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], 1)}
def usd(txt):
    """First US-dollar amount in a field ('$15B -> ~$30B (talks)' -> 15e9). The first figure is the closed one."""
    m = re.search(r'(?<![A-Za-z])\$\s?([\d.,]+)\s?(T|B|M|K|bn|billion|million)?', txt or '')
    if not m: return None
    v = float(m.group(1).replace(',', ''))
    mul = {'T': 1e12, 'B': 1e9, 'bn': 1e9, 'billion': 1e9, 'M': 1e6, 'million': 1e6, 'K': 1e3}.get(m.group(2) or '', 1)
    return v * mul if v * mul >= 1e5 else None
def when(txt):
    t = txt or ''
    m = re.search(r'(20\d\d)-(\d\d)', t)
    if m: return f'{m.group(1)}-{m.group(2)}'
    m = re.search(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(20\d\d)', t)
    if m: return f'{m.group(2)}-{MON[m.group(1).lower()]:02d}'
    return None
ASOF_D = _dt.date.fromisoformat(STATE.get('last_run', '2026-12-06')) if 'STATE' in dir() else _dt.date(2026, 12, 6)

STATE = json.loads((ROOT / 'data' / 'collect_state.json').read_text()) if (ROOT / 'data' / 'collect_state.json').exists() else {}
AS_OF = STATE.get('last_run', '2026-12-06')
ASOF_D = _dt.date.fromisoformat(AS_OF)
W = dict(funding=3, ma=3, ipo=3, shutdown=3, stake=2, filing=1.5, news=1)
act = collections.defaultdict(lambda: dict(n30=0, n90=0, deals90=0, score=0.0))
for r in EV:
    d = (r.get('published') or r['fetched'])[:10]
    try: age = (ASOF_D - _dt.date.fromisoformat(d)).days
    except ValueError: continue
    if age > 90 or age < -2: continue
    for x in r.get('companies', []):
        a = act[x]; a['n90'] += 1; a['n30'] += age <= 30
        a['deals90'] += r['kind'] in ('funding', 'ma', 'ipo', 'shutdown')
        a['score'] += W.get(r['kind'], 1) * (0.5 ** (age / 30))  # half-life 30 days
for c in companies:
    c['val_usd'] = None if c['stage'] in ('public', 'big', 'gov', 'acq', 'dead') or c['status'] in ('x', 'p') else usd(c.get('valuation'))
    c['round_ym'] = when(c.get('round'))
    a = act.get(c['id']); c['activity'] = dict(a, score=round(a['score'], 2)) if a else dict(n30=0, n90=0, deals90=0, score=0)
CANDS = []
for f in sorted((ROOT / 'data' / 'candidates').glob('*.jsonl')) if (ROOT / 'data' / 'candidates').exists() else []:
    CANDS += [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
CANDS.sort(key=lambda r: (r.get('published') or r['fetched'], r['id']), reverse=True)
cand_out = [slim(r) for r in CANDS[:40]]

# ---- investor profiles ----
CVC = re.compile(r'NVIDIA|Amazon|Microsoft|Google|Alphabet|\bGV\b|Samsung|Intel|Qualcomm|\bLG\b|Sony|Toyota|Hyundai|Bosch|Siemens|\bABB\b|Schaeffler|Foxconn|Hon Hai|\bJD\b|Tencent|Alibaba|Meituan|Baidu|Xiaomi|Lens Technology|\bNIO\b|SAIC|Shangqi|Midea|Honda|Panasonic|Salesforce|\bMeta\b|OpenAI|Tesla|Uber|Lenovo|Dell|\bAMD\b|\bArm\b|Cisco|Tether|Mitsubishi|Jabil|Teradyne|Doosan|Naver|Ericsson|Nokia|Caterpillar|Deere|Boeing|Lockheed|Airbus|BYD|Geely|CATL|Huawei|ByteDance|Hikvision')
cby = {c['id']: c for c in companies}
GNAME = dict(GROUPS)
for i in inv.values():
    port = [(e, cby[e['t']]) for e in edges if e['s'] == i['id'] and e['type'] in ('invest', 'lead') and e['t'] in cby]
    n = len(port)
    if not n: continue
    leads = sum(e['type'] == 'lead' for e, _ in port)
    tiers = collections.Counter(c['tier'] for _, c in port)
    groups = collections.Counter(c['group'] for _, c in port)
    regs = collections.Counter(c['region'] for _, c in port)
    vals = sorted(c['val_usd'] for _, c in port if c.get('val_usd'))
    lab = []
    if i.get('kind') == 'public': lab.append('Public or state funder')
    elif i.get('kind') == 'angel': lab.append('Angel')
    elif CVC.search(i['name']): lab.append('Corporate strategic')
    if n >= 2 and leads / n >= 0.5: lab.append('Leads rounds')
    top_t, tc = tiers.most_common(1)[0]
    if n >= 2 and tc / n >= 0.6: lab.append({'early': 'Early-stage', 'growth': 'Growth-stage', 'listed': 'Late and listed', 'other': 'Mixed'}[top_t])
    top_g, gc = groups.most_common(1)[0]
    if n >= 2 and gc / n >= 0.7: lab.append(GNAME[top_g] + ' specialist')
    elif len(groups) >= 3: lab.append('Cross-stack')
    i['profile'] = dict(n=n, leads=leads, lead_rate=round(leads / n, 2), tiers=dict(tiers), groups=dict(groups), regions=dict(regs),
                        median_val=vals[len(vals) // 2] if vals else None, labels=lab or ['Generalist'])

# ---- people: founders and key technical staff, linked to companies, prior employers and schools ----
_kp = ROOT / 'data' / 'source' / 'key_people.json'
KEYP = json.loads(_kp.read_text()) if _kp.exists() else {}
people = {}
def _person(name):
    pid = 'p-' + slug(re.sub(r'\s*\(.*?\)', '', name))
    return people.setdefault(pid, dict(id=pid, name=name, roles=[], orgs=[], schools=[], degree=None, background=[], notes=[]))
import founder_norm as FN
for c in companies:
    staff = [dict(f, _kind='founder' if c['tier'] != 'listed' else 'leader') for f in (c.get('founders') or [])] + [dict(FN.normalise(dict(k)), _kind='key') for k in KEYP.get(c['id'], [])]
    if staff and KEYP.get(c['id']): c['key_people'] = [x for x in staff if x['_kind'] == 'key']
    for f in staff:
        if not f.get('name'): continue
        pr = _person(f['name'])
        role = f.get('role') or ('Founder' if f['_kind'] == 'founder' else '')
        if f['_kind'] == 'founder' and c['tier'] != 'listed' and 'founder' not in role.lower(): role = (role + ', founder').strip(', ')
        pr['roles'].append(dict(c=c['id'], role=role, kind=f['_kind']))
        for o in f.get('orgs') or []:
            if o not in pr['orgs']: pr['orgs'].append(o)
        for sc in f.get('schools') or []:
            if sc not in pr['schools']: pr['schools'].append(sc)
        if f.get('degree') and not pr['degree']: pr['degree'] = f['degree']
        for b in f.get('background') or []:
            if b not in pr['background']: pr['background'].append(b)
        if f.get('note'): pr['notes'].append(f['note'])
for c in companies:
    for f in (c.get('founders') or []) + (c.get('key_people') or []):
        f['pid'] = 'p-' + slug(re.sub(r'\s*\(.*?\)', '', f['name']))
        f.pop('_kind', None)
# talent flow: prior employer -> company group (people whose current company is early or growth stage)
cmap = {c['id']: c for c in companies}
flow = collections.Counter()
for pr in people.values():
    for r in pr['roles']:
        c = cmap[r['c']]
        if c['tier'] not in ('early', 'growth'): continue
        for o in pr['orgs'][:3]:
            flow[(o, c['group'])] += 1
_pl = ROOT / 'data' / 'source' / 'people_links.json'
PLINKS = json.loads(_pl.read_text()) if _pl.exists() else {}
for pid, pr in people.items():
    if PLINKS.get(pid): pr['links'] = PLINKS[pid]
for c in companies:
    for f in (c.get('founders') or []) + (c.get('key_people') or []):
        pid = 'p-' + slug(re.sub(r'\s*\(.*?\)', '', f['name']))
        if PLINKS.get(pid): f['links'] = PLINKS[pid]
PEOPLE = sorted(people.values(), key=lambda p: p['name'])

# ---- verified deal records from the company database, merged into the Latest feed ----
DEAL_RE = [('ma', re.compile(r'acqui|merger|takeover|majority stake', re.I)),
           ('funding', re.compile(r'Series [A-H]|\bseed\b|\bround\b|\braise|\braised|financing|Pre-IPO|tranche|\bAngel', re.I)),
           ('ipo', re.compile(r'\bIPO\b|de-SPAC|\bSPAC\b|listing on|listed on|began trading|debut', re.I))]
rec_feed = []
for c in companies:
    if not c.get('round_ym') or not c.get('sources'): continue
    txt = re.split(r' · |;', c['round'] or '')[0].strip()  # the latest event only
    kind = 'ma' if c['status'] == 'x' else next((k for k, rx in DEAL_RE if rx.search(txt)), None)
    if not kind or c['stage'] in ('big', 'gov'): continue
    if c['tier'] == 'listed' and kind == 'funding': continue  # results lines of listed companies are not deals
    rec_feed.append(dict(t=f"{re.sub(r'\s*\(.*?\)', '', c['name'])}: {txt.split(' · ')[0]}", u=c['sources'][0][1], s='Atlas record · ' + c['verify'],
                         d=c['round_ym'], k=kind, c=[c['id']], rec=True))
feed = sorted(feed + rec_feed, key=lambda r: r['d'], reverse=True)

# ---- house style: no semicolons in published text ----
LISTY = {'round', 'investors_raw', 'valuation', 'basis', 'core_what'}
def _prose(t):
    t = re.sub(r';\s*([a-z])', lambda m: '. ' + m.group(1).upper(), t)
    return re.sub(r';\s*', '. ', t)
def nosemi(k, v):
    if not isinstance(v, str) or ';' not in v: return v
    return re.sub(r'\s*;\s*', ' · ', v) if k in LISTY else _prose(v)
for c in companies:
    for k in list(c):
        c[k] = nosemi(k, c[k])
    if isinstance(c.get('profile'), dict):
        c['profile'] = {k: nosemi(k, v) for k, v in c['profile'].items()}
    c['news'] = [dict(r, t=r['t'].replace(';', ',')) for r in c.get('news', [])]
    c['sources'] = [[t.replace(';', ','), u] for t, u in c.get('sources', [])]
feed = [dict(r, t=r['t'].replace(';', ',')) for r in feed]
for i in inv.values():
    i['note'] = _prose(i.get('note') or '') if ';' in (i.get('note') or '') else i.get('note', '')
cand_out = [dict(r, t=r['t'].replace(';', ',')) for r in cand_out]

QS = json.loads((ROOT / 'data' / 'source' / 'questions.json').read_text())['questions']
for q in QS:
    for k in ('title', 'criteria', 'context'):
        q[k] = _prose(q[k]) if ';' in q[k] else q[k]

out = dict(verify_labels=AD.VERIFY_LABEL, groups=[dict(key=k, name=n) for k, n in GROUPS], meta=dict(title='Physical AI Atlas', as_of=AS_OF, audit_as_of=AUDIT_AS_OF, refreshed=max([r['fetched'] for r in EV], default=''), reviewed='2026-12-06', events=len(EV), companies=len(companies), investors=len(inv),
                     corporates=len(corps), edges=len(edges)),
           layers=lay, feed=feed, candidates=cand_out, questions=QS, people=PEOPLE, talent_flow=[[o, g, n] for (o, g), n in flow.most_common()], stages=STAGES, status=STATUS, companies=companies,
           investors=list(inv.values()), corporates=list(corps.values()), edges=edges,
           sources=[[t.replace(';', ','), u] for t, u in dict.fromkeys(tuple(x) for c in companies for x in c['sources'])])
# Robot data directory: public subset exported from the private census (absent until released)
_rd = ROOT / 'data' / 'robot_data_public.json'
if _rd.exists():
    import sys as _s; _s.path.insert(0, str(ROOT / 'scripts')); import check_robot_data as _crd
    _rdd = json.loads(_rd.read_text())
    # verified official links for open datasets, kept outside the exported file so a re-export does not drop them
    _rl = ROOT / 'data' / 'source' / 'robot_data_links.json'
    if _rl.exists():
        _links = json.loads(_rl.read_text()).get('links', {})
        for _r in _rdd.get('records', []):
            _x = _links.get(_r['id'])
            if not _x:
                continue
            _r['open_url'] = _x['open_url'] if _x.get('figures') else (_r.get('open_url') or _x['open_url'])
            _f = _x.get('figures')
            if _f and (_f.get('hours') or 0) > (_r.get('hours') or 0):  # newer, larger published release with its own source
                for _k in ('hours', 'episodes'):
                    if _f.get(_k) is not None:
                        _r[_k] = _f[_k]
                _x = dict(_x, sources=_x.get('sources', []) + _f.get('sources', []))
            if _x.get('license') and not _r.get('license'):
                _r['license'] = _x['license']
            _have = {s['url'] for s in _r.get('sources', [])}
            _r['sources'] = _r.get('sources', []) + [s for s in _x.get('sources', []) if s['url'] not in _have]
    # records found after the last census export (same whitelist and gate)
    _rx = ROOT / 'data' / 'source' / 'robot_data_extra.json'
    if _rx.exists():
        _ids = {r['id'] for r in _rdd.get('records', [])}
        _rdd['records'] += [r for r in json.loads(_rx.read_text()).get('records', []) if r['id'] not in _ids]
    _bad = _crd.check(_rdd)
    if _bad:
        raise SystemExit('robot_data_public.json failed the public gate:\n' + '\n'.join(_bad))
    out['robotdata'] = _rdd
    _ro = ROOT / 'data' / 'source' / 'robot_data_overview.json'
    if _ro.exists():
        out['rdoverview'] = json.loads(_ro.read_text())
(ROOT / 'data').mkdir(exist_ok=True)
json.dump(out, open(ROOT / 'data' / 'atlas.json', 'w'), ensure_ascii=False, indent=0)
import sys as _s2; _s2.path.insert(0, str(ROOT / 'scripts')); import atlas_summary as _as
_as.write(out, ROOT)
print(out['meta'])
