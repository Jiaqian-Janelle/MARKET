# Robot market cards: research brief (run on the Mac, public data only)

Goal: one sourced card per robot company on the market today, grouped by segment, ranked by market share, with
listed companies and startups kept apart, plus a deep dive on core products and technology. The result is PUBLIC on
the Physical AI Atlas, so use only public sources and never copy anything from the private repos.

Work in a clone of the public repo: `git clone https://github.com/Jiaqian-Janelle/MARKET ~/MARKET` (or `git pull` if
it exists). Write only `data/source/robot_market.json` and files under `research/robot_market/`. Today is 2026-12-23.

Token budget about 1.5 to 2.5 million. Subagents on Sonnet (model "sonnet"), at most 4 at a time, one segment and one
of listed or startup per subagent, each writing its own part file research/robot_market/part_<segment>_<listed|startup>.json.
The main session merges, checks and validates. Save every ~5 companies. Commit and push after each segment.

## Segments
- humanoid: humanoids, wheeled two-arm robots, dexterous hands (hands as their own product type).
- industrial_arm: industrial arms and collaborative robots.
- mobile: warehouse AMR and AGV, delivery robots, quadrupeds.
- service: surgical robots, floor cleaning and robot vacuums, hospitality and other service robots.
Aim for the top 15 to 25 companies per segment by share or size, worldwide, United States and China first, plus the
startups that matter (largest funding or shipments). About 100 to 140 companies in total.

## Market share
There is no single robot market, so share is per segment and each segment states its basis:
units shipped (humanoids, vacuums), revenue (arms, surgical), installed base (surgical), or orders.
Use the most recent public estimate from an analyst or official body (IFR, Interact Analysis, GGII, TrendForce,
Omdia, IDC, Counterpoint, company filings) and cite it. If no share is published for a company, leave share null and
give revenue or shipments instead. Never compute a share from guesses. Company claims carry "(company claim)".

## Record (one per company, all keys present, null or [] when unknown)
```json
{"name": "", "segment": "humanoid", "listed": true, "ticker": "NASDAQ:XXXX or HKEX:0000", "hq": "City, Country",
 "country": "US", "founded": 2016, "stage": "listed | late | growth | early",
 "share": {"value": 0.12, "unit": "share of 2025 units", "year": 2025, "source": {"title": "", "url": "", "date": "YYYY-MM-DD"}},
 "revenue": {"value": null, "currency": "USD", "year": null, "scope": "robotics segment only", "source": null},
 "shipments": {"value": null, "unit": "units", "year": null, "source": null},
 "valuation": {"value": null, "date": null, "source": null},
 "funding_total": {"value": null, "date": null, "source": null},
 "one_line": "",
 "products": [{"name": "", "type": "humanoid | wheeled two-arm | hand | arm | cobot | AMR | quadruped | delivery | surgical | vacuum | service",
   "launched": "YYYY", "status": "shipping | pilot | announced", "price_usd": null, "price_source": null,
   "specs": {"height_m": null, "weight_kg": null, "dof": null, "hand_dof": null, "payload_kg": null, "reach_m": null,
             "speed_mps": null, "battery_h": null}, "url": ""}],
 "technology": {"actuators": "", "hands": "", "perception": "", "compute": "", "software": "", "ai_model": "",
                "in_house": "which key parts they make themselves", "note": ""},
 "customers": [{"name": "", "what": "", "source": {}}],
 "manufacturing": {"capacity": null, "sites": [], "source": null},
 "recent": [{"date": "YYYY-MM-DD", "event": "", "url": ""}],
 "strengths": "", "risks": "",
 "sources": [{"title": "", "url": "", "date": "YYYY-MM-DD"}],
 "verify": "A (filing or company release) | B (reputable press or analyst) | S (secondary only)"}
```
Top level: `{"as_of": "2026-12-23", "segments": [{"key", "name", "share_basis", "share_year", "share_source", "note"}], "companies": [...]}`

Rules: every number has a dated source. Plain English, short sentences, NO semicolons anywhere. No people's names
except a founder or CEO when it is the company's public fact. strengths and risks are one or two sentences each, from
the sources, not opinion.

## Finish
1. `python3 research/robot_market/validate.py` must pass with 0 errors (fix and rerun).
2. Commit "data: robot market cards <date>" and push to main.
3. Short reply in Chinese: companies per segment (listed vs startup), the share source used per segment, 3 to 5 key
   findings with URLs, what is still missing, tokens used.
