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


def analyser_marked_afvigelse(
    marked_navn,
    priser,
    liga="",
    min_udbydere=3,
    min_afvigelse_pct=15.0,
):
    rensede = {}
    for udbyder, raw in (priser or {}).items():
        navn = str(udbyder or "").strip()
        o = _gyldigt_odds(raw)
        if navn and o is not None:
            rensede[navn] = round(o, 2)
    n = len(rensede)
    if n < max(3, int(min_udbydere)):
        return None

    graense = abs(float(min_afvigelse_pct))
    sorteret = sorted(rensede.items(), key=lambda x: x[1], reverse=True)
    top_navn, top_odds = sorteret[0]
    oevrige = [o for _, o in sorteret[1:]]
    median_oevrige = round(float(statistics.median(oevrige)), 2)
    afvigelse_pct = round(((top_odds / median_oevrige) - 1.0) * 100.0, 1)
    if afvigelse_pct < graense:
        return None

    return {
        "liga": str(liga or "").strip() or "Ukendt liga",
        "marked": str(marked_navn or "").strip() or "Ukendt marked",
        "n_udbydere": n,
        "udbyder": top_navn,
        "odds": top_odds,
        "median_oevrige": median_oevrige,
        "afvigelse_pct": afvigelse_pct,
        "impl_odds_pct": round(100.0 / top_odds, 1),
        "impl_median_pct": round(100.0 / median_oevrige, 1),
    }


def scan_odds_afvigelser(
    markeder,
    valgte_ligaer=None,
    min_udbydere=3,
    min_afvigelse_pct=15.0,
):
    filter_set = {
        str(x).strip().lower()
        for x in (valgte_ligaer or [])
        if str(x or "").strip()
    }
    fund = []
    for post in (markeder or []):
        if not isinstance(post, dict):
            continue
        liga = str(post.get("liga") or post.get("league") or "").strip()
        if filter_set and liga.lower() not in filter_set:
            continue
        res = analyser_marked_afvigelse(
            post.get("marked"),
            post.get("priser"),
            liga=liga,
            min_udbydere=min_udbydere,
            min_afvigelse_pct=min_afvigelse_pct,
        )
        if res is not None:
            fund.append(res)
    fund.sort(key=lambda x: x["afvigelse_pct"], reverse=True)
    return fund


def vis_afvigelse_boks(
    markeder,
    titel="Find odds over normalen",
    min_afvigelse_pct=15.0,
    key_prefix="afv",
):
    ligaer = sorted(
        {
            str(p.get("liga") or p.get("league") or "").strip()
            for p in (markeder or [])
            if isinstance(p, dict) and str(p.get("liga") or p.get("league") or "").strip()
        }
    )
    with st.expander(titel, expanded=False):
        valgte = []
        if ligaer:
            valgte = st.multiselect(
                "Ligaer (tom = alle ligaer)",
                options=ligaer,
                default=[],
                key=f"{key_prefix}_ligaer",
            )
        tryk = st.button("Find afvigelser", key=f"{key_prefix}_btn")
        state_key = f"{key_prefix}_fund"
        if tryk:
            st.session_state[state_key] = scan_odds_afvigelser(
                markeder,
                valgte_ligaer=valgte,
                min_afvigelse_pct=min_afvigelse_pct,
            )
        if state_key not in st.session_state:
            st.caption("Tryk pa Find afvigelser for at scanne alle valgte ligaer (mindst 3 odds).")
            return
        fund = st.session_state[state_key]
        if not fund:
            st.caption("Ingen odds over normalen med mindst 3 udbydere (n=0).")
            return
        st.caption(f"Fundne odds over normalen: n={len(fund)}")
        for f in fund:
            st.write(
                f"- [{f['liga']}] {f['marked']}: {_dk(f['odds'])} ({f['udbyder']}) "
                f"mod median {_dk(f['median_oevrige'])} "
                f"(+{_dk(f['afvigelse_pct'], 1)}%, n={f['n_udbydere']})"
            )
