import json
import os
import streamlit as st

try:
    from udvidelser.historik_statistik import hent_halvlegs_tendens
except Exception:
    hent_halvlegs_tendens = None

_STI = os.path.join("historik", "kamp_hukommelse.json")


def _indlaes_kampe():
    if not os.path.exists(_STI):
        return []
    try:
        with open(_STI, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else data.get("kampe", [])
    except Exception:
        return []


def _hold_halvleg(kampe, hold_lav):
    n, m1, m2 = 0, 0, 0
    for k in kampe:
        kh = str(k.get("hjemmehold", "")).strip().lower()
        ku = str(k.get("udehold", "")).strip().lower()
        ft_h = k.get("ft_hjemme", k.get("hjemme_maal"))
        ft_u = k.get("ft_ude", k.get("ude_maal"))
        if hold_lav not in (kh, ku) or ft_h is None or ft_u is None:
            continue
        n += 1
        ht_h, ht_u = k.get("ht_hjemme"), k.get("ht_ude")
        if ht_h is not None and ht_u is not None:
            g1 = ht_h if kh == hold_lav else ht_u
            g2 = (ft_h - ht_h) if kh == hold_lav else (ft_u - ht_u)
            m1 += max(0, int(g1))
            m2 += max(0, int(g2))
    return n, m1, m2


def beregn_h2h_og_halvleg(hjemme, ude):
    kampe = _indlaes_kampe()
    h_lav, u_lav = hjemme.strip().lower(), ude.strip().lower()
    h2h = [
        k for k in kampe
        if {str(k.get("hjemmehold", "")).strip().lower(), str(k.get("udehold", "")).strip().lower()} == {h_lav, u_lav}
    ]
    hk, h1, h2 = _hold_halvleg(kampe, h_lav)
    uk, u1, u2 = _hold_halvleg(kampe, u_lav)
    ekstra = hent_halvlegs_tendens(hjemme, ude) if callable(hent_halvlegs_tendens) else {}
    return {
        "h2h": h2h[-5:], "h2h_n": len(h2h),
        "hk": hk, "h1": h1, "h2": h2,
        "uk": uk, "u1": u1, "u2": u2,
        "ekstra": ekstra or {},
    }


def vis_halvleg_h2h(hjemme, ude):
    if not hjemme or not ude:
        return
    r = beregn_h2h_og_halvleg(hjemme, ude)
    with st.expander(f"⏱️ Halvleg & H2H: {hjemme} vs {ude}", expanded=False):
        c1, c2, c3 = st.columns(3)
        c1.metric(f"{hjemme} (1H/2H)", f"{r['h1']}/{r['h2']}", f"{r['hk']} kampe")
        c2.metric(f"{ude} (1H/2H)", f"{r['u1']}/{r['u2']}", f"{r['uk']} kampe")
        c3.metric("Indbyrdes H2H", f"{r['h2h_n']} opgør")
        for k in reversed(r["h2h"]):
            st.caption(f"{k.get('dato', '')}: {k.get('hjemmehold')} {k.get('ft_hjemme', '?')}-{k.get('ft_ude', '?')} {k.get('udehold')}")
        if not r["h2h"] and r["hk"] == 0 and r["uk"] == 0:
            st.caption("Ingen afsluttede kampe i kamp_hukommelse.json endnu.")
