"""SEC EDGAR collector.

Reads the official daily form index (one file per business day) and keeps:
  - filings by tracked companies (Form D = private raise, S-1/F-1 = IPO, 8-K, 10-Q, 425 = merger ...)
  - Form D filings by unknown issuers whose name looks like robotics -> candidates (possible new companies)

SEC requires a User-Agent with a contact address: set the SEC_USER_AGENT secret, e.g.
  "Physical AI Atlas atlas-data@yourdomain.com". Without it the collector is skipped.
"""
import json, datetime as dt, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import (CONF, EVENTS, CANDS, http_get, load_companies, norm, record, save, load_state, save_state,
                    looks_relevant, now_utc, iso)

NAME = 'edgar/1'
FORM_KIND = {'D': 'funding', 'D/A': 'funding', 'S-1': 'ipo', 'S-1/A': 'ipo', 'F-1': 'ipo', 'F-1/A': 'ipo',
             'S-4': 'ma', '425': 'ma', 'SC 13D': 'stake', 'SC 13G': 'stake',
             'SCHEDULE 13D': 'stake', 'SCHEDULE 13D/A': 'stake', 'SCHEDULE 13G': 'stake', 'SCHEDULE 13G/A': 'stake'}
# EDGAR has filed Schedules 13D/13G under the form types "SCHEDULE 13D/13G" since Dec 2024; "SC 13D/13G" is legacy
NEW_FORM = {'SC 13D': 'SCHEDULE 13D', 'SC 13G': 'SCHEDULE 13G', 'SC 13D/A': 'SCHEDULE 13D/A', 'SC 13G/A': 'SCHEDULE 13G/A'}


def parse_index(text):
    rows, body = [], False
    for line in text.splitlines():
        if line.startswith('-----'):
            body = True
            continue
        if not body or not line.strip():
            continue
        parts = line.rstrip().split()
        if len(parts) < 5 or not parts[-1].startswith('edgar/'):
            continue
        fname, date, cik = parts[-1], parts[-2], parts[-3]
        head = line.rstrip()[:-len(fname)].rstrip()[:-len(date)].rstrip()[:-len(cik)].rstrip()
        # form type is the first column (12 chars wide); some types contain a space ("SC 13D")
        form = head[:12].strip()
        name = head[12:].strip()
        if not name:  # very long form types push the name over
            form, name = head.split(None, 1)
        rows.append(dict(form=form, name=name, cik=cik, date=date, file=fname))
    return rows


def filing_url(r):
    acc = r['file'].rsplit('/', 1)[-1].replace('.txt', '')
    return f"https://www.sec.gov/Archives/edgar/data/{int(r['cik'])}/{acc.replace('-', '')}/{acc}-index.htm"


EFTS = 'https://efts.sec.gov/LATEST/search-index?'


def efts_rows(day, forms, ua, page=100, cap=9900):
    """Filings for one day from EDGAR full-text search, in parse_index's row format.
    Used when SEC has not published that day's daily index (it stopped after 4 Dec 2026 for over a week)."""
    import urllib.parse
    rows, seen = [], set()
    fl = sorted(forms)
    for i in range(0, len(fl), 6):  # a few form types per query keeps each result set under the 10,000-hit window
        start = 0
        while start < cap:
            qs = urllib.parse.urlencode(dict(forms=','.join(fl[i:i + 6]), startdt=f'{day:%Y-%m-%d}', enddt=f'{day:%Y-%m-%d}', **({'from': start} if start else {})))
            raw = http_get(EFTS + qs, ua=ua, pause=2, tries=3)
            if not raw:
                return None
            hits = json.loads(raw).get('hits', {})
            batch = hits.get('hits', [])
            for h in batch:
                src = h.get('_source', {})
                adsh = src.get('adsh') or h.get('_id', '').split(':')[0]
                form = src.get('form') or ''
                if not adsh or adsh in seen or form not in forms:
                    continue
                seen.add(adsh)
                cik = (src.get('ciks') or ['0'])[0]
                name = re.sub(r'(\s*\([^)]*\))+\s*$', '', ((src.get('display_names') or [''])[0])).strip()
                rows.append(dict(form=form, name=name, cik=cik, date=(src.get('file_date') or '').replace('-', ''),
                                 file=f'edgar/data/{int(cik)}/{adsh}.txt'))
            total = (hits.get('total') or {}).get('value', 0)
            start += len(batch)
            if not batch or start >= total:
                break
    return rows


