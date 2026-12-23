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

def _beregn_vaerdi_og_risiko(top_odds, afvigelse_pct, n_udbydere):
    stjerner = max(1, min(5, int(afvigelse_pct // 10)))
    if top_odds < 1.80:
        risiko = 1
    elif top_odds < 2.50:
        risiko = 2
    elif top_odds < 4.00:
        risiko = 3
    elif top_odds < 6.50:
        risiko = 4
    else:
        risiko = 5
    if n_udbydere <= 3 and risiko < 5:
        risiko += 1
    return stjerner, risiko

def _byg_forklaring(marked_navn, top_odds, median_oevrige, afvigelse_pct, n_udbydere):
    impl_top = round(100.0 / top_odds, 1)
    impl_med = round(100.0 / median_oevrige, 1)
    kant_pct = round(impl_med - impl_top, 1)

    for_spil = (
        f"Ligger +{_dk(afvigelse_pct, 1)}% over medianen ({_dk(median_oevrige)}) "
        f"hos {n_udbydere} udbydere; svarer til {_dk(kant_pct, 1)} procentpoint "
        f"lavere impl. krav ({_dk(impl_top, 1)}% mod {_dk(impl_med, 1)}%)."
    )

    advarsler = []
    lavt_navn = str(marked_navn or "").lower()
    if "player_" in lavt_navn:
        advarsler.append(
            "spillermarked (tjek om blokerede skud og manglende startplads afregnes ens)"
        )
    if n_udbydere <= 3:
        advarsler.append(f"lille stikproeve (kun n={n_udbydere} udbydere)")
    if afvigelse_pct >= 50.0:
        advarsler.append("ekstremt spring (kan vaere fejlprisning eller forskellig regel)")
    if top_odds >= 4.00:
        advarsler.append(f"hoejt odds ({_dk(top_odds)}) giver lav enkelt-traefchance")
    if not advarsler:
        advarsler.append("tjek altid startopstilling og om oddset stadig er aabent")

    imod_spil = "Pas pa: " + "; ".join(advarsler) + "."
    return for_spil, imod_spil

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

    navn_ud = str(marked_navn or "").strip() or "Ukendt marked"
    stjerner, risiko = _beregn_vaerdi_og_risiko(top_odds, afvigelse_pct, n)
    for_spil, imod_spil = _byg_forklaring(
        navn_ud,
        top_odds,
        median_oevrige,
        afvigelse_pct,
        n,
    )

    return {
        "liga": str(liga or "").strip() or "Ukendt liga",
        "marked": navn_ud,
        "n_udbydere": n,
        "udbyder": top_navn,
        "odds": top_odds,
        "median_oevrige": median_oevrige,
        "afvigelse_pct": afvigelse_pct,
        "impl_odds_pct": round(100.0 / top_odds, 1),
        "impl_median_pct": round(100.0 / median_oevrige, 1),
        "stjerner": stjerner,
        "risiko": risiko,
        "for_spil": for_spil,
        "imod_spil": imod_spil,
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
            stjerner_txt = "⭐" * int(f["stjerner"])
            flammer_txt = "🔥" * int(f["risiko"])
            st.markdown(
                f"**[{f['liga']}] {f['marked']}**  \n"
                f"Odds: **{_dk(f['odds'])}** ({f['udbyder']}) mod median **{_dk(f['median_oevrige'])}** "
                f"(+{_dk(f['afvigelse_pct'], 1)}%, n={f['n_udbydere']}) | {stjerner_txt} | {flammer_txt}"
            )
            st.caption(f"Derfor god: {f['for_spil']} {f['imod_spil']}")
