import streamlit as st
from udvidelser.special_api import (
    LIGA_MAP,
    hent_kamp_tilbud,
    hent_startopstilling,
    konverter_til_afvigelse_markeder,
)
from udvidelser.special_markeder import udtraek_alle_tilbud
from udvidelser.ekstra_props import hent_ekstra_props_markeder
from historik.afvigelse_historik import vurder_mod_historik
from odds_motor.afvigelse import dk_tal, scan_odds_afvigelser

_P = chr(46)
_MAKS_EVENTS_PR_LIGA = 1
_MIN_REAL_ODDS = 1.25
_NORM_LOFT_ODDS = 3.50
_HOEJ_MIN_AFV_PCT = 50.0
_HOEJ_MIN_NR2_PCT = 25.0

def _hent_api_noegle(api_noegle=""):
    if api_noegle:
        return str(api_noegle).strip()
    try:
        return str(st.secrets.get("ODDS_API_KEY", "")).strip()
    except Exception:
        return ""

def _er_aegte_afvigelse(f):
    odds = float(f.get("odds") or 0.0)
    afv = float(f.get("afvigelse_pct") or 0.0)
    nr2_pct = float(f.get("spring_nr2_pct") or 0.0)
    if odds < _MIN_REAL_ODDS:
        return False
    if odds > _NORM_LOFT_ODDS:
        return afv >= _HOEJ_MIN_AFV_PCT and nr2_pct >= _HOEJ_MIN_NR2_PCT
    return True

def hent_reelle_muligheder(kamp, api_noegle=""):
    liga = kamp.get("liga_kode", f"eng{_P}1")
    hjemme = str(kamp.get("hjemme") or "").strip()
    ude = str(kamp.get("ude") or "").strip()
    key = _hent_api_noegle(api_noegle)
    data, rest, kilde = hent_kamp_tilbud(liga, kamp.get("odds_api_id", ""), key)
    startere = hent_startopstilling(kamp.get("id"), liga)
    if not data or not isinstance(data, list):
        return [], kilde, rest
    match_json = data[0]
    for k_item in data:
        if not isinstance(k_item, dict):
            continue
        h_api = str(k_item.get("home_team") or "").lower()
        u_api = str(k_item.get("away_team") or "").lower()
        if (hjemme and hjemme.lower() in h_api) or (ude and ude.lower() in u_api):
            match_json = k_item
            break
    tilbud = udtraek_alle_tilbud(match_json, startere) or {}
    resultat = []
    for marked, valg_dict in tilbud.items():
        if not isinstance(valg_dict, dict):
            continue
        for valg, priser in valg_dict.items():
            if not isinstance(priser, dict) or not priser:
                continue
            sorteret = sorted(priser.items(), key=lambda x: x[1], reverse=True)
            top_udbyder, top_odds = sorteret[0]
            konk1 = sorteret[1] if len(sorteret) > 1 else None
            konk2 = sorteret[2] if len(sorteret) > 2 else None
            resultat.append(
                {
                    "marked": marked,
                    "valg": valg,
                    "b365": top_odds,
                    "top_udbyder": top_udbyder,
                    "konk1": konk1,
                    "konk2": konk2,
                    "priser": dict(priser),
                    "start11": bool(startere),
                    "kilde": kilde,
                }
            )
    return resultat, kilde, rest

def tjek_kupon_spil_mod_marked(kamp, scannet_valg, api_noegle=""):
    muligheder, _, _ = hent_reelle_muligheder(kamp, api_noegle)
    if not muligheder:
        return True, "Ingen live-odds fundet – vurderet via lokal statistik.", []
    soeg = str(scannet_valg or "").strip().lower()
    fundet = [m for m in muligheder if soeg and soeg in str(m["valg"]).lower()]
    if fundet:
        top = fundet[0]
        return (
            True,
            f"✅ Verificeret hos udbyder ({top['marked']}: {top['valg']} @ {top['b365']}).",
            muligheder[:3],
        )
    return (
        False,
        "⚠️ Spillet matcher ikke standardudbuddet på kampen – se reelle alternativer.",
        muligheder[:3],
    )

def vis_live_afvigelse_scanner(api_noegle="", min_afvigelse_pct=15.0, key_prefix="live_afv"):
    key = _hent_api_noegle(api_noegle)
    state_key = f"{key_prefix}_fund"
    meta_key = f"{key_prefix}_meta"
    if st.button("Scan alle ligaer for for højt sat odds", type="primary", key=f"{key_prefix}_hent"):
        alle_markeder = []
        antal_events = 0
        sidste_rest = None
        for liga_kode in LIGA_MAP:
            events, rest, _ = hent_kamp_tilbud(liga_kode, api_noegle=key)
            if rest is not None:
                sidste_rest = rest
            if isinstance(events, list):
                antal_events += len(events)
                alle_markeder.extend(konverter_til_afvigelse_markeder(events, liga_navn=liga_kode))
                for ev in events[:_MAKS_EVENTS_PR_LIGA]:
                    ev_id = str(ev.get("id") or "").strip() if isinstance(ev, dict) else ""
                    if ev_id:
                        detalje, d_rest, _ = hent_kamp_tilbud(liga_kode, event_id=ev_id, api_noegle=key)
                        if d_rest is not None:
                            sidste_rest = d_rest
                        alle_markeder.extend(konverter_til_afvigelse_markeder(detalje, liga_navn=liga_kode))
            alle_markeder.extend(hent_ekstra_props_markeder(liga_kode))
        ra_fund = scan_odds_afvigelser(
            alle_markeder, min_afvigelse_pct=min_afvigelse_pct
        )
        st.session_state[meta_key] = (antal_events, len(alle_markeder), sidste_rest)
        st.session_state[state_key] = [f for f in ra_fund if _er_aegte_afvigelse(f)]
    if state_key not in st.session_state:
        return
    ev_n, mk_n, rest_n = st.session_state.get(meta_key, (0, 0, None))
    rest_txt = f" | Kreditter tilbage: {rest_n}" if rest_n is not None else ""
    st.caption(f"Tjekket: {ev_n} kampe | {mk_n} markeder hentet{rest_txt}.")
    fund = st.session_state[state_key]
    if not fund:
        st.caption("Ingen markante afvigelser over de andre sider fundet (n=0).")
        return
    st.caption(f"Fundne markante afvigelser: n={len(fund)}")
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
        st.caption(vurder_mod_historik(f["liga"], f["marked"], f["odds"]))
