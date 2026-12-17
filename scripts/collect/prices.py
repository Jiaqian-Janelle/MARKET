"""Collect daily closing prices for the listed companies in the Atlas into data/prices.json.

Source: Stooq daily CSV (no key). One request per ticker.

The full history is kept append-only in data/history/prices/<ticker>.csv (date,open,high,low,close,volume),
backfilled three years on first sight of a ticker and extended every day after. That folder is the price
database behind the Exchange and the strategy backtests. data/prices.json holds the last 260 days for the site.
Also builds one equal-weight index per Atlas segment from its pure-play listed constituents
(subsidiaries quoted through a parent, such as Google DeepMind through GOOGL, are left out of the index).

Safe to fail: if fewer than half of the tickers return data, data/prices.json is left untouched.
Standard library only. Meant to run in CI after the US close.
"""
import csv, io, json, pathlib, time, datetime, urllib.request, urllib.error

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / 'data' / 'prices.json'
URL = 'https://stooq.com/q/d/l/?s={s}&i=d&d1={d1}&d2={d2}'
KEEP = 260
BACKFILL_DAYS = 1100
HIST = ROOT / 'data' / 'history' / 'prices'
SUFFIX = {'NASDAQ': 'us', 'NYSE': 'us', 'AMEX': 'us', 'NYSEARCA': 'us', 'NYSEAMERICAN': 'us', 'BATS': 'us', 'OTC': 'us',
          'NYSE AMERICAN': 'us', 'HKEX': 'hk', 'TSE': 'jp', 'LSE': 'uk', 'XETR': 'de', 'XETRA': 'de', 'FWB': 'de'}
CCY = {'us': 'USD', 'hk': 'HKD', 'jp': 'JPY', 'uk': 'GBP', 'de': 'EUR'}


def stooq_symbols(tv):
    tv = tv.split('·')[0].split(',')[0].strip()
    if ':' not in tv:
        return []
    ex, code = tv.split(':', 1)
    ex, code = ex.strip(), code.strip()
    if not code.replace('.', '').replace('-', '').isalnum():
        return []
    sfx = SUFFIX.get(ex.upper())
    if not sfx:
        return []
    code = code.lower().replace('.', '-')
    out = [f'{code}.{sfx}']
    if sfx == 'hk':
        out = [f'{code.lstrip("0") or "0"}.hk', f'{code.zfill(4)}.hk']
    return list(dict.fromkeys(out))


def fetch(sym, days=400):
    d2 = datetime.date.today()
    d1 = d2 - datetime.timedelta(days=days)
    req = urllib.request.Request(URL.format(s=sym, d1=d1.strftime('%Y%m%d'), d2=d2.strftime('%Y%m%d')),
                                 headers={'User-Agent': 'PhysicalAIAtlas/1.0 (+github actions)'})
    with urllib.request.urlopen(req, timeout=12) as r:
        text = r.read().decode('utf-8', 'replace')
    rows = []
    for row in csv.DictReader(io.StringIO(text)):
        try:
            rows.append([row['Date'], float(row['Open']), float(row['High']), float(row['Low']), float(row['Close']), float(row.get('Volume') or 0)])
        except (KeyError, ValueError, TypeError):
            continue
    return rows, text[:120]


