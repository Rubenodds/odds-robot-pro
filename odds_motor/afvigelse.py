import math

_P = chr(46)


def gyldigt_odds(raw):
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


def dk_tal(val, dec=2):
    if val is None:
        return "-"
    return f"{val:.{dec}f}".replace(_P, ",")


def beregn_fair_odds_gruppe(udfald_odds):
    gyldige = {
        str(k): o
        for k, v in (udfald_odds or {}).items()
        if (o := gyldigt_odds(v)) is not None
    }
    if len(gyldige) < 2:
        return None
    ra_impl = {k: 1.0 / v for k, v in gyldige.items()}
    total = sum(ra_impl.values())
    if total <= 0.0:
        return None
    return {
        "fair_odds": {k: round(total / p, 2) for k, p in ra_impl.items()},
        "margin_pct": round((total - 1.0) * 100.0, 2),
    }


def beregn_reel_vaerdi(top_odds, fair_odds, naest_hoejeste, kamp_odds=None):
    top = gyldigt_odds(top_odds)
    fair = gyldigt_odds(fair_odds)
    nr2 = gyldigt_odds(naest_hoejeste)
    if top is None or fair is None or nr2 is None:
        return None
    ref = gyldigt_odds(kamp_odds)
    if ref is not None and top < round(ref * 0.5, 4):
        return None
    ev_pct = round(((top / fair) - 1.0) * 100.0, 1)
    spring_nr2_pct = round(((top / nr2) - 1.0) * 100.0, 1)
    return {
        "reel_ev_pct": ev_pct,
        "fair_odds": round(fair, 2),
        "spring_nr2_pct": spring_nr2_pct,
        "er_reel_vaerdi": ev_pct > 0.0 and spring_nr2_pct > 0.0,
    }


def anbefal_indsats(
    top_odds,
    fair_odds,
    n_afgjorte=0,
    bankroll_kr=2500.0,
    standard_kr=100.0,
    min_spil_foer_justering=30,
    kelly_broek=0.25,
    min_kr=25.0,
    maks_kr=200.0,
    kamp_odds=None,
):
    odds = gyldigt_odds(top_odds)
    fair = gyldigt_odds(fair_odds)
    if odds is None or fair is None:
        return None
    ref = gyldigt_odds(kamp_odds)
    if ref is not None and odds < round(ref * 0.5, 4):
        return None
    ev_pct = round(((odds / fair) - 1.0) * 100.0, 1)
    n_spil = int(n_afgjorte)
    if n_spil < int(min_spil_foer_justering):
        return {
            "indsats_kr": round(float(standard_kr), 2),
            "ev_pct": ev_pct,
            "handling": "behold_standard",
            "grund": f"For faa afgjorte spil (n={n_spil} < {int(min_spil_foer_justering)}).",
        }
    fuld_kelly = ((odds * (1.0 / fair)) - 1.0) / (odds - 1.0)
    if fuld_kelly <= 0.0:
        return {
            "indsats_kr": 0.0,
            "ev_pct": ev_pct,
            "handling": "spring_over",
            "grund": f"Ingen reel vaerdi over fair odds (EV {dk_tal(ev_pct, 1)}%).",
        }
    afrundet = round((float(bankroll_kr) * fuld_kelly * float(kelly_broek)) / 25.0) * 25.0
    styret_kr = max(float(min_kr), min(float(maks_kr), afrundet))
    if styret_kr > float(standard_kr):
        handling = "oeg"
    elif styret_kr < float(standard_kr):
        handling = "minimer"
    else:
        handling = "behold_standard"
    return {
        "indsats_kr": round(styret_kr, 2),
        "ev_pct": ev_pct,
        "handling": handling,
        "grund": f"Kvart-Kelly ved EV {dk_tal(ev_pct, 1)}% og odds {dk_tal(odds)} (n={n_spil}).",
    }
    import statistics
import streamlit as st
from odds_motor.reel_vaerdi import (
    anbefal_indsats,
    beregn_fair_odds_gruppe,
    beregn_reel_vaerdi,
    dk_tal,
    gyldigt_odds,
)


