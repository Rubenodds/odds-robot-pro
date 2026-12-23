import math
import statistics
import streamlit as st

_P = chr(46)

def _gyldigt_odds(raw):
    if isinstance(raw, dict):
        raw = raw.get("value", raw.get("displayValue"))
    if raw is None or raw == "":
        return None
    if isinstance(raw, str):
        raw = raw.strip().replace(",", _P)
    try:
        val = float(raw)
        return val if math.isfinite(val) and val > 1.0 else None
    except (TypeError, ValueError):
        return None

def _dk(val, dec=2):
    if val is None:
        return "-"
    return f"{val:.{dec}f}".replace(_P, ",")

def analyser_marked_afvigelse(marked_navn, priser, min_udbydere=3, min_afvigelse_pct=15.0):
    rensede = {}
    for udbyder, raw in (priser or {}).items():
        navn = str(udbyder or "").strip()
        o = _gyldigt_odds(raw)
        if navn and o is not None:
            rensede[navn] = round(o, 2)
    n = len(rensede)
    if n < max(3, int(min_udbydere)):
        return None
    sorteret = sorted(rensede.items(), key=lambda x: x[1], reverse=True)
    top_navn, top_odds = sorteret[0]
    oevrige = [o for _, o in sorteret[1:]]
    median_oevrige = round(float(statistics.median(oevrige)), 2)
    afvigelse_pct = round(((top_odds / median_oevrige) - 1.0) * 100.0, 1)
    if afvigelse_pct < float(min_afvigelse_pct):
        return None
    return {
        "marked": str(marked_navn or "").strip() or "Ukendt marked",
        "n_udbydere": n,
        "top_udbyder": top_navn,
        "top_odds": top_odds,
        "median_oevrige": median_oevrige,
        "afvigelse_pct": afvigelse_pct,
        "impl_top_pct": round(100.0 / top_odds, 1),
        "impl_median_pct": round(100.0 / median_oevrige, 1),
    }

def scan_odds_afvigelser(markeder, min_udbydere=3, min_afvigelse_pct=15.0):
    fund = []
    for post in (markeder or []):
        if not isinstance(post, dict):
            continue
        res = analyser_marked_afvigelse(
            post.get("marked"),
            post.get("priser"),
            min_udbydere=min_udbydere,
            min_afvigelse_pct=min_afvigelse_pct,
        )
        if res is not None:
            fund.append(res)
    fund.sort(key=lambda x: x["afvigelse_pct"], reverse=True)
    return fund

def vis_afvigelse_boks(markeder, titel="Odds-afvigelse (outlier-tjek)", min_afvigelse_pct=15.0):
    fund = scan_odds_afvigelser(markeder, min_afvigelse_pct=min_afvigelse_pct)
    with st.expander(f"{titel} (fund n={len(fund)})", expanded=False):
        if not fund:
            st.caption("Ingen markeder over afvigelsesgraensen med mindst 3 priser (n=0).")
            return
        for f in fund:
            st.write(
                f"- {f['marked']}: hoejeste {_dk(f['top_odds'])} ({f['top_udbyder']}) "
                f"mod median {_dk(f['median_oevrige'])} (+{_dk(f['afvigelse_pct'], 1)}%, n={f['n_udbydere']})"
            )