def run():
    atlas = json.loads((ROOT / 'data' / 'atlas.json').read_text())
    l2g = {l['key']: l.get('group') for l in atlas.get('layers', [])}
    tick = {}
    for c in atlas.get('companies', []):
        tk = c.get('ticker') or {}
        tv = tk.get('tv') if isinstance(tk, dict) else None
        if not tv:
            continue
        e = tick.setdefault(tv, {'names': [], 'groups': set(), 'parent': tk.get('parent') or ''})
        e['names'].append(c['name'])
        g = c.get('group') or l2g.get(c.get('layer'))
        if g and not tk.get('parent'):
            e['groups'].add(g)
    series, miss = {}, {}
    for tv, e in sorted(tick.items()):
        syms = stooq_symbols(tv)
        if not syms:
            miss[tv] = 'exchange not covered by the free source'
            continue
        got = None
        hp = HIST / (tv.replace(':', '_').replace(' ', '_').replace('/', '_') + '.csv')
        old = list(csv.reader(open(hp))) [1:] if hp.exists() else []
        for s in syms:
            try:
                rows, head = fetch(s, 20 if len(old) > 200 else BACKFILL_DAYS)
            except Exception as err:  # any one ticker failing must not stop the run
                head, rows = repr(err)[:120], []
            if len(rows) >= 5:
                got = (s, rows)
                break
            time.sleep(0.4)
        if not got:
            miss[tv] = 'no data returned: ' + head.replace('\n', ' ')[:80]
            print('  miss', tv, miss[tv], flush=True)
            fails = sum(1 for v in miss.values() if v.startswith('no data'))
            if fails >= 12 and not series:
                print('prices: source is not answering, stopping early', flush=True)
                return
            continue
        print('  ok', tv, got[0], len(got[1]), flush=True)
        s, rows = got
        merged = {r[0]: r for r in old}
        merged.update({r[0]: [r[0]] + [f'{x:.4f}' for x in r[1:5]] + [str(int(r[5]))] for r in rows})
        HIST.mkdir(parents=True, exist_ok=True)
        with open(hp, 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['date', 'open', 'high', 'low', 'close', 'volume'])
            w.writerows(merged[d] for d in sorted(merged))
        rows = [[d, *map(float, merged[d][1:6])] for d in sorted(merged)][-KEEP:]
        series[tv] = {'src': s, 'ccy': CCY.get(s.rsplit('.', 1)[1], ''), 'names': e['names'], 'parent': e['parent'],
                      'groups': sorted(e['groups']),
                      'd': [r[0] for r in rows], 'o': [round(r[1], 4) for r in rows], 'h': [round(r[2], 4) for r in rows],
                      'l': [round(r[3], 4) for r in rows], 'c': [round(r[4], 4) for r in rows], 'v': [int(r[5]) for r in rows]}
        time.sleep(0.4)
    print(f'prices: {len(series)} of {len(tick)} tickers, {len(miss)} missing')
    if len(series) < 0.5 * max(1, len(tick) - sum(1 for v in miss.values() if v.startswith('exchange'))):
        print('prices: too few series, keeping the existing file')
        for k, v in list(miss.items())[:15]:
            print('  miss', k, v)
        return
    # segment indices: equal weight of daily returns over pure-play constituents, rebased to 100
    dates = sorted({d for s in series.values() for d in s['d']})[-KEEP:]
    idx = {}
    for g in sorted({g for s in series.values() for g in s['groups']}):
        mem = [s for s in series.values() if g in s['groups']]
        cl = [dict(zip(s['d'], s['c'])) for s in mem]
        lvl, out, prev = 100.0, [], None
        for d in dates:
            if prev is not None:
                rs = [m[d] / m[prev] - 1 for m in cl if d in m and prev in m and m[prev]]
                if rs:
                    lvl *= 1 + sum(rs) / len(rs)
            out.append(round(lvl, 3))
            prev = d
        idx[g] = {'members': len(mem), 'd': dates, 'c': out}
    OUT.write_text(json.dumps({'as_of': max(dates) if dates else '', 'fetched': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'),
                               'source': {'title': 'Stooq daily prices', 'url': 'https://stooq.com'},
                               'note': 'Daily closes, not real time. Segment indices are equal weight of daily returns over pure-play listed companies, rebased to 100.',
                               'series': series, 'indices': idx, 'missing': miss}, separators=(',', ':')))
    print('prices: wrote', OUT, round(OUT.stat().st_size / 1e6, 2), 'MB, indices', {g: v['members'] for g, v in idx.items()})


if __name__ == '__main__':
    run()
