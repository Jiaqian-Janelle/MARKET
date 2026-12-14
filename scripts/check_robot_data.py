"""Gate for data/robot_data_public.json, the public subset of the private robot-data census.

Run by build_data.py and therefore by every validate and publish job. The build fails if the file holds
anything outside the public whitelist, a record without a source, or a malformed value. This is the
second line of defence. The first is tools/export_public.py on the maintainer's machine.
"""
import json, re, sys, pathlib

TOP = {'as_of', 'access', 'categories', 'records', 'note', 'models'}
MOD = {'released', 'model', 'org', 'data_types', 'source'}
REC = {'id', 'name', 'name_zh', 'category', 'region', 'hq', 'founded', 'website', 'one_line',
       'funding', 'hours', 'episodes', 'license', 'open_url', 'sources'}
SRC = {'title', 'url', 'date'}
# words that only appear in the private edition; their presence means private text leaked into a public field
LEAK = re.compile(r'\b(quality|rubric|extractab|evidence|our method|primitive|confidential|internal|L_?data|representation)\b', re.I)
URL = re.compile(r'^https://[^\s<>"]+$')


def check(d):
    err = []
    if not isinstance(d, dict):
        return ['top level must be an object']
    err += [f'unexpected top-level key: {k}' for k in set(d) - TOP]
    if d.get('access') and not URL.match(d['access']):
        err.append('access must be an https URL')
    cats = d.get('categories') or {}
    recs = d.get('records')
    if not isinstance(recs, list) or not recs:
        return err + ['records must be a non-empty list']
    seen = set()
    for i, r in enumerate(recs):
        tag = f"record {i} ({r.get('name', '?')})"
        err += [f'{tag}: field not allowed in public edition: {k}' for k in set(r) - REC]
        for k in ('id', 'name', 'category', 'region'):
            if not r.get(k):
                err.append(f'{tag}: missing {k}')
        if r.get('id') in seen:
            err.append(f'{tag}: duplicate id')
        seen.add(r.get('id'))
        if r.get('category') and r['category'] not in cats:
            err.append(f'{tag}: unknown category {r["category"]}')
        for k in ('hours', 'episodes', 'founded'):
            v = r.get(k)
            if v is not None and (not isinstance(v, (int, float)) or v < 0):
                err.append(f'{tag}: {k} must be a non-negative number')
        for k in ('website', 'open_url'):
            if r.get(k) and not URL.match(r[k]):
                err.append(f'{tag}: {k} must be an https URL')
        src = r.get('sources') or []
        if not src:
            err.append(f'{tag}: no source')
        for s in src:
            err += [f'{tag}: source field not allowed: {k}' for k in set(s) - SRC]
            if not URL.match(s.get('url', '')):
                err.append(f'{tag}: bad source url')
        if (r.get('hours') or r.get('episodes') or r.get('funding')) and not src:
            err.append(f'{tag}: figures without a source')
        for k in ('name', 'one_line', 'funding', 'license', 'hq'):
            v = str(r.get(k) or '')
            if ';' in v:
                err.append(f'{tag}: semicolon in {k}')
            if k in ('one_line', 'funding') and LEAK.search(v):
                err.append(f'{tag}: private-edition wording in {k}: "{LEAK.search(v).group(0)}"')
            if len(v) > 220:
                err.append(f'{tag}: {k} longer than 220 characters')
    for i, m in enumerate(d.get('models') or []):
        tag = f"model {i} ({m.get('model', '?')})"
        err += [f'{tag}: field not allowed: {k}' for k in set(m) - MOD]
        if not m.get('model') or not isinstance(m.get('data_types'), list):
            err.append(f'{tag}: needs model and data_types')
        if not URL.match((m.get('source') or {}).get('url', '')):
            err.append(f'{tag}: bad source url')
    return err


if __name__ == '__main__':
    p = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent / 'data' / 'robot_data_public.json')
    if not p.exists():
        print('no public robot data file, nothing to check')
        sys.exit(0)
    e = check(json.loads(p.read_text()))
    print('\n'.join(e) if e else f'{p.name}: OK')
    sys.exit(1 if e else 0)