def _skala(top_odds, score_pct, n_udbydere):
    stjerner = max(1, min(5, int(max(0.0, score_pct) // 10)))
    graenser = (1.80, 2.50, 4.00, 6.50)
    risiko = 1 + sum(1 for g in graenser if top_odds >= g)
    if n_udbydere <= 3 and risiko < 5:
        risiko += 1
    return stjerner, risiko


def _forklar(navn, top, med, afv, nr2_pct, n, reel_info):
    kant = round((100.0 / med) - (100.0 / top), 1)
    for_txt = (
        f"Ligger +{dk_tal(afv, 1)}% over median ({dk_tal(med)}) "
        f"og +{dk_tal(nr2_pct, 1)}% over nr. 2 (n={n}, {dk_tal(kant, 1)} pct. lavere impl. krav)."
    )
    if reel_info is not None:
        for_txt += f" Fair odds: {dk_tal(reel_info['fair_odds'])} (reel EV {dk_tal(reel_info['reel_ev_pct'], 1)}%)."
    adv = []
    if "player_" in navn.lower():
        adv.append("spillermarked (tjek regler for skud og startplads)")
    if n <= 3:
        adv.append(f"lille stikproeve (n={n})")
    if nr2_pct <= 0.0:
        adv.append("slaar ikke nr. 2")
    if afv >= 50.0:
        adv.append("ekstremt spring")
    if top >= 4.00:
        adv.append(f"hoejt odds ({dk_tal(top)})")
    if not adv:
        adv.append("tjek startopstilling og aktuelt odds")
    return for_txt, "Pas pa: " + "; ".join(adv) + "."


def analyser_marked_afvigelse(
    marked_navn, priser, liga="", min_udbydere=3, min_afvigelse_pct=15.0,
    kamp_odds=None, fair_odds=None, n_afgjorte=0, bankroll_kr=2500.0, standard_kr=100.0,
):
    rensede = {}
    for udbyder, raw in (priser or {}).items():
        navn = str(udbyder or "").strip()
        o = gyldigt_odds(raw)
        if navn and o is not None:
            rensede[navn] = round(o, 2)
    n = len(rensede)
    if n < max(3, int(min_udbydere)):
        return None
    sorteret = sorted(rensede.items(), key=lambda x: x[1], reverse=True)
    top_navn, top_odds = sorteret[0]
    ref = gyldigt_odds(kamp_odds)
    if ref is not None and top_odds < round(ref * 0.5, 4):
        return None
    oevrige = [o for _, o in sorteret[1:]]
    nr2 = oevrige[0]
    med = round(float(statistics.median(oevrige)), 2)
    afv = round(((top_odds / med) - 1.0) * 100.0, 1)
    if afv < abs(float(min_afvigelse_pct)):
        return None
    nr2_pct = round(((top_odds / nr2) - 1.0) * 100.0, 1)
    reel = beregn_reel_vaerdi(top_odds, fair_odds, nr2, kamp_odds=ref)
    indsats = anbefal_indsats(
        top_odds, fair_odds if reel is not None else med,
        n_afgjorte=n_afgjorte, bankroll_kr=bankroll_kr,
        standard_kr=standard_kr, kamp_odds=ref,
    )
    navn_ud = str(marked_navn or "").strip() or "Ukendt marked"
    score = reel["reel_ev_pct"] if reel is not None else afv
    stjerner, risiko = _skala(top_odds, score, n)
    for_txt, imod_txt = _forklar(navn_ud, top_odds, med, afv, nr2_pct, n, reel)
    return {
        "liga": str(liga or "").strip() or "Ukendt liga",
        "marked": navn_ud, "n_udbydere": n, "udbyder": top_navn,
        "odds": top_odds, "naest_hoejeste": nr2, "spring_nr2_pct": nr2_pct,
        "median_oevrige": med, "afvigelse_pct": afv,
        "reel_info": reel, "indsats_info": indsats,
        "stjerner": stjerner, "risiko": risiko,
        "for_spil": for_txt, "imod_spil": imod_txt,
    }


def scan_odds_afvigelser(
    markeder, valgte_ligaer=None, min_udbydere=3, min_afvigelse_pct=15.0,
    n_afgjorte=0, bankroll_kr=2500.0, standard_kr=100.0,
):
    filt = {str(x).strip().lower() for x in (valgte_ligaer or ()) if str(x or "").strip()}
    fund = []
    for p in (markeder or ()):
        if not isinstance(p, dict):
            continue
        liga = str(p.get("liga") or p.get("league") or "").strip()
        if filt and liga.lower() not in filt:
            continue
        fair = p.get("fair_odds")
        if fair is None and isinstance(p.get("udfald_odds"), dict):
            grp = beregn_fair_odds_gruppe(p.get("udfald_odds"))
            if grp is not None:
                fair = grp["fair_odds"].get(str(p.get("udfald") or p.get("marked") or ""))
        res = analyser_marked_afvigelse(
            p.get("marked"), p.get("priser"), liga=liga,
            min_udbydere=min_udbydere, min_afvigelse_pct=min_afvigelse_pct,
            kamp_odds=p.get("kamp_odds"), fair_odds=fair,
            n_afgjorte=n_afgjorte, bankroll_kr=bankroll_kr, standard_kr=standard_kr,
        )
        if res is not None:
            fund.append(res)
    fund.sort(key=lambda x: x["reel_info"]["reel_ev_pct"] if x["reel_info"] else x["afvigelse_pct"], reverse=True)
    return fund


def vis_afvigelse_boks(
    markeder, titel="Find odds over normalen", min_afvigelse_pct=15.0,
    key_prefix="afv", n_afgjorte=0, bankroll_kr=2500.0, standard_kr=100.0,
):
    alle = list(markeder or ())
    ligaer = sorted({str(p.get("liga") or p.get("league") or "").strip() for p in alle if isinstance(p, dict) and str(p.get("liga") or p.get("league") or "").strip()})
    with st.expander(titel, expanded=False):
        valgte = st.multiselect("Ligaer (tom = alle ligaer)", ligaer, key=f"{key_prefix}_ligaer") if ligaer else list()
        state_key, sig_key = f"{key_prefix}_fund", f"{key_prefix}_sig"
        sig = (tuple(valgte), len(alle), int(n_afgjorte))
        if st.button("Find afvigelser", key=f"{key_prefix}_btn"):
            st.session_state[state_key] = scan_odds_afvigelser(
                alle, valgte_ligaer=valgte, min_afvigelse_pct=min_afvigelse_pct,
                n_afgjorte=n_afgjorte, bankroll_kr=bankroll_kr, standard_kr=standard_kr,
            )
            st.session_state[sig_key] = sig
        if state_key not in st.session_state or st.session_state.get(sig_key) != sig:
            st.caption("Tryk pa Find afvigelser for at scanne alle valgte ligaer (mindst 3 odds).")
            return
        fund = st.session_state[state_key]
        if not fund:
            st.caption("Ingen odds over normalen med mindst 3 udbydere (n=0).")
            return
        st.caption(f"Fundne odds over normalen: n={len(fund)}")
        for f in fund:
            ind = f.get("indsats_info")
            ind_txt = f" | Forslag: **{dk_tal(ind['indsats_kr'])} kr.** ({ind['handling']})" if ind else ""
            st.markdown(
                f"**[{f['liga']}] {f['marked']}**  \n"
                f"Odds: **{dk_tal(f['odds'])}** ({f['udbyder']}) mod median **{dk_tal(f['median_oevrige'])}** "
                f"(+{dk_tal(f['afvigelse_pct'], 1)}%, nr. 2: {dk_tal(f['naest_hoejeste'])}, n={f['n_udbydere']}) "
                f"| {'⭐' * int(f['stjerner'])} | {'🔥' * int(f['risiko'])}{ind_txt}"
            )
            st.caption(f"Derfor god: {f['for_spil']} {f['imod_spil']}")
