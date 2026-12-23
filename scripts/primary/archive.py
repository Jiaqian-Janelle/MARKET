"""Raw archive for first-hand public data.

Storage tiers (decided 2026-12-23):
  Tier 1, keep the original bytes: data the publisher revises or may withdraw (Treasury curve corrections, FINRA
    updated files). Without the original we cannot know what the market knew at the time.
  Tier 2, keep url + sha256 only: documents the publisher keeps permanently at a stable address (SEC filings).
    Anyone can re-download and check the hash.
  Tier 3, trusted secondary source plus spot checks: prices (licensed vendor, checked against official closes in the
    private repo).


Every fetch from an official publisher is written as-is (gzip) under data/primary/raw/<source>/, and one line is
appended to data/primary/manifest.jsonl with: source, url, fetched time (UTC), HTTP status, byte count, sha256 of
the original bytes and the archive path. Parsed records always carry the sha256 of the file they came from, so any
number on the site can be traced back to the exact original and re-checked.

If the same URL is fetched again and the bytes differ, the new file is kept next to the old one and the manifest
marks it as a new version: publishers revise files (FINRA "Updated" files, Treasury corrections), and the
revisions are themselves information.
"""
import datetime as dt, gzip, hashlib, json, os, pathlib, sys, time, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
PD = ROOT / 'data' / 'primary'
RAW = PD / 'raw'
MANIFEST = PD / 'manifest.jsonl'
STATE_F = PD / 'state.json'
PD.mkdir(parents=True, exist_ok=True)
UA = os.environ.get('SEC_USER_AGENT', '').strip() or 'Repere Robotics hello@repererobotics.com'


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso(t=None):
    return (t or now()).strftime('%Y-%m-%dT%H:%M:%SZ')


def load_state():
    return json.loads(STATE_F.read_text()) if STATE_F.exists() else {}


def save_state(s):
    STATE_F.write_text(json.dumps(s, indent=1, sort_keys=True))


_last = {}


def _get(url, tries=4, min_gap=0.15):
    host = url.split('/')[2]
    wait = _last.get(host, 0) + min_gap - time.time()
    if wait > 0:
        time.sleep(wait)
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Encoding': 'identity'})
            with urllib.request.urlopen(req, timeout=60) as r:
                _last[host] = time.time()
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            _last[host] = time.time()
            if e.code == 404:
                return 404, None
            err = e
            time.sleep(min(10 * (i + 1), 60))
        except Exception as e:
            err = e
            time.sleep(5 * (i + 1))
    print(f'  ! fetch failed {url}: {err}', file=sys.stderr)
    return getattr(err, 'code', 0) or 0, None


def _known():
    k = {}
    if MANIFEST.exists():
        for line in MANIFEST.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                k.setdefault(r['url'], []).append(r)
    return k


KNOWN = _known()


def fetch(source, url, name, keep=True, published=None):
    """Fetch url, archive the bytes, log provenance. Returns (bytes or None, manifest record)."""
    status, body = _get(url)
    rec = dict(source=source, url=url, fetched=iso(), status=status, published=published)
    if body is None:
        rec.update(ok=False)
        _log(rec)
        return None, rec
    h = hashlib.sha256(body).hexdigest()
    prev = KNOWN.get(url, [])
    rec.update(ok=True, bytes=len(body), sha256=h, version=1 + len({p['sha256'] for p in prev if p.get('sha256')}) if prev and h not in {p.get('sha256') for p in prev} else (prev[-1].get('version', 1) if prev else 1),
               changed=bool(prev) and h not in {p.get('sha256') for p in prev})
    if keep:
        p = RAW / source / f'{name}.{h[:10]}.gz'
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(gzip.compress(body, mtime=0))
        rec['archive'] = str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)
    if not prev or rec['changed']:
        _log(rec)
    return body, rec


def _log(rec):
    KNOWN.setdefault(rec['url'], []).append(rec)
    with MANIFEST.open('a') as f:
        f.write(json.dumps(rec, separators=(',', ':')) + '\n')


def append_jsonl(path, rows, key):
    """Append rows whose key is not yet in the file. Returns the number added."""
    path = PD / path
    seen = set()
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                seen.add(json.loads(line)[key])
    new = []
    for r in rows:
        if r[key] not in seen:
            seen.add(r[key]); new.append(r)
    if new:
        with path.open('a') as f:
            for r in new:
                f.write(json.dumps(r, separators=(',', ':'), ensure_ascii=False) + '\n')
    return len(new)


def read_jsonl(path):
    path = PD / path
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []
