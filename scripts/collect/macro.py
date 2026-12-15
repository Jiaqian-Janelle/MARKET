"""Collect the external macro field into data/macro.json.

Pulls a handful of market-state series from FRED's keyless CSV endpoint
(fredgraph.csv) — rates, volatility, credit spreads, equity level — and derives a
financial-conditions regime. This is the *external* field the private Atlas sits in.

No API key. Standard library only. Safe to fail: if too few series come back, the
existing data/macro.json is left untouched so a transient outage never wipes it or
breaks the build. GitHub-hosted runners have open internet; this is meant to run in CI.

Run order: part of run_all.py / run_hourly.py, before build_field.py.
"""
import json, csv, io, datetime, urllib.request, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "macro.json"
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={id}&cosd={cosd}"

# key, FRED id, label, unit, kind ('level' = report absolute + point change; 'index' = percent change)
SERIES = [
    ("ust10y", "DGS10", "10Y Treasury", "%", "level"),
    ("ust2y", "DGS2", "2Y Treasury", "%", "level"),
    ("fedfunds", "DFF", "Fed funds", "%", "level"),
    ("vix", "VIXCLS", "VIX", "", "level"),
    ("hy_oas", "BAMLH0A0HYM2", "HY credit spread", "%", "level"),
    ("nasdaq", "NASDAQCOM", "Nasdaq", "", "index"),
]


def fetch_series(fred_id):
    cosd = (datetime.date.today() - datetime.timedelta(days=420)).isoformat()
    url = FRED.format(id=fred_id, cosd=cosd)
    req = urllib.request.Request(url, headers={"User-Agent": "PhysicalAIAtlas/1.0 (+github actions)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode("utf-8", "replace")
    rows = []
    for row in csv.reader(io.StringIO(text)):
        if len(row) < 2 or row[0] in ("DATE", "observation_date"):
            continue
        d, v = row[0].strip(), row[1].strip()
        if v in (".", "", "NA"):
            continue
        try:
            rows.append((datetime.date.fromisoformat(d), float(v)))
        except ValueError:
            continue
    rows.sort()
    return rows


def value_near(rows, target):
    """value at the last observation on or before target date."""
    best = None
    for d, v in rows:
        if d <= target:
            best = v
        else:
            break
    return best


def classify(key, latest, d3):
    if key == "nasdaq":
        return "falling" if d3 < -3 else ("rising" if d3 > 3 else "flat")
    if key == "vix":
        lvl = "low" if latest < 15 else ("elevated" if latest >= 20 else "normal")
        return lvl + ("+" if d3 > 2 else ("-" if d3 < -2 else ""))
    if key == "hy_oas":
        return "widening" if d3 > 0.2 else ("compressing" if d3 < -0.2 else "stable")
    return "up" if d3 > 0.1 else ("down" if d3 < -0.1 else "stable")


def build():
    out_series, got = {}, 0
    for key, fid, label, unit, kind in SERIES:
        try:
            rows = fetch_series(fid)
            if len(rows) < 2:
                raise ValueError("no rows")
            last_d, last_v = rows[-1]
            v3 = value_near(rows, last_d - datetime.timedelta(days=90))
            v6 = value_near(rows, last_d - datetime.timedelta(days=180))
            ent = {"id": fid, "label": label, "unit": unit, "kind": kind,
                   "latest": round(last_v, 2), "date": last_d.isoformat()}
            if kind == "index":
                ent["d3m_pct"] = round((last_v / v3 - 1) * 100, 1) if v3 else None
                ent["d6m_pct"] = round((last_v / v6 - 1) * 100, 1) if v6 else None
                d3 = ent["d3m_pct"] or 0
            else:
                ent["d3m"] = round(last_v - v3, 2) if v3 is not None else None
                ent["d6m"] = round(last_v - v6, 2) if v6 is not None else None
                d3 = ent["d3m"] or 0
            ent["dir"] = classify(key, last_v, d3)
            out_series[key] = ent
            got += 1
        except Exception as e:
            print(f"macro: {fid} failed: {e!r}")
    if got < 4:
        print(f"macro: only {got} series; leaving existing macro.json untouched")
        return None
    regime = derive_regime(out_series)
    macro = {"as_of": datetime.date.today().isoformat(), "source": "FRED (keyless CSV)",
             "series": out_series, "regime": regime}
    OUT.write_text(json.dumps(macro, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"macro: {got} series -> data/macro.json · conditions {regime['conditions']} (risk {regime['risk_index']})")
    return macro


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def derive_regime(s):
    def d3(k):
        e = s.get(k, {})
        return (e.get("d3m") if "d3m" in e else e.get("d3m_pct")) or 0
    vix = s.get("vix", {}).get("latest")
    hy = s.get("hy_oas", {}).get("latest")
    ust10 = s.get("ust10y", {}).get("latest")
    nq = d3("nasdaq")
    # tightening tally (higher = tighter / more risk-off)
    tally = 0
    tally += 1 if d3("ust10y") > 0.1 else 0
    tally += 1 if d3("fedfunds") > 0.1 else 0
    tally += 1 if d3("hy_oas") > 0.2 else 0
    tally += 1 if d3("vix") > 2 else 0
    tally += 1 if nq < -3 else 0
    tally -= 1 if d3("fedfunds") < -0.1 else 0
    tally -= 1 if nq > 3 else 0
    conditions = "tightening" if tally >= 2 else ("easing" if tally <= -1 else "neutral")
    # risk-on index 0..100 (higher = risk-on)
    comps = []
    if vix is not None:
        comps.append(_clamp((40 - vix) / 28, 0, 1))
    if hy is not None:
        comps.append(_clamp((5.5 - hy) / 3.0, 0, 1))
    comps.append(_clamp((nq + 10) / 20, 0, 1))
    if ust10 is not None:
        comps.append(_clamp((5.5 - ust10) / 2.5, 0, 1))
    risk = round(100 * sum(comps) / len(comps)) if comps else None
    return {
        "rates": s.get("ust10y", {}).get("dir"),
        "policy": s.get("fedfunds", {}).get("dir"),
        "volatility": s.get("vix", {}).get("dir"),
        "credit": s.get("hy_oas", {}).get("dir"),
        "equity": s.get("nasdaq", {}).get("dir"),
        "slope_10y_2y": (round(ust10 - s["ust2y"]["latest"], 2) if ust10 is not None and "ust2y" in s else None),
        "conditions": conditions,
        "risk_index": risk,
    }


def run():
    build()


if __name__ == "__main__":
    build()
