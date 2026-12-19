"""News collector: robotics RSS feeds + the GDELT news index (free, no key).

  RSS   -> items naming a tracked company become events; funding/M&A/IPO items naming no tracked company
           become candidates (possible new companies).
  GDELT -> one query per tracked company over the last 2 days (queries in collect_config.json), plus one
           discovery query for robotics funding news.
"""
import datetime as dt, email.utils, html, json, os, re, sys, time, urllib.parse
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(__file__))
from common import (CONF, EVENTS, CANDS, http_get, load_companies, match_companies, classify, looks_relevant,
                    record, save, iso, load_state, save_state, now_utc)

NAME_RSS, NAME_GDELT, NAME_GNEWS = 'rss/1', 'gdelt/1', 'gnews/1'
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


def _regex_items(raw):
    # last resort for feeds that no XML parser accepts: pull <item> blocks out with regular expressions
    s = raw.decode('utf-8', 'replace') if isinstance(raw, bytes) else raw
    out = []

    def field(block, tag):
        m = re.search(rf'<{tag}[^>]*>(.*?)</{tag}>', block, re.S | re.I)
        if not m:
            return ''
        v = re.sub(r'^\s*<!\[CDATA\[(.*?)\]\]>\s*$', r'\1', m.group(1), flags=re.S)
        v = re.sub(r'<[^>]+>', ' ', v)
        return html.unescape(re.sub(r'\s+', ' ', v)).strip()
    for b in re.findall(r'<item\b.*?</item>', s, re.S | re.I):
        out.append(dict(title=field(b, 'title'), url=field(b, 'link'), date=field(b, 'pubDate'), summary=field(b, 'description')[:600]))
    for b in re.findall(r'<entry\b.*?</entry>', s, re.S | re.I):  # Atom feeds
        link = re.search(r'<link\b[^>]*href=["\']([^"\']+)', b, re.I)
        out.append(dict(title=field(b, 'title'), url=html.unescape(link.group(1)) if link else field(b, 'link'),
                        date=field(b, 'updated') or field(b, 'published'), summary=(field(b, 'summary') or field(b, 'content'))[:600]))
    return [i for i in out if i['title'] and i['url']]


def _discover_feed(page, base):
    s = page.decode('utf-8', 'replace')
    for tag in re.findall(r'<link\b[^>]*>', s, re.I):
        if re.search(r'rel=["\']?alternate', tag, re.I) and re.search(r'type=["\']?application/(rss|atom)\+xml', tag, re.I):
            m = re.search(r'href=["\']([^"\']+)', tag, re.I)
            if m:
                url = urllib.parse.urljoin(base, html.unescape(m.group(1)))
                if url.rstrip('/') != base.rstrip('/'):
                    return url
    return None


def _snippet(raw, e):
    # show what the source sent around the parse error, so a format change can be diagnosed from the run log
    s = raw.decode('utf-8', 'replace') if isinstance(raw, bytes) else raw
    head = re.sub(r'\s+', ' ', s[:120])
    try:
        line, col = e.position
        at = s.splitlines()[line - 1][max(0, col - 60):col + 60]
    except Exception:
        at = ''
    return f'{len(s)} chars, starts {head!r}, near error {at!r}'


def parse_feed(raw):
    items = []
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        try:
            root = ET.fromstring(_lenient(raw))
        except ET.ParseError:
            items = _regex_items(raw)
            if not items:
                raise
            return items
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
        if re.match(rb'\s*(<!--.*?-->\s*)*<!doctype html|\s*<html', raw[:2000], re.I | re.S):
            # the feed URL now serves a web page: follow the page's own <link rel="alternate"> feed if it has one
            feed = _discover_feed(raw, f['url'])
            print(f"rss: {f['name']} {f['url']} returned a web page; feed link on it: {feed or 'none'}")
            raw = http_get(feed) if feed else None
            if not raw:
                continue
        try:
            items = parse_feed(raw)
        except ET.ParseError as e:
            print(f"rss: {f['name']} parse error {e}; {_snippet(raw, e)}")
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


GD = dict(fails=0, start=None, off=False, blocked=False)
GD_BUDGET_S, GD_MAX_FAILS = 15 * 60, 4   # stop GDELT after 15 minutes or 4 failures in a row


