"""Daily run: collect, then rebuild data/atlas.json and the site. Used by .github/workflows/daily.yml."""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import edgar, news, macro, holdings
from common import ROOT, load_state, save_state, now_utc

if __name__ == '__main__':
    for name, fn in (('edgar', edgar.run), ('news', news.run), ('macro', macro.run), ('holdings', holdings.run)):
        try:
            fn()
        except Exception as e:  # one collector failing must not stop the others
            print(f'{name}: FAILED {e!r}')
    st = load_state()
    st['last_run'] = now_utc().strftime('%Y-%m-%d')
    save_state(st)
    for s in ('build_data.py', 'build_field.py', 'record_history.py', 'build_realops.py', 'build_site.py'):
        subprocess.run([sys.executable, str(ROOT / 'scripts' / s)], check=True)
