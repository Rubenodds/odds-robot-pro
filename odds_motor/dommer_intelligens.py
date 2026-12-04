from datetime import datetime, timedelta
import requests
import streamlit as st
from udvidelser.holdnavne_oversaetter import samme_hold

_P = chr(46)
FD_URL = f"https://api{_P}football-data{_P}org/v4/matches"

@st.cache_data(ttl=7200, show_spinner=False)
def _hent_fd_dommere():
    """Henter officielle dommere fra Football-Data.org (bliver aldrig blokeret)."""
    noegle = st.secrets.get("FOOTBALL_DATA_KEY", "")
    if not noegle:
        return []
    nu = datetime.utcnow()
    params = {
        "dateFrom": (nu - timedelta(days=1)).strftime("%Y-%m-%d"),
        "dateTo": (nu + timedelta(days=4)).strftime("%Y-%m-%d"),
    }
    try:
        r = requests.get(FD_URL, headers={"X-Auth-Token": noegle}, params=params, timeout=5).json()
        par = []
        for m in r.get("matches", []):
            h = (m.get("homeTeam") or {}).get("name", "")
            u = (m.get("awayTeam") or {}).get("name", "")
            refs = m.get("referees") or []
            dom = next((ref.get("name", "") for ref in refs if ref.get("type") == "REFEREE"), "")
            if not dom and refs:
                dom = refs[0].get("name", "")
            if h and u and dom:
                par.append((h, u, dom.strip()))
        return par
    except Exception:
        return []

def _espn_dommer(hjemme, ude, *args, **kwargs):
    for h1, u1, dom in _hent_fd_dommere():
        if (samme_hold(hjemme, h1) and samme_hold(ude, u1)) or (samme_hold(hjemme, u1) and samme_hold(ude, h1)):
            return dom
    return ""

def _web_dommer(hjemme, ude, *args, **kwargs):
    return ""

def hent_dommer(hjemme, ude, *args, **kwargs):
    dom = _espn_dommer(hjemme, ude)
    if not dom:
        return ""
    try:
        from udvidelser.historik_statistik import hent_dommer_profil
        profil = hent_dommer_profil(dom)
        if profil:
            return f"{dom} ({profil['kort_snit']} kort/kamp – {profil['stil']})"
    except Exception:
        pass
    return dom

def dommer_effekt(dommer_navn):
    if not dommer_navn:
        return ""
    return f"Dommer: {dommer_navn}"