def gdelt(query, timespan='2d', n=50):
    if GD['start'] is None:
        GD['start'] = time.time()
    if GD['off'] or time.time() - GD['start'] > GD_BUDGET_S:
        if not GD['off']:
            print('gdelt: time budget used up, stopping for today')
            # intermittent 429s keep resetting the failure count, so GDELT can burn its budget on a few
            # companies; treat an unfinished pass as blocked so Google News covers the rest
            GD['blocked'] = True
        GD['off'] = True
        return []
    # GDELT rejects quoted phrases of 4 characters or fewer ("The specified phrase is too short"), e.g. "XDOF";
    # a single short word means the same unquoted
    query = re.sub(r'"([A-Za-z0-9]{3,4})"', r'\1', query)
    # it also rejects bare two-letter words ("keyword that was too short"), e.g. "Decart" AI: spell AI out, leaving
    # quoted phrases such as "physical AI" alone
    query = re.sub(r'"[^"]*"|\bAI\b', lambda m: m.group(0) if m.group(0)[0] == '"' else '"artificial intelligence"', query)
    qs = urllib.parse.urlencode(dict(query=query, mode='ArtList', format='json', maxrecords=n, timespan=timespan, sort='DateDesc'))
    raw = http_get(GDELT + qs, timeout=20, tries=2)
    time.sleep(5.5)  # GDELT asks for at most one request every 5 seconds
    if not raw:
        GD['fails'] += 1
        if GD['fails'] >= GD_MAX_FAILS:
            print('gdelt: unreachable or rate-limited, stopping for today')
            GD['off'] = True
            GD['blocked'] = True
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


GNEWS = 'https://news.google.com/rss/search?'
GNEWS_TOPICS = ['robotics startup raises', 'humanoid robot funding', 'physical AI startup funding',
                'AI chip startup raises', 'autonomous driving startup funding', 'robotics acquisition',
                'robotics IPO', 'robotics startup shuts down']


GN = dict(fails=0, start=None, off=False)
GN_BUDGET_S, GN_MAX_FAILS = 8 * 60, 3   # stop Google News after 8 minutes or 3 failures in a row


def _gnews(q):
    if GN['start'] is None:
        GN['start'] = time.time()
    if GN['off'] or time.time() - GN['start'] > GN_BUDGET_S:
        GN['off'] = True
        return []
    raw = http_get(GNEWS + urllib.parse.urlencode(dict(q=q + ' when:2d', hl='en-US', gl='US', ceid='US:en')), timeout=15, tries=1)
    time.sleep(1.5)
    if not raw:
        GN['fails'] += 1
        if GN['fails'] >= GN_MAX_FAILS:
            print('gnews: unreachable or rate-limited, stopping for today')
            GN['off'] = True
        return []
    GN['fails'] = 0
    try:
        return parse_feed(raw)
    except ET.ParseError:
        return []


def run_gnews(comps, batch=10):
    """Fallback news source when GDELT rate-limits the runner: Google News RSS, company names OR'd in batches."""
    ev, cand, n = [], [], 0
    groups = [[c for c in comps if c.get('ctx')], [c for c in comps if not c.get('ctx')]]
    ctx = ' (robot OR robotics OR humanoid OR "physical AI" OR autonomous)'
    queries = []
    for g, suffix in zip(groups, (ctx, '')):
        for i in range(0, len(g), batch):
            queries.append('(' + ' OR '.join(f'"{c["base"]}"' for c in g[i:i + batch]) + ')' + suffix)
    deals, per_key = ('funding', 'ma', 'ipo', 'shutdown'), {}
    ctx_words = CONF['context_words']
    for q in queries + GNEWS_TOPICS:
        for it in _gnews(q):
            title = re.sub(r'\s+-\s+[^-]+$', '', it['title'])  # Google appends " - Publisher"
            n += 1
            # Google News is general news, so keep only deal headlines that are clearly in scope
            # (a bare name match pulled in e.g. "RJ Harvey" for Harvey and "Blue Origin" for Origin)
            if not (looks_relevant(title) or any(w in title.lower() for w in ctx_words)):
                continue
            hits = match_companies(title, comps)
            r = record(url=it['url'], title=title, source='Google News', collector=NAME_GNEWS,
                       published=to_iso(it['date']), companies=hits)
            if r['kind'] not in deals:
                continue
            key = (tuple(hits), r['kind'])
            per_key[key] = per_key.get(key, 0) + 1
            if per_key[key] > 3:  # one deal is syndicated by dozens of outlets: keep three reports
                continue
            (ev if hits else cand).append(r)
    print(f'gnews: {len(queries) + len(GNEWS_TOPICS)} queries, {n} items, {len(ev)} matched, {len(cand)} candidates')
    return ev, cand


def run(use_gdelt=True):
    comps = load_companies()
    ev, cand = run_rss(comps)
    if use_gdelt:
        e2, c2 = run_gdelt(comps)
        ev += e2
        cand += c2
        if GD['blocked']:  # GDELT blocked or rate-limited the runner today: fall back to Google News
            try:
                e3, c3 = run_gnews(comps)
                ev += e3
                cand += c3
            except Exception as e:
                print(f'gnews: FAILED {e!r}')
    n1, n2 = save(ev, EVENTS), save(cand, CANDS)
    st = load_state()
    st['news_last_run'] = iso(now_utc())
    save_state(st)
    print(f'news: +{n1} events, +{n2} candidates')
    return n1, n2


if __name__ == '__main__':
    run(use_gdelt='--no-gdelt' not in sys.argv)
