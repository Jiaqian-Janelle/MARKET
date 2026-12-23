"""Collect first-hand public data, run the reliability checks and write data/primary/health.json for the
Data sources page. Every check is computed from the stored records, so anyone can rerun it."""
import datetime as dt, json, re, sys, traceback
import archive as A
import sec, market

TODAY = A.now().date()


def bdays(a, b):
    a, b = dt.date.fromisoformat(a[:10]), dt.date.fromisoformat(b[:10])
    n, d = 0, a
    while d < b:
        d += dt.timedelta(days=1)
        n += d.weekday() < 5
    return n


def rate(ok, n):
    return round(ok / n, 4) if n else None


def check(name, ok, n, what, examples=(), kind='integrity'):
    return dict(name=name, passed=int(ok), total=int(n), rate=rate(ok, n), what=what, examples=list(examples)[:5], kind=kind)


def form4_checks():
    rows = sec_rows = A.read_jsonl('form4.jsonl')
    C, ex = [], {}
    req = [r for r in rows if r.get('owner') and r.get('date') and r.get('code') and r.get('shares') is not None]
    C.append(check('Required fields present', len(req), len(rows), 'Owner, transaction date, code and share count are all filled in.'))
    order = [r for r in rows if r.get('date') and r['date'] <= r['filed']]
    C.append(check('Transaction date not after filing date', len(order), len([r for r in rows if r.get('date')]), 'A Form 4 cannot report a trade that has not happened yet.',
                   [r['url'] for r in rows if r.get('date') and r['date'] > r['filed']]))
    sym = [r for r in rows if (r.get('xml_symbol') or '').upper().replace('.', '-') == r['symbol'].upper().replace('.', '-')]
    C.append(check('Issuer symbol in the filing matches our ticker', len(sym), len(rows), 'The ticker printed inside the XML is the one we mapped from the SEC ticker file.',
                   [r['url'] for r in rows if (r.get('xml_symbol') or '').upper().replace('.', '-') != r['symbol'].upper().replace('.', '-')]))
    px = [r for r in rows if r.get('code') in ('P', 'S')]
    pos = [r for r in px if (r.get('price') or 0) > 0]
    C.append(check('Open-market buys and sells carry a price', len(pos), len(px), 'Codes P and S are market trades, so the price must be above zero.',
                   [r['url'] for r in px if not (r.get('price') or 0) > 0]))
    # running holdings: within one filing, same security and ownership form, the shares owned after each row must follow
    # from the previous row plus or minus the shares traded
    ok = n = 0; bad = []
    by = {}
    for r in rows:
        by.setdefault((r['accession'], r.get('security'), r.get('direct'), r.get('nature')), []).append(r)
    for g in by.values():
        g.sort(key=lambda r: r['seq'])
        for a, b in zip(g, g[1:]):
            if None in (a.get('after'), b.get('after'), b.get('shares')) or b.get('ad') not in ('A', 'D'):
                continue
            n += 1
            exp = a['after'] + (b['shares'] if b['ad'] == 'A' else -b['shares'])
            if abs(exp - b['after']) <= 1:
                ok += 1
            else:
                bad.append(b['url'])
    C.append(check('Holdings arithmetic adds up', ok, n, 'Shares owned after each trade equal the previous balance plus or minus the shares traded. Filers sometimes list trades out of order or report one end-of-day balance, so a miss is a flag about the filing, not about our parsing.', bad, kind='flag'))
    lag = [bdays(r['date'], r['filed']) for r in rows if r.get('date') and r['date'] <= r['filed'] and r['form'] == '4']
    late = sum(l > 2 for l in lag)
    beh = dict(transactions=len(rows), filings=len({r['accession'] for r in rows}), issuers=len({r['symbol'] for r in rows}),
               late_share=rate(late, len(lag)), median_lag_bdays=sorted(lag)[len(lag) // 2] if lag else None,
               codes={c: sum(r.get('code') == c for r in rows) for c in sorted({r.get('code') for r in rows if r.get('code')})},
               plan_10b5_1_share=rate(sum(r.get('plan_10b5_1') for r in rows), len(rows)),
               open_market_buy_value=round(sum((r.get('shares') or 0) * (r.get('price') or 0) for r in rows if r.get('code') == 'P')),
               open_market_sell_value=round(sum((r.get('shares') or 0) * (r.get('price') or 0) for r in rows if r.get('code') == 'S')))
    recent = sorted([r for r in rows if r.get('code') in ('P', 'S')], key=lambda r: r['accepted'], reverse=True)[:25]
    sample = [dict(accepted=r['accepted'], company=r['company'], symbol=r['symbol'], owner=r.get('owner'), role=r.get('role') or r.get('title'),
                   code=r['code'], shares=r.get('shares'), price=r.get('price'), date=r.get('date'), url=r['url'], sha256=r['sha256'][:12],
                   plan=r.get('plan_10b5_1')) for r in recent]
    return C, beh, sample


def usd(s):
    m = re.search(r'\$\s?([\d.,]+)\s?(B|M|K)?', s or '')
    if not m:
        return None
    v = float(m.group(1).replace(',', ''))
    return v * {'B': 1e9, 'M': 1e6, 'K': 1e3}.get(m.group(2) or '', 1)


def formd_checks():
    rows = A.read_jsonl('formd.jsonl')
    C = []
    num = [r for r in rows if r.get('offering') is not None and r.get('sold') is not None]
    C.append(check('Amount sold not above offering size', sum(r['sold'] <= r['offering'] + 1 for r in num), len(num), 'Total sold cannot exceed the total offering amount.'))
    full = [r for r in num if r.get('remaining') is not None]
    C.append(check('Sold plus remaining equals offering', sum(abs(r['sold'] + r['remaining'] - r['offering']) <= 1 for r in full), len(full),
                   'The three amounts on the form must add up.'))
    cmp_ = []
    for r in rows:
        a = usd(r.get('atlas_round'))
        if a and r.get('sold'):
            cmp_.append(dict(company=r['company'], atlas=a, form_d=r['sold'], ratio=round(r['sold'] / a, 2), url=r['url']))
    agree = [c for c in cmp_ if 0.75 <= c['ratio'] <= 1.33]
    C.append(check('Form D amount agrees with the Atlas round (within 25%)', len(agree), len(cmp_),
                   'Cross-check of a news-sourced round size against the company\'s own filing. A mismatch can be a different round or tranche, so it is a flag for review, not an error.',
                   [c['url'] for c in cmp_ if c not in agree], kind='flag'))
    sample = [dict(filed=r['filed'], company=r['company'], form=r['form'], offering=r.get('offering_raw'), sold=r.get('sold'), investors=r.get('investors'),
                   first_sale=r.get('first_sale'), industry=r.get('industry'), url=r['url'], sha256=r['sha256'][:12]) for r in sorted(rows, key=lambda r: r['filed'], reverse=True)[:25]]
    return C, dict(filings=len(rows), companies=len({r['company'] for r in rows}), compared=cmp_), sample


def finra_checks(st):
    HOL = {'2026-01-01', '2026-01-19', '2026-02-16', '2026-04-03', '2026-05-25', '2026-06-19', '2026-07-03', '2026-09-07', '2026-11-26', '2026-12-25',
           '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24'}
    cutoff = (A.now() - dt.timedelta(hours=23)).date().isoformat()  # FINRA posts by 6pm ET, so today's file may not exist yet
    days = {k: v for k, v in st.get('finra_days', {}).items() if k not in HOL and (v.get('ok') or k < cutoff)}
    got = [v for v in days.values() if v.get('ok')]
    C = [check('File published for each weekday', len(got), len(days), 'A missing weekday is either a market holiday or a gap. FINRA posts by 6pm ET.',
               [v.get('url') for v in days.values() if not v.get('ok')]),
         check('Header is the documented format', sum(v.get('header') == ['Date', 'Symbol', 'ShortVolume', 'ShortExemptVolume', 'TotalVolume', 'Market'] for v in got), len(got),
               'Date | Symbol | ShortVolume | ShortExemptVolume | TotalVolume | Market.'),
         check('Short volume never above total volume', sum(v['short_gt_total'] == 0 for v in got), len(got), 'Checked on every row of every file.'),
         check('Exempt short volume never above short volume', sum(v['exempt_gt_short'] == 0 for v in got), len(got), 'Checked on every row of every file.'),
         check('Every row carries the file date', sum(v['wrong_date'] == 0 for v in got), len(got), 'Rows dated on another day would mean a stale or mixed file.'),
         check('No duplicate symbols', sum(v['dup_symbols'] == 0 for v in got), len(got), 'Each symbol appears once per file.')]
    series = [dict(date=k, all=v.get('median_ratio_all'), atlas=v.get('median_ratio_atlas'), seg=v.get('median_ratio_by_segment'), rows=v.get('rows'),
                   covered=v.get('atlas_found'), expected=v.get('atlas_expected'), changed=v.get('changed'), sha256=(v.get('sha256') or '')[:12], url=v.get('url'))
              for k, v in sorted(days.items()) if v.get('ok')]
    return C, dict(days=len(got), updated_files=sum(bool(v.get('changed')) for v in got)), series


def treasury_checks(st, fred):
    vals = A.read_jsonl('treasury_par.jsonl')
    latest = {}
    for v in vals:
        latest[(v['date'], v['tenor'])] = v
    cur = list(latest.values())
    C = [check('Yields in a plausible range (0 to 20%)', sum(0 <= v['value'] <= 20 for v in cur), len(cur), 'Guards against unit or parsing errors.')]
    dates = sorted({v['date'] for v in cur})
    C.append(check('Published dates are weekdays', sum(dt.date.fromisoformat(d).weekday() < 5 for d in dates), len(dates), 'Treasury publishes the curve on business days only.'))
    ten = {v['date']: v['value'] for v in cur if v['tenor'] == '10 Yr'}
    both = [d for d in ten if d in fred]
    C.append(check('10-year matches FRED DGS10', sum(abs(ten[d] - fred[d]) <= 0.005 for d in both), len(both),
                   'FRED re-publishes the Treasury 10-year constant maturity yield, so the two must agree to the basis point.',
                   [f'{d}: Treasury {ten[d]} FRED {fred[d]}' for d in both if abs(ten[d] - fred[d]) > 0.005]))
    rev = [v for v in vals if v.get('revision_of') is not None]
    last = dates[-1] if dates else None
    curve = [dict(tenor=v['tenor'], value=v['value']) for v in cur if v['date'] == last]
    return C, dict(dates=len(dates), values=len(cur), revisions=len(rev), last=last, url=st.get('treasury', {}).get('url'), sha256=(st.get('treasury', {}).get('sha256') or '')[:12]), curve


def status(checks, fresh):
    rates = [c['rate'] for c in checks if c['rate'] is not None and c.get('kind') != 'flag']
    if not rates or not fresh:
        return 'red' if not rates else 'amber'
    return 'green' if min(rates) >= 0.99 else 'amber'


if __name__ == '__main__':
    st = A.load_state()
    runs, fred = {}, {}
    for name, fn in (('form4', lambda: sec.form4(st)), ('formd', lambda: sec.form_d(st)), ('finra', lambda: market.finra(st)), ('treasury', lambda: market.treasury(st))):
        try:
            out = fn()
            if name == 'treasury':
                fred = out.pop('fred_map', {})
            runs[name] = dict(out, ran=A.iso())
        except Exception as e:
            traceback.print_exc()
            runs[name] = dict(ok=False, error=repr(e)[:300], ran=A.iso())
        print(name, runs[name], flush=True)
        A.save_state(st)
    f4 = form4_checks(); fd = formd_checks(); fi = finra_checks(st); tr = treasury_checks(st, fred)
    last_f4 = max((r['accepted'] for r in A.read_jsonl('form4.jsonl')), default=None)
    H = dict(as_of=A.iso(), policy=dict(
        tier1='Original bytes archived: publisher may revise or withdraw (Treasury curve). FINRA files are tier 1 by nature, but their redistribution terms are still being checked, so only hashes and aggregates are public.',
        tier2='URL and sha256 only: the publisher keeps the document at a permanent address (SEC filings).',
        tier3='Licensed secondary source with spot checks against official closes (prices, private repository).'),
        sources=[
            dict(key='form4', name='SEC Form 4 · insider transactions', publisher='U.S. Securities and Exchange Commission', tier=2, home='https://www.sec.gov/edgar/search/',
                 run=runs.get('form4'), checks=f4[0], facts=f4[1], sample=f4[2], last_record=last_f4,
                 status=status(f4[0], runs.get('form4', {}).get('ok'))),
            dict(key='formd', name='SEC Form D · private offerings', publisher='U.S. Securities and Exchange Commission', tier=2, home='https://www.sec.gov/edgar/search/',
                 run=runs.get('formd'), checks=fd[0], facts={k: v for k, v in fd[1].items() if k != 'compared'}, compared=fd[1]['compared'], sample=fd[2],
                 status=status(fd[0], runs.get('formd', {}).get('ok')) if fd[1]['filings'] else ('amber' if runs.get('formd', {}).get('ok') else 'red')),
            dict(key='finra', name='FINRA Reg SHO · daily short sale volume', publisher='FINRA', tier=1, home='https://www.finra.org/finra-data/browse-catalog/short-sale-volume-data/daily-short-sale-volume-files',
                 run=runs.get('finra'), checks=fi[0], facts=fi[1], series=fi[2], note='Off-exchange trades only, not consolidated with exchange volume, and not the same as short interest.',
                 status=status(fi[0], runs.get('finra', {}).get('ok'))),
            dict(key='treasury', name='U.S. Treasury · daily par yield curve', publisher='U.S. Department of the Treasury', tier=1, home='https://home.treasury.gov/resource-center/data-chart-center/interest-rates',
                 run=runs.get('treasury'), checks=tr[0], facts=tr[1], curve=tr[2], status=status(tr[0], runs.get('treasury', {}).get('ok'))),
        ])
    (A.PD / 'health.json').write_text(json.dumps(H, indent=1, ensure_ascii=False))
    print('health', {s['key']: s['status'] for s in H['sources']})
