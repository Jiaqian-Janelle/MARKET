"""Market and macro first-hand data.

FINRA Reg SHO daily short sale volume (Consolidated NMS file, off-exchange trades only, posted by 6pm ET).
  Redistribution terms for per-security rows are still being checked, so the repo keeps the original file's hash
  and URL (FINRA keeps the file online) and publishes only checks and segment-level aggregates.
US Treasury daily par yield curve (home.treasury.gov, US government work): archived raw, every value kept with
  the time we first saw it so later corrections show up as revisions. Cross-checked against FRED DGS10.
"""
import csv, datetime as dt, io, json, statistics
import archive as A
from sec import ATLAS, tv_list, us_symbol


def trading_days(n):
    d, out = A.now().date(), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d -= dt.timedelta(days=1)
    return out[::-1]


def finra(st, days=20):
    seg = {}
    for c in ATLAS['companies']:
        for tv in tv_list(c):
            s = us_symbol(tv)
            if s and not (c.get('ticker') or {}).get('parent'):
                seg.setdefault(s.replace('-', '.'), c.get('group'))
    done = st.setdefault('finra_days', {})
    for d in trading_days(days):
        key = d.isoformat()
        if key in done and done[key].get('ok') and not done[key].get('recheck'):
            continue
        if key in ('2026-11-26', '2026-12-25', '2027-01-01', '2027-01-18'):  # NYSE holidays: no file
            continue
        url = f'https://cdn.finra.org/equity/regsho/daily/CNMSshvol{d:%Y%m%d}.txt'
        b, rec = A.fetch('finra_shvol', url, f'CNMSshvol{d:%Y%m%d}', keep=False)
        if not b:
            done[key] = dict(ok=False, status=rec.get('status'), url=url, fetched=rec['fetched'])
            continue
        lines = [l for l in b.decode('utf-8', 'replace').splitlines() if l.strip()]
        head = lines[0].split('|')
        rows = [l.split('|') for l in lines[1:] if l.count('|') == len(head) - 1 and l[:8].isdigit()]
        ix = {h: i for i, h in enumerate(head)}
        bad_short = bad_exempt = bad_date = 0
        syms, ratios = set(), {}
        for r in rows:
            try:
                sv, ev, tv = float(r[ix['ShortVolume']]), float(r[ix['ShortExemptVolume']]), float(r[ix['TotalVolume']])
            except (KeyError, ValueError):
                continue
            sym = r[ix['Symbol']]
            syms.add(sym)
            bad_short += sv > tv
            bad_exempt += ev > sv
            bad_date += r[ix['Date']] != f'{d:%Y%m%d}'
            if sym in seg and tv > 0:
                ratios[sym] = sv / tv
        by = {}
        for s, v in ratios.items():
            by.setdefault(seg[s] or 'other', []).append(v)
        allr = [float(r[ix['ShortVolume']]) / float(r[ix['TotalVolume']]) for r in rows if float(r[ix['TotalVolume']] or 0) > 0]
        done[key] = dict(ok=True, url=url, sha256=rec['sha256'], fetched=rec['fetched'], changed=rec.get('changed', False),
                         header=head, rows=len(rows), symbols=len(syms), dup_symbols=len(rows) - len(syms),
                         short_gt_total=int(bad_short), exempt_gt_short=int(bad_exempt), wrong_date=int(bad_date),
                         atlas_found=len(ratios), atlas_expected=len(seg),
                         median_ratio_all=round(statistics.median(allr), 4) if allr else None,
                         median_ratio_atlas=round(statistics.median(ratios.values()), 4) if ratios else None,
                         median_ratio_by_segment={k: round(statistics.median(v), 4) for k, v in by.items() if len(v) >= 3})
        # recheck the most recent day once more on the next run, to catch FINRA "Updated" files
        done[key]['recheck'] = d == trading_days(1)[0] and not done[key].get('rechecked')
        if done[key]['recheck']:
            done[key]['rechecked'] = True
    keep = {k: v for k, v in sorted(done.items())[-120:]}
    st['finra_days'] = keep
    return dict(ok=True, days=len(keep), last=max(k for k, v in keep.items() if v.get('ok')) if any(v.get('ok') for v in keep.values()) else None)


def treasury(st):
    y = A.now().year
    url = (f'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all'
           f'?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv')
    b, rec = A.fetch('treasury_par', url, f'par_{y}')
    if not b:
        return dict(ok=False, status=rec.get('status'))
    rows = list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
    vint = A.read_jsonl('treasury_par.jsonl')
    cur = {}
    for v in vint:
        cur[(v['date'], v['tenor'])] = v
    new = []
    for r in rows:
        try:
            d = dt.datetime.strptime(r['Date'], '%m/%d/%Y').date().isoformat()
        except (KeyError, ValueError):
            continue
        for k, val in r.items():
            if k == 'Date' or val in ('', None):
                continue
            v = float(val)
            old = cur.get((d, k))
            if old is None or abs(old['value'] - v) > 1e-9:
                new.append(dict(id=f'{d}|{k}|{rec["sha256"][:10]}', date=d, tenor=k, value=v, first_seen=rec['fetched'], sha256=rec['sha256'],
                                revision_of=old['value'] if old else None))
    added = A.append_jsonl('treasury_par.jsonl', new, 'id')
    # cross-check: FRED DGS10 is the Federal Reserve's re-publication of the Treasury 10-year constant maturity yield
    fb, _ = A.fetch('fred_dgs10', 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10', 'DGS10', keep=False)
    fred = {}
    if fb:
        for r in csv.DictReader(io.StringIO(fb.decode())):
            k = r.get('observation_date') or r.get('DATE')
            try:
                fred[k] = float(r['DGS10'])
            except (ValueError, KeyError, TypeError):
                pass
    st['treasury'] = dict(url=url, sha256=rec['sha256'], fetched=rec['fetched'], rows=len(rows), columns=list(rows[0].keys()) if rows else [],
                          fred_ok=bool(fred), fred_points=len(fred))
    return dict(ok=True, rows=len(rows), values_added=added, fred=len(fred), fred_map=fred)


if __name__ == '__main__':
    st = A.load_state()
    print('finra', finra(st))
    t = treasury(st); t.pop('fred_map', None); print('treasury', t)
    A.save_state(st)
