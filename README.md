# Physical AI Atlas

**Who builds, funds and buys physical AI.** An open, sourced network of robotics and physical-AI companies, the investors who fund them and the companies that acquire them, from magnets and reducers to chips, data, robot foundation models, humanoids and industrial robots.

- **90 core companies** in 18 layers and 5 groups, each re-checked against its sources (Dec 2026)
- **251 investors and funders**, **377 relationships** (funding, lead rounds, acquisitions, spin-outs, ownership, partnerships)
- **223 linked sources**; every company shows its source-check level (V / S / C / B)
- Full dataset (201 companies): `python3 scripts/build_data.py --full`

Live site: https://jiaqian-janelle.github.io/MARKET/

## What is inside

| Group | Layers |
|---|---|
| Infrastructure | Compute & silicon · Data collection & labeling · Data & MLOps tooling · Simulation & world models · Evaluation, safety & certification |
| Hardware supply chain (global) | Materials · Motion components · Sensing · Hands & end effectors · Contract manufacturing |
| Intelligence & software | Robot foundation models · Middleware, robot OS & RaaS |
| Robots | Industrial arms & cobots · Humanoids & general-purpose robots · Vertical-application robots |
| Ecosystem | Big-tech programs · Crypto & decentralised robotics · Research institutes & public programs |

Views: interactive network, market map by layer and stage, company and investor tables, investor profiles with co-investors, forecast slots.

## Run it locally

No build server and no GPU needed.

```bash
git clone https://github.com/Jiaqian-Janelle/MARKET.git
cd MARKET
python3 -m http.server 8000   # open http://localhost:8000
```

## Update the data

1. Edit `data/source/data_live.json` (existing entries) or `data/source/additions.py` (new companies, taxonomy, investor notes).
2. Rebuild: `python3 scripts/build_data.py && python3 scripts/build_site.py`
3. Open a pull request. CI checks that the data builds and every company has a valid layer.

See [CONTRIBUTING.md](CONTRIBUTING.md) and the data schema in [docs/SCHEMA.md](docs/SCHEMA.md).

## Daily updates

`.github/workflows/daily.yml` runs every day (and on demand from the Actions tab):

1. `scripts/collect/edgar.py` reads the SEC EDGAR daily form index and keeps filings by tracked companies (Form D private raises, S-1/F-1, 8-K, 10-Q, merger filings). Form D filers whose names look like robotics go to `data/candidates/`. Needs the repository secret `SEC_USER_AGENT` (a name plus a contact email, as SEC requires); without it this step is skipped.
2. `scripts/collect/news.py` reads robotics RSS feeds and the GDELT news index (one query per company, set in `data/source/collect_config.json`).
3. Items are stored as JSON lines in `data/events/YYYY-MM.jsonl` (or `data/candidates/`), each with source, URL, publication time, collection time, collector version, linked companies and `reviewed: false`. Files are append-only and de-duplicated by URL, so the git history is a dated record of what was known when.
4. `scripts/build_data.py` attaches recent items to each company and builds the "Latest" feed; `scripts/build_site.py` rebuilds the pages; the job commits the result.

Share prices for listed companies (and listed parents) are embedded from TradingView (`data/source/tickers.json`); no price data is stored in the repository.

Run locally: `SEC_USER_AGENT="Your Name you@example.com" python3 scripts/collect/run_all.py`.

## Forecasts

`data/forecasts.json` (optional) fills the Forecasts view: next funding round, segment heat, M&A and exit odds, investor–company match. The schema is in [docs/SCHEMA.md](docs/SCHEMA.md); `data/forecasts.example.json` shows the format.

## Privacy

Analytics is off by default. If a deployment turns it on in `assets/config.js`, it runs only after the visitor allows it, and records anonymous events only (views, filters, which companies and investors are opened, Pro interest). No names, emails or cross-site identifiers. Watchlists stay in the visitor's browser.

## Licence

Code: MIT ([LICENSE](LICENSE)). Data: CC BY 4.0 ([DATA_LICENSE.md](DATA_LICENSE.md)); please credit "Physical AI Atlas" and keep source links. Not investment advice.
