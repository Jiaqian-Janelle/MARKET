# Exchange history database

A growing time-series record of the market state behind the Exchange, appended once per
day by `scripts/record_history.py` (run in the daily CI job, after `build_field.py`).
This is the reference ledger: how the field and the macro backdrop evolve over time.

## Files

| File | What it is |
|---|---|
| `ledger.jsonl` | **Canonical** store. Append-only, one JSON object per day. Git-friendly. |
| `exchange.db` | A **SQLite** database rebuilt from the ledger each run — SQL-queryable and downloadable. |
| `summary.json` | Compact aligned series (dates + per-metric arrays) for the frontend. |

Idempotent per day: re-running on the same date replaces that day's row, so there is at
most one snapshot per `as_of`.

## SQLite schema

`snapshots` — one row per day:
`as_of, ts, pai_index, concentration_hhi, capital_momentum_2q, priced_private,
private_val_usd, companies, hottest_segment, ust10y, ust2y, fedfunds, vix, hy_oas,
nasdaq, conditions, risk_index`

`segment_snapshots` — one row per day × segment:
`as_of, segment, temp, share, median_val_usd, activity, priced, companies, fresh12_share`

## Query examples

```sql
-- PAI index and macro regime over time
SELECT as_of, pai_index, vix, conditions, risk_index FROM snapshots ORDER BY as_of;

-- how a segment's temperature evolved
SELECT as_of, temp, share FROM segment_snapshots WHERE segment='models' ORDER BY as_of;

-- days the field ran into tightening conditions
SELECT as_of, pai_index FROM snapshots WHERE conditions='tightening';
```

```python
import sqlite3, pandas as pd
df = pd.read_sql("SELECT * FROM snapshots ORDER BY as_of", sqlite3.connect("exchange.db"))
```

## Fields

- **pai_index** — capital-share-weighted mean of segment temperatures (the board's PAI index).
- **temp** — segment field temperature (0–100): capital level, funding freshness and activity, normalized across segments.
- **conditions / risk_index** — the external financial-conditions regime (from FRED macro).
- Valuations are in USD; `share` is the segment's % of tracked private value.

Metrics are re-expressed from `data/field.json`; nothing new is scraped here. Check figures against the underlying company filings before relying on them.
