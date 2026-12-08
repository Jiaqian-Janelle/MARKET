"""News collector: robotics RSS feeds + the GDELT news index (free, no key).

  RSS   -> items naming a tracked company become events; funding/M&A/IPO items naming no tracked company
           become candidates (possible new companies).
  GDELT -> one query per tracked company over the last 2 days (queries in collect_config.json), plus one
           discovery query for robotics funding news.
"""
import datetime as dt, email.utils, json, os, re, sys, time, urllib.parse
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(__file__))
from common import (CONF, EVENTS, CANDS, http_get, load_companies, match_companies, classify, looks_relevant,
                    record, save, iso, load_state, save_state, now_utc)

NAME_RSS, NAME_GDELT = 'rss/1', 'gdelt/1'
GDELT = 'https://api.gdeltproject.org/api/v2/doc/doc?'
DISCOVERY_Q = '("humanoid" OR "robotics startup" OR "robot startup" OR "physical AI" OR "embodied AI") (raises OR funding OR "Series A" OR "Series B" OR "seed round" OR acquires)'


def _t(el, *names):
    for n in names:
        x = el.find(n)
        if x is not None:
            return (x.text or x.get('href') or '').strip()
    return ''


def _lenient(raw):
    # some feeds (e.g. Robotics 24/7) ship bare '&' and control characters; repair them before giving up
    s = raw.decode('utf-8', 'replace') if isinstance(raw, bytes) else raw
    s = re.sub(r'&(?!(?:[a-zA-Z][a-zA-Z0-9]{1,31}|#[0-9]{1,7}|#x[0-9a-fA-F]{1,6});)', '&amp;', s)
    s = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', s)
    return s.encode('utf-8')


def parse_feed(raw):
    items = []
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        root = ET.fromstring(_lenient(raw))
    atom = '{http://www.w3.org/2005/Atom}'
    for it in root.iter('item'):
        items.append(dict(title=_t(it, 'title'), url=_t(it, 'link'), date=_t(it, 'pubDate'), summary=_t(it, 'description')))
    for it in root.iter(atom + 'entry'):
        items.append(dict(title=_t(it, atom + 'title'), url=_t(it, atom + 'link'), date=_t(it, atom + 'updated', atom + 'published'),
                          summary=_t(it, atom + 'summary', atom + 'content')))
    return items


def to_iso(s):
    if not s:
        return None
    try:
        return iso(email.utils.parsedate_to_datetime(s))
    except Exception:
        pass
    for f in ('%Y-%m-%dT%H:%M:%S%z', '%Y-%m-%dT%H:%M:%SZ', '%Y%m%dT%H%M%SZ'):
        try:
            t = dt.datetime.strptime(s.replace('Z', '+0000') if f.endswith('%z') else s, f)
            return iso(t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc))
        except Exception:
            continue
    return None


def run_rss(comps):
    ev, cand = [], []
    for f in CONF['rss']:
        raw = http_get(f['url'])
        if not raw:
            print(f"rss: {f['name']} unavailable")
            continue
        try:
            items = parse_feed(raw)
        except ET.ParseError as e:
            print(f"rss: {f['name']} parse error {e}")
            continue
        for it in items:
            if not it['url'] or not it['title']:
                continue
            text = it['title'] + ' ' + it['summary']
            hits = match_companies(it['title'], comps) or match_companies(text, comps)
            r = record(url=it['url'], title=it['title'], source=f['name'], collector=NAME_RSS,
                       published=to_iso(it['date']), companies=hits, summary=it['summary'])
            if hits:
                ev.append(r)
            elif r['kind'] in ('funding', 'ma', 'ipo', 'shutdown') and (f.get('topical') or looks_relevant(it['title'])):
                cand.append(r)
        print(f"rss: {f['name']} {len(items)} items")
    return ev, cand


GD = dict(fails=0, start=None, off=False)
GD_BUDGET_S, GD_MAX_FAILS = 15 * 60, 4   # stop GDELT after 15 minutes or 4 failures in a row


def gdelt(query, timespan='2d', n=50):
    if GD['start'] is None:
        GD['start'] = time.time()
    if GD['off'] or time.time() - GD['start'] > GD_BUDGET_S:
        if not GD['off']:
            print('gdelt: time budget used up, stopping for today')
        GD['off'] = True
        return []
    qs = urllib.parse.urlencode(dict(query=query, mode='ArtList', format='json', maxrecords=n, timespan=timespan, sort='DateDesc'))
    raw = http_get(GDELT + qs, timeout=20, tries=2)
    time.sleep(5.5)  # GDELT asks for at most one request every 5 seconds
    if not raw:
        GD['fails'] += 1
        if GD['fails'] >= GD_MAX_FAILS:
            print('gdelt: unreachable or rate-limited, stopping for today')
            GD['off'] = True
        return []
    GD['fails'] = 0
    try:
        return json.loads(raw).get('articles', [])
    except json.JSONDecodeError:  # GDELT answers query errors in plain text
        print(f'gdelt: query rejected: {query[:60]} -> {raw[:120]!r}')
        return []


def run_gdelt(comps):
    ev, cand = [], []
    for c in comps:
        arts = gdelt(c['q'])
        for a in arts:
            hits = set(match_companies(a.get('title', ''), comps)) | {c['id']}
            ev.append(record(url=a['url'], title=a.get('title', ''), source=a.get('domain', 'GDELT'), collector=NAME_GDELT,
                             published=to_iso(a.get('seendate')), companies=sorted(hits),
                             extra=dict(lang=a.get('language', ''), country=a.get('sourcecountry', ''))))
        if arts:
            print(f"gdelt: {c['base']} {len(arts)}")
    for a in gdelt(DISCOVERY_Q, timespan='1d', n=100):
        title = a.get('title', '')
        hits = match_companies(title, comps)
        r = record(url=a['url'], title=title, source=a.get('domain', 'GDELT'), collector=NAME_GDELT,
                   published=to_iso(a.get('seendate')), companies=hits, extra=dict(lang=a.get('language', '')))
        (ev if hits else cand).append(r)
    return ev, cand


def run(use_gdelt=True):
    comps = load_companies()
    ev, cand = run_rss(comps)
    if use_gdelt:
        e2, c2 = run_gdelt(comps)
        ev += e2
        cand += c2
    n1, n2 = save(ev, EVENTS), save(cand, CANDS)
    st = load_state()
    st['news_last_run'] = iso(now_utc())
    save_state(st)
    print(f'news: +{n1} events, +{n2} candidates')
    return n1, n2


if __name__ == '__main__':
    run(use_gdelt='--no-gdelt' not in sys.argv)
