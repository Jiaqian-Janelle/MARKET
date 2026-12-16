"""13F-HR holdings collector (SEC EDGAR).

Pulls each tracked manager's two most recent 13F-HR filings, parses the information
table, and writes a compact real-holdings snapshot per firm plus an index. This is the
only genuinely real position data available for these firms:
  - quarterly, filed up to 45 days after quarter-end (so it lags)
  - US-listed long equity/options positions only (no shorts, no cash, no derivatives
    beyond listed options, no non-US securities)
It is a reported footprint, NOT a live book or the firm's actual strategy/alpha.

Needs the SEC_USER_AGENT secret (contact email), same as the edgar collector.
Runs in CI; the sandbox cannot reach sec.gov.
"""
import json, os, sys, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(__file__))
from common import DATA, http_get

# firm_id must match ids in data/firms.json so the site can cross-link
FILERS = [
    ('citadel',     'Citadel Advisors',        1423053),
    ('millennium',  'Millennium Management',   1273087),
    ('twosigma',    'Two Sigma Investments',   1179392),
    ('deshaw',      'D. E. Shaw',              1009207),
    ('point72',     'Point72 Asset Management', 1603466),
    ('aqr',         'AQR Capital Management',  1167557),
    ('bridgewater', 'Bridgewater Associates',  1350694),
    ('rentec',      'Renaissance Technologies', 1037389),
]
OUT = DATA / 'holdings'
TOPN = 200  # positions kept per firm (by value) — enough for consensus/crowding analysis


def _ua():
    return os.environ.get('SEC_USER_AGENT', '').strip()


def _local(tag):
    return tag.rsplit('}', 1)[-1]


def latest_13f(cik, ua):
    """Return list of (accession_no_dashes, period, filingDate) for recent 13F-HR, newest first."""
    raw = http_get(f'https://data.sec.gov/submissions/CIK{cik:010d}.json', ua=ua, pause=2, tries=4)
    if not raw:
        return []
    sub = json.loads(raw)
    rec = sub.get('filings', {}).get('recent', {})
    forms = rec.get('form', [])
    accs = rec.get('accessionNumber', [])
    fdts = rec.get('filingDate', [])
    rdts = rec.get('reportDate', [])
    out = []
    for i, f in enumerate(forms):
        if f == '13F-HR':
            out.append((accs[i].replace('-', ''), rdts[i], fdts[i]))
    return out  # recent is already newest-first


def info_table_url(cik, accno, ua):
    idx = http_get(f'https://www.sec.gov/Archives/edgar/data/{cik}/{accno}/index.json', ua=ua, pause=2, tries=3)
    if not idx:
        return None
    items = json.loads(idx).get('directory', {}).get('item', [])
    cand = [it for it in items if it.get('name', '').lower().endswith('.xml') and it.get('name', '').lower() != 'primary_doc.xml']
    if not cand:
        return None
    # prefer a name that looks like an information table, else the largest xml
    def score(it):
        n = it.get('name', '').lower()
        hint = any(k in n for k in ('info', 'table', 'holding', '13f'))
        try:
            sz = int(it.get('size') or 0)
        except (TypeError, ValueError):
            sz = 0
        return (hint, sz)
    best = max(cand, key=score)
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{accno}/{best['name']}"


def parse_info_table(raw, value_mult):
    """Return {cusip: {issuer, cusip, value, shares, opt}} aggregated across rows."""
    holdings = {}
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return holdings
    for el in root.iter():
        if _local(el.tag) != 'infoTable':
            continue
        issuer = cusip = ''
        value = shares = 0.0
        putcall = ''
        for ch in el:
            lt = _local(ch.tag)
            if lt == 'nameOfIssuer':
                issuer = ' '.join((ch.text or '').split())  # collapse the padding SEC filers leave in names
            elif lt == 'cusip':
                cusip = (ch.text or '').strip().upper()
            elif lt == 'value':
                try:
                    value = float((ch.text or '0').replace(',', ''))
                except ValueError:
                    value = 0.0
            elif lt == 'putCall':
                putcall = (ch.text or '').strip().upper()
            elif lt == 'shrsOrPrnAmt':
                for g in ch:
                    if _local(g.tag) == 'sshPrnamt':
                        try:
                            shares = float((g.text or '0').replace(',', ''))
                        except ValueError:
                            shares = 0.0
        if not cusip:
            continue
        value *= value_mult
        key = cusip + ('|' + putcall if putcall else '')
        h = holdings.setdefault(key, {'issuer': issuer, 'cusip': cusip, 'value': 0.0, 'shares': 0.0, 'opt': bool(putcall)})
        h['value'] += value
        h['shares'] += shares
    return holdings


def fetch_period(cik, accno, filing_date, ua):
    url = info_table_url(cik, accno, ua)
    if not url:
        return None
    raw = http_get(url, ua=ua, pause=2, tries=4)
    if not raw:
        return None
    mult = 1.0 if int(filing_date[:4]) >= 2023 else 1000.0  # value unit: whole $ since 2023, $thousands before
    return parse_info_table(raw, mult)


