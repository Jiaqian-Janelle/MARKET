"""Build the site.

  index.html            repo / GitHub Pages version (loads assets/ and data/atlas.json)
  dist/atlas_single.html single-file version with data inlined (for sharing as one page)

Usage: python scripts/build_site.py
"""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = ROOT / 'site'
body = (S / 'body.html').read_text().replace('<!--LEARN-->', (S / 'learn.html').read_text())
css = (S / 'styles.css').read_text()
js = (S / 'app.js').read_text()
data = json.loads((ROOT / 'data' / 'atlas.json').read_text())
_field_path = ROOT / 'data' / 'field.json'
field = json.loads(_field_path.read_text()) if _field_path.exists() else None
D3 = ('<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.8.5/d3.min.js"></script>'
      '<script src="https://cdn.jsdelivr.net/npm/d3-sankey@0.12.3/dist/d3-sankey.min.js"></script>')
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap">')
TITLE = '<title>Physical AI Atlas</title>'
DESC = '<meta name="description" content="Open map of robotics and physical-AI companies, the investors who fund them and the companies that acquire them.">'

# 1) repo version
(ROOT / 'assets').mkdir(exist_ok=True)
(ROOT / 'assets' / 'styles.css').write_text(css)
(ROOT / 'assets' / 'app.js').write_text(js)
page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
{TITLE}{DESC}
<meta property="og:title" content="Physical AI Atlas"><meta property="og:description" content="Who builds, funds and buys physical AI: an open, sourced network of robotics companies and investors.">
{FONTS}<link rel="stylesheet" href="assets/styles.css">
<script src="assets/config.js"></script>
</head><body>
{body}
{D3}
<script src="assets/app.js"></script>
</body></html>'''
(ROOT / 'index.html').write_text(page)
cfg = ROOT / 'assets' / 'config.js'
if not cfg.exists():
    cfg.write_text('''// Deployment settings. Leave analytics null to record nothing.
// analytics examples:
//   { provider: 'plausible' }  (also add the Plausible script tag to index.html)
//   { provider: 'umami' }      (also add the Umami script tag)
//   { provider: 'endpoint', url: 'https://your-collector.example/events' }
window.ATLAS_CONFIG = {
  repo: 'https://github.com/Jiaqian-Janelle/MARKET',
  waitlistUrl: '',      // e.g. a Tally / Typeform / Google Form link for the Pro waitlist
  analytics: null
};
''')

# 2) single-file version (artifact): no html/head/body wrapper
(ROOT / 'dist').mkdir(exist_ok=True)
single = f'''{TITLE}
<meta name="claude:viewport-fit-sides" content="cover">
{FONTS}
<style>{css}</style>
{body}
<script>window.ATLAS_CONFIG={{repo:'https://github.com/Jiaqian-Janelle/MARKET',waitlistUrl:'',analytics:null}};
window.ATLAS_DATA={json.dumps(data, ensure_ascii=False).replace("</", "<\\/")};
{('window.ATLAS_FIELD=' + json.dumps(field, ensure_ascii=False).replace("</", "<\\/") + ';') if field else ''}</script>
{D3}
<script>{js}</script>'''
(ROOT / 'dist' / 'atlas_single.html').write_text(single)
print('built', len(page), len(single))
