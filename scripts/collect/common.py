"""Shared helpers for the daily collectors.

Storage (all JSON, all in git; git history is the time-travel log):
  data/events/YYYY-MM.jsonl     one collected item per line (news, filings), append-only, de-duplicated by id
  data/candidates/YYYY-MM.jsonl items that look relevant but match no tracked company (possible new companies)
  data/collect_state.json       cursors and the date of the last run

Every record carries its provenance: source, url, published time, fetched time, collector name and version,
and reviewed=false until a person checks it.
"""
import datetime as dt, hashlib, json, pathlib, re, time, urllib.request, urllib.error

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / 'data'
CONF = json.loads((DATA / 'source' / 'collect_config.json').read_text())
EVENTS = DATA / 'events'
CANDS = DATA / 'candidates'
STATE_F = DATA / 'collect_state.json'
UA_DEFAULT = 'PhysicalAIAtlas-collector/1.0 (+https://github.com/Jiaqian-Janelle/MARKET)'


def now_utc():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso(t):
    return t.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def http_get(url, ua=UA_DEFAULT, timeout=30, tries=3, pause=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': ua, 'Accept-Encoding': 'identity'})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            last = e
            if e.code in (403, 429) or e.code >= 500:
                # rate limits and gateway errors on shared runner IPs clear after a while: honour Retry-After, else back off longer
                try:
                    wait = int(e.headers.get('Retry-After') or 0)
                except (TypeError, ValueError):
                    wait = 0
                if i < tries - 1:
                    time.sleep(min(max(wait, 20 * (i + 1)), 120))
                continue
        except Exception as e:  # network errors: retry
            last = e
        if i < tries - 1:
            time.sleep(pause * (i + 1))
    print(f'  ! giving up on {url}: {last}')
    return False  # network failure (None means 404 / no file)


# ---------- companies and name matching ----------
SUFFIX = re.compile(r'\b(inc|incorporated|corp|corporation|co|company|llc|l\.l\.c|ltd|limited|plc|sa|ag|gmbh|holdings?|group)\b\.?', re.I)


def norm(s):
    s = re.sub(r'\(.*?\)', ' ', s or '')
    s = SUFFIX.sub(' ', s.lower())
    s = re.sub(r'[^a-z0-9一-鿿]+', ' ', s)
    return ' '.join(s.split())


def load_companies():
    atlas = json.loads((DATA / 'atlas.json').read_text())
    out = []
    for c in atlas['companies']:
        cfg = CONF['companies'].get(c['id'], {})
        base = re.sub(r'\s*\(.*?\)\s*', ' ', c['name']).strip()
        names = [base] + cfg.get('alias', [])
        names = list(dict.fromkeys(n for n in names if n))
        out.append(dict(id=c['id'], name=c['name'], base=base, us=c.get('us'), status=c.get('status'),
                        names=names, q=cfg.get('q') or f'"{base}"', ctx=cfg.get('ctx', False)))
    return out


def _pat(name):
    # short names (<=4 chars, e.g. "1X", "ABB") are matched case-sensitively
    flags = 0 if len(name) <= 4 else re.I
    if re.search(r'[一-鿿]', name):
        return re.compile(re.escape(name))
    return re.compile(r'(?<![A-Za-z0-9])' + re.escape(name) + r'(?![A-Za-z0-9])', flags)


_PATS = {}


def match_companies(text, companies):
    """Tracked companies named in a headline or summary."""
    low = (text or '').lower()
    has_ctx = any(w in low for w in CONF['context_words'])
    hits = []
    for c in companies:
        pats = _PATS.setdefault(c['id'], [_pat(n) for n in c['names']])
        if any(p.search(text or '') for p in pats) and (has_ctx or not c['ctx']):
            hits.append(c['id'])
    return hits


def classify(text):
    low = ' ' + (text or '').lower() + ' '
    for kind, key in (('shutdown', 'shutdown_words'), ('funding', 'funding_words'), ('ma', 'ma_words'), ('ipo', 'ipo_words')):
        if any(re.search(r'(?<![a-z])' + re.escape(w) + r'(?![a-z])', low) for w in CONF.get(key, [])):
            return kind
    return 'news'


def looks_relevant(text):
    low = (text or '').lower()
    return any(w in low for w in CONF['discovery_words'])


# ---------- storage ----------
def make_id(url, extra=''):
    u = re.sub(r'[?#].*$', '', url or '').rstrip('/').lower()
    return hashlib.sha1((u + extra).encode()).hexdigest()[:16]


def _read_jsonl(folder):
    rows = {}
    if folder.exists():
        for f in sorted(folder.glob('*.jsonl')):
            for line in f.read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    rows[r['id']] = r
    return rows


def save(records, folder):
    """Add records to the month files; an existing id only gains new company links. Returns # new."""
    folder.mkdir(parents=True, exist_ok=True)
    have = _read_jsonl(folder)
    new = 0
    for r in records:
        if r['id'] in have:
            old = have[r['id']]
            merged = sorted(set(old.get('companies', [])) | set(r.get('companies', [])))
            if merged != old.get('companies', []):
                old['companies'] = merged
        else:
            have[r['id']] = r
            new += 1
    by_month = {}
    for r in have.values():
        by_month.setdefault((r.get('published') or r['fetched'])[:7], []).append(r)
    for m, rows in by_month.items():
        rows.sort(key=lambda r: (r.get('published') or r['fetched'], r['id']))
        (folder / f'{m}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False, sort_keys=True) + '\n' for r in rows))
    return new


def load_events():
    return list(_read_jsonl(EVENTS).values())


def load_state():
    return json.loads(STATE_F.read_text()) if STATE_F.exists() else {}


def save_state(s):
    STATE_F.write_text(json.dumps(s, indent=1, sort_keys=True) + '\n')


def record(*, url, title, source, collector, published=None, companies=(), kind=None, summary='', extra=None, id_extra=''):
    r = dict(id=make_id(url, id_extra), url=url, title=(title or '').strip()[:300], source=source,
             published=published, fetched=iso(now_utc()), collector=collector,
             companies=sorted(set(companies)), kind=kind or classify(title),
             reviewed=False)
    if summary:
        r['summary'] = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', summary)).strip()[:400]
    if extra:
        r.update(extra)
    return r
