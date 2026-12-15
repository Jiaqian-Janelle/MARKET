"""Hourly run: SEC latest-filings feed and RSS feeds (no GDELT), then rebuild. Used by .github/workflows/hourly.yml."""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import edgar, news
from common import ROOT, load_state, save_state, now_utc, iso

if __name__ == '__main__':
    for name, fn in (('edgar-current', edgar.run_current), ('rss', lambda: news.run(use_gdelt=False))):
        try:
            fn()
        except Exception as e:
            print(f'{name}: FAILED {e!r}')
    st = load_state()
    st['last_run'] = now_utc().strftime('%Y-%m-%d')
    st['last_refresh'] = iso(now_utc())
    save_state(st)
    for s in ('build_data.py', 'build_field.py', 'build_site.py'):
        subprocess.run([sys.executable, str(ROOT / 'scripts' / s)], check=True)
