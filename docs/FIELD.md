# Field layer — `data/field.json`

The **field** is the market-state context every company sits in. `scripts/build_field.py`
derives it from `data/atlas.json` (so it stays in sync with every rebuild) in the Atlas's
own 7-group taxonomy, and the site renders it as the **Market state** panel on the
Analysis view plus a one-line read in each company drawer.

It only re-expresses data already in `atlas.json`; nothing is scraped here. It is a
*relative, current-snapshot* reading — not a forecast.

## Pipeline

`build_data.py` → **`build_field.py`** → `build_site.py` (wired in `run_all.py` and
`run_hourly.py`). `build_site.py` inlines `field.json` into `dist/atlas_single.html`;
the hosted page fetches `data/field.json` alongside `data/atlas.json`.

## Segment metrics (per group)

- **companies / priced** — count in the segment; count with a `val_usd`.
- **val_sum_usd / val_share** — summed private valuations; share of the all-segment total.
- **val_median_usd / val_top_usd** — median and max private valuation.
- **fresh12_share** — share of the segment with a round in the last 12 months.
- **activity_mean** — mean `activity.score`.
- **public_share** — share public / listed.
- **temperature (0–100)** — mean of up to three sub-scores, each min–max normalized
  **across segments**: capital level (`log10(median valuation)`, counted only when the
  segment has ≥3 priced companies), funding freshness (`fresh12_share`), and activity.
  A relative cross-sectional reading, not an absolute or predictive score.

## Overall

- **private_val_sum_usd** — Σ of all `val_usd`.
- **concentration_hhi** — Herfindahl of `val_share` across the 7 segments.
- **top / hottest / coldest_segment** — by capital share and by temperature.
- **capital_momentum_2q** — rounds in the last 2 quarters ÷ the prior 2 quarters.

## Per company

- **val_pctile / activity_pctile** — percentile within the company's own segment
  (activity reported only when `activity.score > 0`; a 0 is missing coverage, not low activity).
- **recency_months** — months since the last round.
- **segment_temperature** — the temperature of the company's segment.
- **context_read** — a one-line rule-based summary (valuation tier × activity × round age
  × segment heat and capital share).

## Not here yet (v2)

No external macro — interest rates, public-market multiples, sentiment / volatility.
The field here is the private market's **internal** state; the external macro field plugs
in as additional sub-scores and a context denominator.
