"""Build data/field.json — the market-state ("field") layer.

Reads data/atlas.json (the built Atlas the site already uses) and derives, in the
Atlas's own 7-group taxonomy:
  - per-segment market state: capital share, median valuation, capital freshness,
    activity, and a composite temperature (0-100, normalized across segments);
  - overall state: concentration (HHI), hottest/coldest segment, funding momentum;
  - a time series of rounds per quarter;
  - per-company normalization: where each company sits within its segment, and a
    one-line context read.

Nothing is scraped here; it only re-expresses data already in atlas.json, so it stays
in sync with every rebuild. Run after build_data.py and before build_site.py.

Usage: python scripts/build_field.py
Definitions: docs/FIELD.md
"""
import json, math, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parents[1]


def minmax(d):
    vals = [v for v in d.values() if v is not None]
    if not vals:
        return {k: None for k in d}
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-12:
        return {k: (0.5 if v is not None else None) for k, v in d.items()}
    return {k: ((v - lo) / (hi - lo) if v is not None else None) for k, v in d.items()}


def ym_to_q(ym):
    try:
        y, m = ym.split("-")[:2]
        return f"{y}-Q{(int(m) - 1) // 3 + 1}"
    except Exception:
        return None


def months_since(ym, ref):
    try:
        y, m = [int(x) for x in ym.split("-")[:2]]
        return (ref.year - y) * 12 + (ref.month - m)
    except Exception:
        return None


def pctile(sorted_vals, v):
    n = len(sorted_vals)
    if n <= 1:
        return 50.0
    below = sum(1 for x in sorted_vals if x < v)
    return round(100.0 * below / (n - 1), 1)


def context_read(c, segrow, vpr, apr, recency):
    t = segrow.get("temperature") or 0
    heat = "hot" if t >= 66 else ("warm" if t >= 40 else "cool")
    parts = []
    if vpr is not None:
        tier = "top-decile" if vpr >= 90 else ("top-quartile" if vpr >= 75 else ("mid" if vpr >= 40 else "lower"))
        parts.append(f"{tier} valuation")
    if c.get("_act", 0) > 0 and apr is not None:
        parts.append(f"{int(apr)}th-pctile activity")
    if recency is not None:
        parts.append("fresh capital" if recency <= 12 else ("aging round" if recency <= 30 else "stale round"))
    pos = ", ".join(parts) if parts else "limited signal"
    return (f"{pos} in a {heat} segment ({segrow['label']}, "
            f"{round(segrow['val_share'] * 100)}% of tracked capital).")


