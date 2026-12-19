import requests
import streamlit as st

_P = chr(46)
_ESPN = f"https://site{_P}api{_P}espn{_P}com/apis/site/v2/sports/soccer"

def _udtraek_skader(summary):
    ud = {}
    for blok in (summary.get("injuries") or []):
        hold = (blok.get("team") or {}).get("displayName", "")
        navne = []
        for inj in (blok.get("injuries") or []):
            atl = inj.get("athlete") or {}
            navn = atl.get("displayName") or atl.get("shortName") or ""
            status = inj.get("status") or ""
            if navn:
                navne.append(f"{navn} ({status})" if status else navn)
        if hold:
            ud[hold] = navne
    return ud

def _udtraek_start11(summary):
    ud = {}
    for r in (summary.get("rosters") or []):
        hold = (r.get("team") or {}).get("displayName", "")
        spillere = []
        for p in (r.get("roster") or []):
            if p.get("starter"):
                atl = p.get("athlete") or {}
                navn = atl.get("displayName") or atl.get("shortName") or ""
                if navn:
                    spillere.append(navn)
        if hold and spillere:
            ud[hold] = spillere[:11]
    return ud

@st.cache_data(ttl=21600, show_spinner=False)
def _hent_seneste_opstilling(slug, team_id):
    if not slug or not team_id:
        return []
    try:
        r = requests.get(f"{_ESPN}/{slug}/teams/{team_id}/schedule", timeout=5)
        if r.status_code != 200:
            return []
        evs = [e for e in (r.json().get("events") or []) if ((e.get("competitions") or [{}])[0].get("status") or {}).get("type", {}).get("completed")]
        if not evs:
            return []
        sidste_id = evs[-1].get("id")
        sr = requests.get(f"{_ESPN}/{slug}/summary", params={"event": sidste_id}, timeout=5)
        if sr.status_code != 200:
            return []
        for ros in (sr.json().get("rosters") or []):
            if str((ros.get("team") or {}).get("id")) == str(team_id):
                return [(p.get("athlete") or {}).get("displayName", "") for p in (ros.get("roster") or []) if p.get("starter")][:11]
        return []
    except Exception:
        return []

def analyser_trup_og_form(summary, slug, hj, ud):
    skader = _udtraek_skader(summary)
    officiel = _udtraek_start11(summary)
    res = {"skader_detaljer": skader, "opstilling": {}, "opstilling_type": "Formodet (seneste 11 minus skader)"}
    if officiel:
        res["opstilling"] = officiel
        res["opstilling_type"] = "Bekræftet start-11"
        return res
    header_comps = ((summary.get("header") or {}).get("competitions") or [{}])[0].get("competitors") or []
    for c in header_comps:
        t = c.get("team") or {}
        t_navn, t_id = t.get("displayName", ""), t.get("id", "")
        sen11 = _hent_seneste_opstilling(slug, t_id)
        skadede_lav = {s.split("(")[0].strip().lower() for s in skader.get(t_navn, [])}
        rensede = [p for p in sen11 if p.strip().lower() not in skadede_lav]
        if t_navn and rensede:
            res["opstilling"][t_navn] = rensede
    return res
