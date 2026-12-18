"""Record a snapshot of the exchange's market state into the history database.

Each run reads data/field.json (segments + overall + macro) and appends one dated
snapshot to a growing time-series ledger, so the platform accumulates a real history of
how the field and the macro backdrop evolve — the reference record behind the Exchange.

Three artifacts, all under data/history/:
  ledger.jsonl   canonical, append-only, one JSON object per day (git-friendly)
  exchange.db    a SQLite database rebuilt from the ledger (SQL-queryable, downloadable)
  summary.json   compact aligned series for the frontend (dates + per-metric arrays)

Idempotent per day: re-running on the same date replaces that day's row rather than
duplicating it. Standard library only. Run after build_field.py.
"""
import json, sqlite3, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
HIST = ROOT / "data" / "history"
LEDGER = HIST / "ledger.jsonl"
DB = HIST / "exchange.db"
SUMMARY = HIST / "summary.json"

SEG_KEYS = ["materials", "energy", "semis", "compute", "models", "generative", "machines", "ecosystem"]


def snapshot():
    field = json.loads((ROOT / "data" / "field.json").read_text(encoding="utf-8"))
    o = field["overall"]
    segs = field["segments"]
    # capital-weighted mean temperature (the PAI index on the board)
    num = sum((s.get("temperature") or 0) * (s.get("val_share") or 0) for s in segs.values())
    den = sum((s.get("val_share") or 0) for s in segs.values()) or 1
    pai = round(num / den, 2)
    m = (field.get("macro") or {}).get("series", {})
    reg = (field.get("macro") or {}).get("regime", {})
    snap = {
        "as_of": field.get("as_of"),
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "pai_index": pai,
        "concentration_hhi": o.get("concentration_hhi"),
        "capital_momentum_2q": o.get("capital_momentum_2q"),
        "priced_private": o.get("priced_private"),
        "private_val_usd": o.get("private_val_sum_usd"),
        "companies": o.get("companies"),
        "hottest_segment": o.get("hottest_segment"),
        "macro": {
            "ust10y": (m.get("ust10y") or {}).get("latest"),
            "ust2y": (m.get("ust2y") or {}).get("latest"),
            "fedfunds": (m.get("fedfunds") or {}).get("latest"),
            "vix": (m.get("vix") or {}).get("latest"),
            "hy_oas": (m.get("hy_oas") or {}).get("latest"),
            "nasdaq": (m.get("nasdaq") or {}).get("latest"),
            "conditions": reg.get("conditions"),
            "risk_index": reg.get("risk_index"),
        },
        "segments": {g: {
            "temp": s.get("temperature"),
            "share": round((s.get("val_share") or 0) * 100, 2),
            "median_val_usd": s.get("val_median_usd"),
            "activity": s.get("activity_mean"),
            "priced": s.get("priced"),
            "companies": s.get("companies"),
            "fresh12_share": s.get("fresh12_share"),
        } for g, s in segs.items()},
    }
    return snap


def load_ledger():
    rows = []
    if LEDGER.exists():
        for line in LEDGER.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    return rows


def write_ledger(rows):
    rows.sort(key=lambda r: r.get("as_of") or "")
    LEDGER.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def build_db(rows):
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    c = con.cursor()
    c.execute("""CREATE TABLE snapshots(as_of TEXT PRIMARY KEY, ts TEXT, pai_index REAL,
        concentration_hhi REAL, capital_momentum_2q REAL, priced_private INT, private_val_usd REAL,
        companies INT, hottest_segment TEXT, ust10y REAL, ust2y REAL, fedfunds REAL, vix REAL,
        hy_oas REAL, nasdaq REAL, conditions TEXT, risk_index REAL)""")
    c.execute("""CREATE TABLE segment_snapshots(as_of TEXT, segment TEXT, temp REAL, share REAL,
        median_val_usd REAL, activity REAL, priced INT, companies INT, fresh12_share REAL,
        PRIMARY KEY(as_of, segment))""")
    for r in rows:
        mm = r.get("macro", {})
        c.execute("INSERT OR REPLACE INTO snapshots VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            r.get("as_of"), r.get("ts"), r.get("pai_index"), r.get("concentration_hhi"),
            r.get("capital_momentum_2q"), r.get("priced_private"), r.get("private_val_usd"),
            r.get("companies"), r.get("hottest_segment"), mm.get("ust10y"), mm.get("ust2y"),
            mm.get("fedfunds"), mm.get("vix"), mm.get("hy_oas"), mm.get("nasdaq"),
            mm.get("conditions"), mm.get("risk_index")))
        for g, s in r.get("segments", {}).items():
            c.execute("INSERT OR REPLACE INTO segment_snapshots VALUES(?,?,?,?,?,?,?,?,?)", (
                r.get("as_of"), g, s.get("temp"), s.get("share"), s.get("median_val_usd"),
                s.get("activity"), s.get("priced"), s.get("companies"), s.get("fresh12_share")))
    con.commit()
    con.close()


def build_summary(rows):
    dates = [r.get("as_of") for r in rows]
    out = {"dates": dates, "pai_index": [r.get("pai_index") for r in rows],
           "concentration_hhi": [r.get("concentration_hhi") for r in rows],
           "capital_momentum_2q": [r.get("capital_momentum_2q") for r in rows],
           "macro": {k: [r.get("macro", {}).get(k) for r in rows] for k in
                     ("ust10y", "vix", "hy_oas", "nasdaq", "risk_index")},
           "conditions": [r.get("macro", {}).get("conditions") for r in rows],
           "segments": {g: {"temp": [r.get("segments", {}).get(g, {}).get("temp") for r in rows],
                            "share": [r.get("segments", {}).get(g, {}).get("share") for r in rows]}
                        for g in SEG_KEYS}}
    SUMMARY.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main():
    HIST.mkdir(parents=True, exist_ok=True)
    snap = snapshot()
    rows = [r for r in load_ledger() if r.get("as_of") != snap["as_of"]]  # replace same-day
    rows.append(snap)
    write_ledger(rows)
    build_db(rows)
    build_summary(rows)
    print(f"record_history: {len(rows)} snapshots in ledger · latest {snap['as_of']} "
          f"PAI {snap['pai_index']} · conditions {snap['macro']['conditions']}")


if __name__ == "__main__":
    main()