def run(days_back=5):
    ua = os.environ.get('SEC_USER_AGENT', '').strip()
    if '@' not in ua:
        print('edgar: SEC_USER_AGENT not set (needs a contact email) - skipped')
        return 0, 0
    st = load_state()
    comps = load_companies()
    by_norm = {}
    for c in comps:
        for n in c['names']:
            by_norm.setdefault(norm(n), c['id'])
    forms = set(CONF['edgar_forms'])
    forms |= {NEW_FORM[f] for f in forms if f in NEW_FORM}
    today = now_utc().date()
    last = dt.datetime.strptime(st['edgar_last_date'], '%Y%m%d').date() if st.get('edgar_last_date') else today - dt.timedelta(days=days_back)
    day = last + dt.timedelta(days=1)
    events, cands, done = [], [], last
    while day < today:  # today's index is published the next morning
        if day.weekday() >= 5:  # no index on weekends
            done = day
            day += dt.timedelta(days=1)
            continue
        q = (day.month - 1) // 3 + 1
        url = f'https://www.sec.gov/Archives/edgar/daily-index/{day.year}/QTR{q}/form.{day:%Y%m%d}.idx'
        raw = http_get(url, ua=ua, pause=2, tries=4)
        fts_rows = None
        if raw is False:  # SEC answers 403 both for blocks and for files not published yet: check the directory listing
            fname = f'form.{day:%Y%m%d}.idx'
            listing = http_get(f'https://www.sec.gov/Archives/edgar/daily-index/{day.year}/QTR{q}/index.json', ua=ua, pause=2, tries=2)
            listed, later = None, False
            if listing:
                try:
                    items = [i.get('name', '') for i in json.loads(listing)['directory']['item']]
                    listed = fname in items
                    later = any(n.startswith('form.') and n > fname for n in items)  # SEC published a later day, so this one was skipped
                    if not listed:
                        print(f"edgar: newest daily index on SEC: {max((n for n in items if n.startswith('form.')), default='none')}")
                except (ValueError, KeyError, TypeError):
                    listed = None
            if listed is False and later and (today - day).days >= 4:
                print(f'edgar: {day} has no index on SEC (holiday or closure) - skipped')
            elif listed is False and (today - day).days >= 2:
                # the index is late (SEC stopped publishing it after 4 Dec 2026): read the day from full-text search instead
                fts = efts_rows(day, forms, ua)
                if fts is None:
                    print(f'edgar: {day} not published and full-text search unavailable; will retry next run')
                    break
                fts_rows = fts
                print(f'edgar: {day} index not published; read {len(fts)} filings from full-text search')
            elif (today - day).days <= 7:
                why = {True: 'listed by SEC but the download was refused', False: 'not published by SEC yet',
                       None: 'directory listing unavailable'}[listed]
                print(f'edgar: {day} {why}; will retry next run')
                break
            else:
                print(f'edgar: {day} skipped after a week of failures')
        if raw or fts_rows is not None:
            rows = fts_rows if fts_rows is not None else parse_index(raw.decode('latin-1'))
            pub = f'{day:%Y-%m-%d}T00:00:00Z'
            for r in rows:
                if r['form'] not in forms:
                    continue
                cid = by_norm.get(norm(r['name']))
                kind = FORM_KIND.get(r['form'], 'filing')
                title = f"{r['name']} filed SEC Form {r['form']}"
                extra = dict(form=r['form'], cik=r['cik'], filer=r['name'])
                if cid:
                    events.append(record(url=filing_url(r), title=title, source='SEC EDGAR', collector=NAME,
                                         published=pub, companies=[cid], kind=kind, extra=extra))
                elif r['form'] in ('D', 'S-1', 'F-1') and looks_relevant(r['name']):
                    cands.append(record(url=filing_url(r), title=title, source='SEC EDGAR', collector=NAME,
                                        published=pub, kind=kind, extra=extra))
            print(f'edgar: {day} {len(rows)} filings scanned')
        done = day
        day += dt.timedelta(days=1)
    n1, n2 = save(events, EVENTS), save(cands, CANDS)
    st['edgar_last_date'] = f'{done:%Y%m%d}'
    save_state(st)
    print(f'edgar: +{n1} events, +{n2} candidates')
    return n1, n2


if __name__ == '__main__':
    run()


# ---------- near-real-time: EDGAR "latest filings" feed (updated through the day) ----------
CURRENT = 'https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type={form}&company=&dateb=&owner=include&start=0&count=100&output=atom'
CURRENT_FORMS = ['D', 'S-1', 'F-1', '8-K', '425', 'SCHEDULE 13D']


def _utc(t):
    try:
        return iso(dt.datetime.fromisoformat((t or '').strip()))
    except ValueError:
        return None


def parse_current(raw):
    import xml.etree.ElementTree as ET
    ns = '{http://www.w3.org/2005/Atom}'
    out = []
    for e in ET.fromstring(raw).iter(ns + 'entry'):
        title = (e.findtext(ns + 'title') or '').strip()
        link = e.find(ns + 'link')
        href = link.get('href') if link is not None else ''
        m = re.match(r'^(.+?) - (.+?) \((\d{10})\) \((\w+)\)', title)
        if not m or not href:
            continue
        out.append(dict(form=m.group(1).strip(), name=m.group(2).strip(), cik=str(int(m.group(3))), role=m.group(4),
                        updated=_utc(e.findtext(ns + 'updated')), url=href))
    return out


def run_current():
    ua = os.environ.get('SEC_USER_AGENT', '').strip()
    if '@' not in ua:
        print('edgar-current: SEC_USER_AGENT not set - skipped')
        return 0, 0
    comps = load_companies()
    by_norm = {}
    for c in comps:
        for n in c['names']:
            by_norm.setdefault(norm(n), c['id'])
    events, cands = [], []
    for form in CURRENT_FORMS:
        raw = http_get(CURRENT.format(form=form.replace(' ', '+')), ua=ua, pause=2, tries=2)
        if not raw:
            print(f'edgar-current: {form} unavailable')
            continue
        rows = [r for r in parse_current(raw) if r['role'] in ('Filer', 'Subject')]
        for r in rows:
            cid = by_norm.get(norm(r['name']))
            kind = FORM_KIND.get(r['form'], 'filing')
            rec = dict(url=r['url'], title=f"{r['name']} filed SEC Form {r['form']}", source='SEC EDGAR', collector='edgar-current/1',
                       published=r['updated'], kind=kind, extra=dict(form=r['form'], cik=r['cik'], filer=r['name']))
            if cid:
                events.append(record(companies=[cid], **rec))
            elif r['form'] in ('D', 'S-1', 'F-1') and looks_relevant(r['name']):
                cands.append(record(**rec))
        print(f'edgar-current: {form} {len(rows)} filings')
    n1, n2 = save(events, EVENTS), save(cands, CANDS)
    print(f'edgar-current: +{n1} events, +{n2} candidates')
    return n1, n2
