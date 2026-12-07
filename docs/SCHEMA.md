# Data schema (data/atlas.json)

Stable IDs: companies `c-<slug>`, investors `i-<slug>`, corporate owners `k-<slug>`. These IDs are the keys the API will use.

| Key | Content |
|---|---|
| `meta` | title, as_of, counts |
| `groups` | `{key, name}` × 5 |
| `layers` | `{key, name, desc, group, count, us, stages, top_investors}` |
| `companies` | `{id, name, layer, group, hq, us, round, valuation, investors_raw, desc, status, status_label, website, stage, stage_label, profile, sources, tags}` |
| `investors` | `{id, name, kind (fund / angel / public), deals, leads, note, note_src}` |
| `corporates` | `{id, name}` |
| `edges` | `{s, t, type, talks, note}`; type ∈ invest, lead, acquired, spinout, parent, stake, partner; `s` is the investor or parent, `t` the company |
| `sources` | `[title, url]` |

# Forecasts (data/forecasts.json, optional)

```json
{
  "meta": {"model": "forecast-model-v0", "generated": "2026-12-06"},
  "next_round":   [{"company": "c-...", "p_raise_12m": 0.0, "expected_size_usd": 0, "likely_leads": ["i-..."]}],
  "segment_heat": [{"layer": "brain", "quarter": "2027Q1", "funding_usd": 0, "new_companies": 0}],
  "exit":         [{"company": "c-...", "p_acquired": 0.0, "p_ipo": 0.0, "p_shutdown": 0.0, "likely_acquirers": ["c-..."]}],
  "match":        [{"company": "c-...", "investor": "i-...", "score": 0.0, "reason": "..."}]
}
```

# Analytics events (only when enabled and consented)

`view {view}` · `view_company {id, layer}` · `view_investor {id}` · `view_corporate {id}` · `filter_group {group, on}` · `filter_region {region}` · `search_hit {id}` · `watch_add {id}` · `watch_remove {id}` · `pro_interest {id}` · `pro_waitlist_click` · `crypto_lens {on}` · `consent_granted`.
