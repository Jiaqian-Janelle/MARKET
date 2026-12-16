"""Build data/realops.json from the 13F holdings snapshots (scripts/collect/holdings.py).

Computes the three analyses the real-operations view shows:
  1. per-firm footprint  : top positions, quarter-over-quarter changes, concentration
  2. consensus / crowding: names held by many firms, pairwise overlap (Jaccard)
  3. Atlas cross         : which of our tracked AI/robotics names these funds actually hold

All inputs are real SEC 13F data; everything here is reported (quarterly, lagged, long US
equity only), NOT a live book or the firm's true strategy.
"""
import json, re, pathlib, itertools, datetime as dt

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
HOLD = DATA / 'holdings'

SUFFIX = re.compile(r'\b(inc|incorporated|corp|corporation|co|company|llc|ltd|limited|plc|holdings?|group|the|common|stock|cl|class|ord|shs|adr|reit)\b', re.I)


def norm(s):
    s = re.sub(r'[^a-z0-9 ]', ' ', (s or '').lower())
    s = SUFFIX.sub(' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def clean(s):  # collapse padding whitespace SEC filers leave inside issuer names
    return ' '.join((s or '').split())


def tidy(doc):
    for h in doc.get('top', []):
        h['issuer'] = clean(h.get('issuer'))
    for arr in doc.get('changes', {}).values():
        for x in arr:
            x['issuer'] = clean(x.get('issuer'))
    return doc


def atlas_keys():
    """Return {match_key: {symbol, names:set}} for public (ticker-bearing) Atlas companies."""
    try:
        atlas = json.loads((DATA / 'atlas.json').read_text())
    except Exception:
        return {}
    cos = atlas.get('companies') or atlas.get('nodes') or []
    keys = {}
    for c in cos:
        t = c.get('ticker')
        if not isinstance(t, dict):
            continue
        tv = (t.get('tv') or '')
        sym = tv.split(':')[-1].strip() if tv else ''
        if not sym:
            continue
        name = c.get('name') or ''
        parent = (t.get('parent') or '').strip()
        label = parent or name
        k = norm(label)
        if len(k) < 3:
            continue
        e = keys.setdefault(k, {'symbol': sym, 'label': label, 'names': set()})
        e['names'].add(name)
    return keys


def run():
    idx_f = HOLD / 'index.json'
    if not idx_f.exists():
        print('build_realops: no holdings yet - writing empty shell')
        (DATA / 'realops.json').write_text(json.dumps({'asof': None, 'pending': True, 'firms': [], 'consensus': [], 'overlap': [], 'atlas_hits': []}))
        return
    index = json.loads(idx_f.read_text()).get('firms', [])
    firms = []
    for it in index:
        f = HOLD / f"{it['firm']}.json"
        if f.exists():
            firms.append(tidy(json.loads(f.read_text())))
    if not firms:
        return

    # ---- per-firm summary (trim top list for the UI) ----
    summ = []
    for d in firms:
        summ.append({'firm': d['firm'], 'name': d['name'], 'cik': d['cik'], 'period': d['period'],
                     'prev_period': d.get('prev_period'), 'filed': d['filed'], 'total_value': d['total_value'],
                     'n_positions': d['n_positions'], 'n_options': d.get('n_options', 0), 'hhi': d.get('hhi'),
                     'top10_pct': d.get('top10_pct'), 'top': d['top'][:20], 'changes': d.get('changes', {})})

    # ---- consensus / crowding ----
    by_cusip = {}
    for d in firms:
        for h in d['top']:
            e = by_cusip.setdefault(h['cusip'], {'issuer': h['issuer'], 'firms': {}, 'total_value': 0})
            e['firms'][d['firm']] = h['value']
            e['total_value'] += h['value']
            if len(h['issuer']) > len(e['issuer']):
                e['issuer'] = h['issuer']
    consensus = []
    for cusip, e in by_cusip.items():
        if len(e['firms']) >= 2:
            consensus.append({'issuer': e['issuer'], 'cusip': cusip, 'n_firms': len(e['firms']),
                              'firms': sorted(e['firms'], key=lambda k: -e['firms'][k]), 'total_value': round(e['total_value'])})
    consensus.sort(key=lambda x: (-x['n_firms'], -x['total_value']))

    # ---- pairwise overlap (Jaccard on held cusips) ----
    sets = {d['firm']: set(h['cusip'] for h in d['top']) for d in firms}
    overlap = []
    for a, b in itertools.combinations(sets, 2):
        inter = sets[a] & sets[b]
        uni = sets[a] | sets[b]
        if uni:
            overlap.append({'a': a, 'b': b, 'shared': len(inter), 'jaccard': round(len(inter) / len(uni), 3)})
    overlap.sort(key=lambda x: -x['jaccard'])

    # ---- Atlas cross (which tracked public names the funds hold) ----
    keys = atlas_keys()
    hits = {}
    for d in firms:
        for h in d['top']:
            ni = norm(h['issuer'])
            for k, meta in keys.items():
                if ni == k or ni.startswith(k + ' ') or (' ' + k + ' ') in (' ' + ni + ' '):
                    sym = meta['symbol']
                    hit = hits.setdefault(sym, {'symbol': sym, 'label': meta['label'], 'names': sorted(meta['names']), 'issuer': h['issuer'], 'held': {}})
                    hit['held'][d['firm']] = hit['held'].get(d['firm'], 0) + h['value']
                    break
    atlas_hits = []
    for sym, hit in hits.items():
        atlas_hits.append({'symbol': sym, 'label': hit['label'], 'names': hit['names'], 'issuer': hit['issuer'],
                           'firms': sorted(hit['held'], key=lambda k: -hit['held'][k]), 'n_firms': len(hit['held']),
                           'total_value': round(sum(hit['held'].values()))})
    atlas_hits.sort(key=lambda x: (-x['n_firms'], -x['total_value']))

    out = {'asof': dt.date.today().isoformat(), 'pending': False, 'firms': summ,
           'consensus': consensus[:40], 'overlap': overlap, 'atlas_hits': atlas_hits[:40]}
    (DATA / 'realops.json').write_text(json.dumps(out, ensure_ascii=False))
    print(f'build_realops: {len(summ)} firms, {len(consensus)} consensus names, {len(atlas_hits)} atlas hits')


if __name__ == '__main__':
    run()
