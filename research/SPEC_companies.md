# Research spec: Physical AI Atlas expansion (as of 7 December 2026)

You are adding companies to an open market database of "intelligent agents and machines": materials, energy and power, semiconductors, compute infrastructure, AI models and agents, autonomous machines (robots, humanoids, autonomous driving, defence autonomy and drones). Regions: United States (us), China (cn), Europe and UK (eu), Japan, Korea and Taiwan (jkt), Israel (il), Middle East (me), other (Canada, Singapore, India, Australia and the rest).

## Rules
- Today is 7 December 2026. Use web search and open the pages you cite. Prefer primary sources (company releases, exchange filings, SEC) and reputable outlets (Reuters, Bloomberg, FT, TechCrunch, The Information, Caixin, 36Kr, The Robot Report, Crunchbase News, Dealroom).
- Every fact must come from a page you opened. If you could not confirm a figure, leave it out or mark the record's verify level accordingly. Never invent figures, dates, investors or founders.
- Do NOT include companies listed in research/inputs/existing_companies.txt (already in the database). Companies in research/inputs/existing_companies.txt but not in existing_core.txt may be included if they qualify: re-check them.
- Pick the leading companies of each assigned industry: market leaders (listed or private), the largest or most-funded startups, 2025–2026 unicorns and notable 2025–2026 rounds. Aim for the count given in your task. Quality over quantity.
- Text style: English, short factual sentences. NO semicolons anywhere (use a full stop or " · " instead). No marketing language.
- Work efficiently: one or two searches per company is usually enough. Do not read the same page twice.

## Output
Write a JSON array to the output path given in your task. One object per company:

```json
{
  "name": "Company name (中文名 in parentheses for Chinese companies)",
  "industry": "<one taxonomy key from the list below>",
  "region": "us" | "cn" | "eu" | "jkt" | "il" | "me" | "other",
  "hq": "City, State/Country",
  "founded": 2021,
  "listed": false,
  "ticker": "NASDAQ:XXXX or HKEX:1234 or SSE:688xxx or SZSE:00xxxx (listed only, else null)",
  "stage": "seed" | "early" | "late" | "pipeline" | "public" | "acq" | "big" | "undisc",
  "status": "c" (closed round) | "t" (round in talks) | "u" (unverified) | "x" (acquired) | "p" (public) | "b" (big-tech program),
  "round": "Latest round or event, e.g. '$300M Series C · Oct 2026 (Lead Fund lead)'",
  "round_date": "YYYY-MM or null",
  "valuation": "e.g. '$4.5B post (Oct 2026)' or 'Public' or '—'",
  "valuation_usd": 4500000000 or null,
  "leads": ["Lead investor names of the latest round"],
  "investors": ["Notable investors across rounds, max 12"],
  "desc": "One or two sentences: what it builds and for whom, with one concrete traction fact if known.",
  "website": "domain.com",
  "founders": [
    {"name": "Full name", "role": "CEO", "background": ["academia" | "bigtech" | "startup" | "repeat_founder" | "industry" | "military" | "finance" | "government" | "other"],
     "prior": ["Previous employers or ventures, most relevant first, max 4"], "education": ["Degree, school"], "note": "One fact, e.g. 'Former Tesla Autopilot lead'"}
  ],
  "sources": [["Outlet — headline (YYYY-MM-DD)", "https://..."]],
  "verify": "V" (primary source or two independent sources) | "S" (one secondary source) | "C" (company statement only) | "B" (listing basics only)
}
```
Founders: include for private companies (up to 3 founders). For listed or big companies, give the current CEO only with background, or leave founders empty.

## Taxonomy industry keys
materials: rare_earth_magnets, battery_minerals, copper_conductors, semi_materials, structural_materials
energy: generation, grid_equipment, storage_batteries, dc_power
semis: equipment_eda, foundry_packaging, memory, logic_accel, power_sensing_semis
compute: datacenters, networking_optics, servers_cooling, cloud_gpu
models: frontier_labs, open_models, world_models_sim, agents, physical_ai_tooling
machines: components, robot_models, industrial_cobots, humanoids, mobile_logistics, autonomous_driving, defense_autonomy, deployment_raas

When finished, reply with: the output path, the number of companies, and any companies you dropped because you could not verify them.
