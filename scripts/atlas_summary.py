#!/usr/bin/env python3
"""Build data/atlas_summary.json: a small summary of the Atlas that other sites can read (three cards with links back).

    python3 tools/atlas_market.py                       # fetch the live Atlas data
    python3 tools/atlas_market.py path/to/atlas.json    # or read a local copy

Three cards, each linking to the matching view of the Atlas for deeper analysis:
capital and valuation, the robot data market, and segment momentum with the latest deals.
Every figure is computed from the Atlas data file, so it refreshes when the Atlas does. Standard library only.
"""
import datetime as dt, json, re, sys, urllib.request
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
ATLAS = 'https://jiaqian-janelle.github.io/MARKET/'
RAW = 'https://raw.githubusercontent.com/Jiaqian-Janelle/MARKET/main/data/atlas.json'


def load(arg):
    if arg:
        return json.loads(Path(arg).read_text(encoding='utf-8'))
    with urllib.request.urlopen(RAW, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))


def money(v):
    return f'${v / 1e12:.1f}T' if v >= 1e12 else f'${v / 1e9:.0f}B' if v >= 1e10 else f'${v / 1e9:.1f}B' if v >= 1e9 else f'${v / 1e6:.0f}M'


def hrs(v):
    return f'{v / 1e6:.1f}M' if v >= 1e6 else f'{round(v / 1e3)}k' if v >= 1e4 else f'{v:,.0f}'


def clean(s, n=90):
    s = re.sub(r'\s+', ' ', str(s or '')).replace(';', ',').strip()
    return s if len(s) <= n else s[:n].rsplit(' ', 1)[0].rstrip(',.') + '…'


def build(A):
    G = {g['key']: g['name'] for g in A['groups']}
    SG = {'materials': 'Materials', 'energy': 'Energy', 'semis': 'Chips', 'compute': 'Compute', 'models': 'AI models', 'machines': 'Machines', 'ecosystem': 'Ecosystem'}
    SC = {'egocentric_human': 'Egocentric video', 'open_dataset': 'Open datasets', 'platform_annotation': 'Platforms', 'teleop_factory': 'Teleoperation',
          'wearable_mocap': 'Wearables', 'sim_synthetic': 'Simulation', 'inhouse_lab': 'In-house labs', 'cn_data_factory': 'China factories', 'marketplace': 'Marketplaces'}
    C = A['companies']
    asof = A['meta'].get('as_of') or dt.date.today().isoformat()
    cards = []

    # 1. capital and valuation
    priv = [c for c in C if c.get('val_usd') and c.get('tier') != 'listed']
    tot = sum(c['val_usd'] for c in priv)
    by = {}
    for c in priv:
        by[c['group']] = by.get(c['group'], 0) + c['val_usd']
    top = sorted(by.items(), key=lambda x: -x[1])[:5]
    recent = sorted([c for c in priv if (c.get('round_ym') or '') >= (dt.date.fromisoformat(asof) - dt.timedelta(days=75)).strftime('%Y-%m')],
                    key=lambda c: -c['val_usd'])[:3]
    if tot:
        cards.append(dict(key='atlas-capital', label='Capital and valuation', tag=f'{len(priv)} private companies', color='violet',
            main=dict(value=money(tot), label='Sum of the latest private valuations tracked in the Atlas, by segment below',
                      source='Physical AI Atlas', url=ATLAS + '#analysis'),
            viz=dict(type='bars', rows=[dict(k=SG.get(k, k), v=f'{v / tot * 100:.0f}%', pct=round(v / top[0][1] * 100), hi=i == 0) for i, (k, v) in enumerate(top)]),
            foot=[dict(k=clean(c['name'], 40), v=f"{money(c['val_usd'])} · {c['round_ym']}", url=ATLAS + '#companies') for c in recent]))

    # 2. robot data market
    RC = (A.get('rdoverview') or {}).get('counts')
    if RC:
        NM = {'real': 'Real-robot', 'handheld': 'Handheld and wearable', 'sim': 'Simulation', 'ego': 'Egocentric video', 'mixed': 'Mixed', 'unclassified': 'Being classified'}
        cs = sorted([(NM.get(l['key'], l['key']), l['n']) for l in RC['layers'] if l['key'] != 'unclassified'], key=lambda x: -x[1])[:5]
        sc = RC.get('scan') or {}
        cards.append(dict(key='atlas-data', label='Robot data market', tag='Who supplies robot data', color='acc',
            main=dict(value=f"{RC.get('distinct_datasets') or RC['datasets']:,}", label=f"Distinct robot-learning datasets in our census, plus {RC['companies']:,} data companies", source='Physical AI Atlas · robot data overview', url=ATLAS + '#dataov'),
            viz=dict(type='bars', rows=[dict(k=k, v=str(n), pct=round(n / cs[0][1] * 100), hi=i == 0) for i, (k, n) in enumerate(cs)]),
            foot=[dict(k='Hugging Face repos scanned', v=f"{sc.get('repos', 0):,}", url=ATLAS + '#dataov'),
                  dict(k='Robot designs profiled', v=str(RC['robots']), url=ATLAS + '#dataov')]))

    # 3. segment momentum and the latest deals
    act = {}
    for c in C:
        a = (c.get('activity') or {}).get('score') or 0
        act[c['group']] = act.get(c['group'], 0) + a
    ma = sorted(act.items(), key=lambda x: -x[1])[:5]
    deals = [f for f in A.get('feed', []) if f.get('k') in ('funding', 'ma', 'ipo') and str(f.get('u', '')).startswith('https://') and 'filed SEC Form' not in f.get('t', '')][:3]
    if ma and ma[0][1]:
        cards.append(dict(key='atlas-momentum', label='Segment momentum', tag='Last 90 days', color='teal',
            main=dict(value=G.get(ma[0][0], ma[0][0]), label='Most active segment by news, filings and deals, recent items weighted more', source='Physical AI Atlas · terminal', url=ATLAS + '#terminal'),
            viz=dict(type='bars', rows=[dict(k=SG.get(k, k), v=f'{v:.0f}', pct=round(v / ma[0][1] * 100), hi=i == 0) for i, (k, v) in enumerate(ma)]),
            foot=[dict(k=clean(f['t'], 70), v={'funding': 'Funding', 'ma': 'M&A', 'ipo': 'Listing'}[f['k']] + ' · ' + str(f.get('d', ''))[:7], url=f['u']) for f in deals]))

    return dict(schema=1, updated=asof, title='From the Physical AI Atlas',
                lead=f"Our open market map tracks {A['meta']['companies']} companies and {A['meta']['investors']} investors across physical AI, refreshed daily from filings and news. Three readings from it, with the full analysis one click away.",
                link=ATLAS, link_label='Open the Physical AI Atlas', cards=cards)


def write(A, root):
    out = build(A)
    if ';' in json.dumps(out['cards'], ensure_ascii=False):
        raise SystemExit('semicolon in atlas_summary')
    (root / 'data' / 'atlas_summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    return out


if __name__ == '__main__':
    root = Path(__file__).resolve().parent.parent
    o = write(json.loads((root / 'data' / 'atlas.json').read_text(encoding='utf-8')), root)
    print(f"data/atlas_summary.json: {len(o['cards'])} cards")
