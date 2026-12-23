import math
import streamlit as st

LIGA_NAVN_MAP = {
    "nations": "uefa.nations", "champions": "uefa.champions", "europa": "uefa.europa",
    "superliga": "den.1", "premier": "eng.1", "la liga": "esp.1",
    "bundesliga": "ger.1", "serie a": "ita.1", "ligue 1": "fra.1",
    "world": "fifa.worldq.uefa",
}
_TEGNET_CTX = "_ap_tilstand_ctx"
_AUTO_AFVIGELSE_PCT = 15.0


def _gaet_liga_kode(k):
    if k.get("liga_kode"):
        return k["liga_kode"]
    lg = str(k.get("liga", "")).lower()
    return next((kode for ord_k, kode in LIGA_NAVN_MAP.items() if ord_k in lg), "eng.1")


def har_skud_marked(k):
    lg = str(k.get("liga", "")).lower()
    return not any(x in lg for x in ("2. division", "obos", "j2"))


def _hent_live_valg(ny, runde=0, maks_ben=2.15):
    try:
        from udvidelser.marked_motor import hent_reelle_muligheder
        muligheder, kilde, _ = hent_reelle_muligheder({
            "id": ny.get("id", ""), "liga_kode": _gaet_liga_kode(ny),
            "hjemme": ny.get("hj", ""), "ude": ny.get("ud", ""),
            "odds_api_id": ny.get("odds_api_id", ""),
        })
        gyldige = [m for m in muligheder if 1.25 <= float(m.get("b365", 0)) <= maks_ben]
        if gyldige:
            valgt = gyldige[(runde * 3 + len(ny.get("hj", ""))) % len(gyldige)]
            odds = round(float(valgt["b365"]), 2)
            ny["kombinationer"] = [f"[{valgt['marked']}] {valgt['valg']}"]
            ny["b365"] = odds
            ny["vinderchance_pct"] = round(min(88.0, max(15.0, (100.0 / odds) * 1.02)), 1)
            ny["api_kilde"] = kilde
            return True
    except Exception:
        pass
    return False


def rens_kamp_valg(k, runde=0, maks_ben=2.15):
    ny = dict(k)
    if _hent_live_valg(ny, runde, maks_ben):
        return ny
    direkte = float(ny.get("b365") or ny.get("odds") or 0.0)
    if direkte > 1.01:
        hj = ny.get("hj", "Hjemmehold")
        ny["kombinationer"] = ny.get("kombinationer") or [f"{hj} vinder (1X2)"]
        ny["b365"] = round(direkte, 2)
        ny["vinderchance_pct"] = round(100.0 / max(1.01, direkte), 1)
    return ny


def udvaelg_kandidater(kandidater, max_kampe, maal, runde=0):
    rang = sorted(kandidater, key=lambda k: k.get("timer", 12))
    n = min(len(rang), int(max_kampe))
    valgte = rang if len(rang) <= n else (rang[(runde * max(1, n // 2)) % len(rang):] + rang[:(runde * max(1, n // 2)) % len(rang)])[:n]
    try:
        from odds_motor.kamp_intelligens import berig_valgte_kampe
        return berig_valgte_kampe(valgte)
    except Exception:
        return valgte


def _vis_tilstand():
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        ctx = get_script_run_ctx()
        mark = id(ctx) if ctx is not None else None
    except Exception:
        mark = None
    if mark is None or st.session_state.get(_TEGNET_CTX) == mark:
        return
    st.session_state[_TEGNET_CTX] = mark
    tilstand = st.radio(
        "Hvad skal robotten soege efter?",
        options=["Almindelig odds-kupon", "For hoejt sat odds"],
        horizontal=True,
        key="ap_soegetilstand",
    )
    if tilstand == "For hoejt sat odds":
        from udvidelser.marked_motor import vis_live_afvigelse_scanner
        vis_live_afvigelse_scanner(
            min_afvigelse_pct=_AUTO_AFVIGELSE_PCT,
            key_prefix="live_afv",
        )


def vurder_top3(valgte):
    _vis_tilstand()
    if not valgte:
        return [("Marked 1", 1.0), ("Marked 2", 1.0), ("Marked 3", 1.0)], 0.0, 0.0, 1, 5
    o_prim = round(math.prod(float(k.get("b365") or k.get("odds") or 1.0) for k in valgte), 2)
    alle = [("Primær Marked", o_prim), ("Markedsgennemsnit", o_prim), ("Reference-odds", o_prim)]
    sp = round(max(1.0, min(95.0, math.prod(float(k.get("vinderchance_pct", 55.0)) / 100.0 for k in valgte) * 100.0)), 1)
    vp = round(sp - round(100.0 / max(o_prim, 1.01), 1), 1)
    ev = (sp / 100.0) * o_prim
    stj = 5 if ev >= 1.25 else (4 if ev >= 1.12 else (3 if ev >= 1.02 else 2))
    flm = 1 if o_prim < 4 else (2 if o_prim < 12 else (3 if o_prim < 30 else 4))
    return alle, sp, vp, stj, flm