def classify_changes(cur, prev):
    """cur/prev: {cusip(equity only): {...}}. Classify by shares."""
    new, exited, added, trimmed = [], [], [], []
    for k, h in cur.items():
        p = prev.get(k)
        if not p or p['shares'] == 0:
            new.append({'issuer': h['issuer'], 'cusip': h['cusip'], 'value': h['value'], 'd_shares': h['shares']})
        elif h['shares'] > p['shares'] * 1.02:
            added.append({'issuer': h['issuer'], 'cusip': h['cusip'], 'value': h['value'], 'd_shares': h['shares'] - p['shares'], 'd_value': h['value'] - p['value']})
        elif h['shares'] < p['shares'] * 0.98:
            trimmed.append({'issuer': h['issuer'], 'cusip': h['cusip'], 'value': h['value'], 'd_shares': h['shares'] - p['shares'], 'd_value': h['value'] - p['value']})
    for k, p in prev.items():
        if k not in cur:
            exited.append({'issuer': p['issuer'], 'cusip': p['cusip'], 'value': p['value'], 'd_shares': -p['shares']})
    new.sort(key=lambda x: -x['value'])
    exited.sort(key=lambda x: -x['value'])
    added.sort(key=lambda x: -abs(x.get('d_value', 0)))
    trimmed.sort(key=lambda x: -abs(x.get('d_value', 0)))
    return {'new': new[:12], 'exited': exited[:12], 'added': added[:12], 'trimmed': trimmed[:12]}


def run():
    ua = _ua()
    if not ua:
        print('holdings: SEC_USER_AGENT not set - skipped')
        return
    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for fid, name, cik in FILERS:
        try:
            fils = latest_13f(cik, ua)
            if not fils:
                print(f'  holdings {fid}: no 13F-HR found')
                continue
            cur_acc, cur_period, cur_filed = fils[0]
            # quarterly data: skip the multi-MB refetch if we already have this period
            ex = OUT / f'{fid}.json'
            if ex.exists():
                try:
                    if json.loads(ex.read_text()).get('period') == cur_period:
                        prev_doc = json.loads(ex.read_text())
                        index.append({'firm': fid, 'name': name, 'period': cur_period, 'filed': cur_filed,
                                      'total_value': prev_doc['total_value'], 'n_positions': prev_doc['n_positions']})
                        print(f'  holdings {fid}: period {cur_period} already stored - skip')
                        continue
                except Exception:
                    pass
            cur = fetch_period(cik, cur_acc, cur_filed, ua)
            if cur is None:
                print(f'  holdings {fid}: could not fetch info table')
                continue
            prev = {}
            prev_period = None
            if len(fils) > 1:
                prev_acc, prev_period, prev_filed = fils[1]
                prev = fetch_period(cik, prev_acc, prev_filed, ua) or {}
            # equity book = non-option rows keyed by cusip
            eq = {}
            for h in cur.values():
                if h['opt']:
                    continue
                e = eq.setdefault(h['cusip'], {'issuer': h['issuer'], 'cusip': h['cusip'], 'value': 0.0, 'shares': 0.0})
                e['value'] += h['value']; e['shares'] += h['shares']
            prev_eq = {}
            for h in prev.values():
                if h['opt']:
                    continue
                e = prev_eq.setdefault(h['cusip'], {'issuer': h['issuer'], 'cusip': h['cusip'], 'value': 0.0, 'shares': 0.0})
                e['value'] += h['value']; e['shares'] += h['shares']
            total = sum(e['value'] for e in eq.values()) or 1.0
            n_opt = sum(1 for h in cur.values() if h['opt'])
            rows = sorted(eq.values(), key=lambda x: -x['value'])
            for e in rows:
                e['pct'] = round(e['value'] / total * 100, 3)
            top = rows[:TOPN]
            hhi = round(sum((e['value'] / total) ** 2 for e in eq.values()) * 10000, 1)  # Herfindahl, 0-10000
            top10 = round(sum(e['value'] for e in rows[:10]) / total * 100, 1)
            changes = classify_changes(eq, prev_eq) if prev_eq else {'new': [], 'exited': [], 'added': [], 'trimmed': []}
            doc = {'firm': fid, 'name': name, 'cik': cik, 'period': cur_period, 'filed': cur_filed,
                   'prev_period': prev_period, 'total_value': round(total), 'n_positions': len(eq),
                   'n_options': n_opt, 'hhi': hhi, 'top10_pct': top10,
                   'top': [{'issuer': e['issuer'], 'cusip': e['cusip'], 'value': round(e['value']), 'shares': round(e['shares']), 'pct': e['pct']} for e in top],
                   'changes': changes}
            (OUT / f'{fid}.json').write_text(json.dumps(doc, ensure_ascii=False))
            index.append({'firm': fid, 'name': name, 'period': cur_period, 'filed': cur_filed,
                          'total_value': round(total), 'n_positions': len(eq)})
            print(f'  holdings {fid}: {len(eq)} equity positions, period {cur_period}, ${round(total)/1e9:.1f}B')
        except Exception as e:
            print(f'  holdings {fid}: FAILED {e!r}')
    if index:
        (OUT / 'index.json').write_text(json.dumps({'firms': index}, ensure_ascii=False, indent=1))
    print(f'holdings: wrote {len(index)} firms')


if __name__ == '__main__':
    run()
