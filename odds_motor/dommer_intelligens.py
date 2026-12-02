from datetime import datetime, timedelta
import requests
import streamlit as st
from udvidelser.holdnavne_oversaetter import samme_hold

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
    "Accept": "application/json"
}

_P = chr(46)
FM_STI = f"https://www{_P}fotmob{_P}com/api/matches?date="
SS_STI = f"https://api{_P}sofascore{_P}com/api/v1/sport/football/scheduled-events/"

@st.cache_data(ttl=3600, show_spinner=False)
def _hent_dags_dommere():
    """Henter ALLE dagens/morgendagens dommere i to hurtige samlede kald."""
    par = []
    nu = datetime.utcnow()
    for d in (0, 1):
        dato_obj = nu + timedelta(days=d)
        try:
            r = requests.get(FM_STI + dato_obj.strftime("%Y%m%d"), headers=HEADERS, timeout=4).json()
            for liga in r.get("leagues", []):
                for m in liga.get("matches", []):
                    h = m.get("home", {}).get("name", "")
                    u = m.get("away", {}).get("name", "")
                    dom = (m.get("referee") or {}).get("text", "") or m.get("refereeName", "")
                    if h and u and dom:
                        par.append((h, u, dom.strip()))
        except Exception:
            pass

        try:
            r2 = requests.get(SS_STI + dato_obj.strftime("%Y-%m-%d"), headers=HEADERS, timeout=4).json()
            for ev in r2.get("events", []):
                h = ev.get("homeTeam", {}).get("name", "")
                u = ev.get("awayTeam", {}).get("name", "")
                dom = (ev.get("referee") or {}).get("name", "")
                if h and u and dom:
                    par.append((h, u, dom.strip()))
        except Exception:
            pass
    return par

def _espn_dommer(hjemme, ude):
    for h1, u1, dom in _hent_dags_dommere():
        if (samme_hold(hjemme, h1) and samme_hold(ude, u1)) or (samme_hold(hjemme, u1) and samme_hold(ude, h1)):
            return dom
    return ""

def _web_dommer(hjemme, ude):
    return ""

def hent_dommer(hjemme, ude):
    return _espn_dommer(hjemme, ude)

def dommer_effekt(dommer_navn):
    if not dommer_navn:
        return "Dommer ikke offentliggjort endnu (neutral vurdering)."
    try:
        from udvidelser.historik_statistik import hent_dommer_profil
        profil = hent_dommer_profil(dommer_navn)
        if profil:
            return f"Dommer: {dommer_navn} ({profil})"
    except Exception:
        pass
    return f"Dommer: {dommer_navn}"