def build():
    A = json.loads((ROOT / "data" / "atlas.json").read_text(encoding="utf-8"))
    comps = A["companies"]
    layer2group = {l["key"]: l["group"] for l in A["layers"]}
    glabel = {g["key"]: g["name"] for g in A["groups"]}
    gkeys = [g["key"] for g in A["groups"]]
    as_of = (A.get("meta") or {}).get("as_of")
    try:
        ref = datetime.date.fromisoformat(as_of)
    except Exception:
        ref = datetime.date.today()

    for c in comps:
        c["_g"] = c.get("group") or layer2group.get(c.get("layer"), "ecosystem")
        v = c.get("val_usd")
        c["_val"] = float(v) if isinstance(v, (int, float)) else None
        c["_act"] = float((c.get("activity") or {}).get("score") or 0)
        c["_rec"] = months_since(c.get("round_ym"), ref) if c.get("round_ym") else None

    total_val = sum(c["_val"] for c in comps if c["_val"]) or 1.0
    seg = {}
    for g in gkeys:
        cs = [c for c in comps if c["_g"] == g]
        vals = sorted(c["_val"] for c in cs if c["_val"])
        fresh = [c for c in cs if c["_rec"] is not None and c["_rec"] <= 12]
        seg[g] = {
            "label": glabel.get(g, g),
            "companies": len(cs),
            "priced": len(vals),
            "val_sum_usd": round(sum(vals), 0) if vals else 0,
            "val_share": round(sum(vals) / total_val, 4) if vals else 0.0,
            "val_median_usd": (vals[len(vals) // 2] if vals else None),
            "val_top_usd": (max(vals) if vals else None),
            "fresh12_share": round(len(fresh) / len(cs), 3) if cs else 0.0,
            "activity_mean": round(sum(c["_act"] for c in cs) / len(cs), 2) if cs else 0.0,
            "public_share": round(sum(1 for c in cs if c.get("stage") == "public" or c.get("status") == "p") / len(cs), 3) if cs else 0.0,
        }

    # temperature: capital level (only if >=3 priced) + funding freshness + activity, normalized across segments
    cap = minmax({g: (math.log10(seg[g]["val_median_usd"]) if (seg[g]["val_median_usd"] and seg[g]["priced"] >= 3) else None) for g in gkeys})
    fresh = minmax({g: seg[g]["fresh12_share"] for g in gkeys})
    act = minmax({g: seg[g]["activity_mean"] for g in gkeys})
    for g in gkeys:
        parts = [x for x in (cap[g], fresh[g], act[g]) if x is not None]
        seg[g]["temperature"] = round(100 * sum(parts) / len(parts), 1) if parts else None

    # funding velocity by quarter
    fq = {}
    for c in comps:
        q = ym_to_q(c.get("round_ym")) if c.get("round_ym") else None
        if q:
            fq[q] = fq.get(q, 0) + 1
    fq = {k: fq[k] for k in sorted(fq)[-16:]}
    qs = sorted(fq)
    mom = None
    if len(qs) >= 4:
        recent = sum(fq[q] for q in qs[-2:])
        prior = sum(fq[q] for q in qs[-4:-2]) or 1
        mom = round(recent / prior, 2)

    # per-company normalization
    seg_vals = {g: sorted(c["_val"] for c in comps if c["_g"] == g and c["_val"]) for g in gkeys}
    seg_acts = {g: sorted(c["_act"] for c in comps if c["_g"] == g) for g in gkeys}
    cout = {}
    for c in comps:
        g = c["_g"]
        vpr = pctile(seg_vals[g], c["_val"]) if c["_val"] else None
        apr = pctile(seg_acts[g], c["_act"]) if seg_acts[g] else None
        cout[c["id"]] = {
            "group": g,
            "val_pctile": vpr,
            "activity_pctile": (apr if c["_act"] > 0 else None),
            "recency_months": c["_rec"],
            "segment_temperature": seg[g]["temperature"],
            "context_read": context_read(c, seg[g], vpr, apr, c["_rec"]),
        }

    overall = {
        "as_of": as_of,
        "companies": len(comps),
        "priced_private": sum(1 for c in comps if c["_val"]),
        "private_val_sum_usd": round(total_val, 0),
        "concentration_hhi": round(sum(seg[g]["val_share"] ** 2 for g in gkeys), 4),
        "top_segment": max(gkeys, key=lambda g: seg[g]["val_share"]),
        "hottest_segment": max(gkeys, key=lambda g: (seg[g]["temperature"] or -1)),
        "coldest_segment": min(gkeys, key=lambda g: (seg[g]["temperature"] if seg[g]["temperature"] is not None else 999)),
        "capital_momentum_2q": mom,
    }

    # ---- fold in the external macro field (data/macro.json), if present ----
    macro = None
    mpath = ROOT / "data" / "macro.json"
    if mpath.exists():
        try:
            macro = json.loads(mpath.read_text(encoding="utf-8"))
        except Exception:
            macro = None
    if macro and macro.get("regime"):
        reg, srs = macro["regime"], macro.get("series", {})
        mom = overall["capital_momentum_2q"]
        trend = "accelerating" if (mom and mom > 1.1) else ("cooling" if (mom and mom < 0.9) else "steady")
        bits = []
        nq = srs.get("nasdaq", {})
        if nq.get("d3m_pct") is not None:
            bits.append(f"Nasdaq {nq['d3m_pct']:+.1f}%/3m")
        if srs.get("vix", {}).get("latest") is not None:
            bits.append(f"VIX {srs['vix']['latest']:.0f}")
        if srs.get("hy_oas", {}).get("latest") is not None:
            bits.append(f"HY spread {srs['hy_oas']['latest']:.2f}%")
        detail = (" — " + ", ".join(bits) + ".") if bits else "."
        overall["macro_conditions"] = reg.get("conditions")
        overall["macro_read"] = (f"Private funding is {trend} ({mom}×) into {reg.get('conditions')} "
                                 f"external conditions{detail}")

    field = {
        "schema": 1,
        "as_of": as_of,
        "overall": overall,
        "segments": seg,
        "timeseries": {"rounds_by_quarter": fq},
        "macro": macro,
        "companies": cout,
    }
    out = ROOT / "data" / "field.json"
    out.write_text(json.dumps(field, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"build_field: {overall['companies']} companies, {overall['priced_private']} priced "
          f"(${overall['private_val_sum_usd']/1e12:.2f}T), {len(seg)} segments -> data/field.json")


if __name__ == "__main__":
    build()
