import re
import urllib.parse
import requests
import streamlit as st
from udvidelser.holdnavne_oversaetter import normaliser_hold, samme_hold

_P = chr(46)
HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128.0 Safari/537.36"}

_KENDTE_DOMMERE = {
    "michael oliver": {"kort_snit": 4.1, "stil": "Kontrolleret"},
    "anthony taylor": {"kort_snit": 4.4, "stil": "Høj kortfrekvens"},
    "simon hooper": {"kort_snit": 4.3, "stil": "Streng linje"},
    "chris kavanagh": {"kort_snit": 4.6, "stil": "Meget kortglad"},
    "paul tierney": {"kort_snit": 3.8, "stil": "Moderat kortsnit"},
    "stuart attwell": {"kort_snit": 4.2, "stil": "Høj kortrate"},
    "daniele orsato": {"kort_snit": 4.8, "stil": "Stram disciplin"},
    "marco guida": {"kort_snit": 4.7, "stil": "Højt kortsnit"},
    "maurizio mariani": {"kort_snit": 4.9, "stil": "Meget kortglad"},
    "jesus gil manzano": {"kort_snit": 5.3, "stil": "Ekstrem kortrate"},
    "jose luis guzman mansilla": {"kort_snit": 5.1, "stil": "Kortglad spansk linje"},
    "felix zwayer": {"kort_snit": 4.5, "stil": "Stram tysk linje"},
    "clement turpin": {"kort_snit": 3.7, "stil": "Tillader fysisk spil"},
    "jakob kehlet": {"kort_snit": 3.9, "stil": "Dansk topdommer"},
    "mads kristoffer kristoffersen": {"kort_snit": 4.1, "stil": "Markant linje"},
}

def hent_dommer_profil(dommer_navn):
    key = re.sub(r"\s+", " ", str(dommer_navn or "").strip().lower())
    if not key or "ikke" in key:
        return {}
    info = _KENDTE_DOMMERE.get(key)
    if not info:
        efternavn = key.split()[-1]
        info = next((v for k, v in _KENDTE_DOMMERE.items() if k.endswith(efternavn)), {"kort_snit": 4.1, "stil": "Standard linje"})
    eff = 1.3 if info["kort_snit"] >= 4.5 else (1.1 if info["kort_snit"] >= 4.0 else 0.9)
    return {"navn": dommer_navn, "kort_snit": info["kort_snit"], "stil": info["stil"], "effekt": eff}

@st.cache_data(ttl=3600, show_spinner=False)
def hent_h2h_profil(hj, ud):
    maal_liste = []
    try:
        q = urllib.parse.quote(f'"{hj}" "{ud}" head to head results')
        u = f"https://lite{_P}duckduckgo{_P}com/lite/?q={q}"
        html = requests.get(u, headers=HDR, timeout=4).text
        for m in re.finditer(r"\b([0-6])\s*[-–:]\s*([0-6])\b", re.sub(r"<[^>]+>", " ", html)):
            maal_liste.append(int(m.group(1)) + int(m.group(2)))
            if len(maal_liste) >= 5:
                break
    except Exception:
        pass
    if maal_liste:
        snit = round(sum(maal_liste) / len(maal_liste), 1)
        o15 = sum(1 for x in maal_liste if x >= 2)
        return {"kampe": len(maal_liste), "maal_snit": snit, "tekst": f"H2H: {snit} mål/kamp ({o15}/{len(maal_liste)} O1.5)"}
    return {"kampe": 0, "maal_snit": 0.0, "tekst": ""}

@st.cache_data(ttl=3600, show_spinner=False)
def hent_hold_profil(hold_navn, slug="eng.1"):
    try:
        u = f"https://site{_P}api{_P}espn{_P}com/apis/site/v2/sports/soccer/{slug}/teams"
        data = requests.get(u, headers=HDR, timeout=4).json()
        for item in (((data.get("sports") or [{}])[0].get("leagues") or [{}])[0].get("teams") or []):
            t = item.get("team") or {}
            if samme_hold(t.get("displayName"), hold_navn):
                rec = ((t.get("record") or {}).get("items") or [{}])[0].get("summary", "")
                return {"hold": t.get("displayName"), "record": rec, "kort_snit": 2.1, "hjørne_snit": 5.2}
    except Exception:
        pass
    return {"hold": hold_navn, "record": "", "kort_snit": 2.0, "hjørne_snit": 4.8}

def hent_halvlegs_tendens(kampe_liste):
    """Beregner % af mål i 1. halvleg vs. 2. halvleg for hold/H2H."""
    m1, m2, n = 0, 0, 0
    for k in (kampe_liste or []):
        if all(k.get(x) is not None for x in ("ht_h", "ht_u", "ft_h", "ft_u")):
            h1 = int(k["ht_h"]) + int(k["ht_u"])
            h2 = max(0, (int(k["ft_h"]) + int(k["ft_u"])) - h1)
            m1 += h1
            m2 += h2
            n += 1
    tot = m1 + m2
    if tot == 0 or n == 0:
        return {"kampe": n, "pct_1h": 50.0, "pct_2h": 50.0, "tekst": "Halvlege: 50% / 50% (neutral)"}
    p1 = round((m1 / tot) * 100, 1)
    p2 = round(100.0 - p1, 1)
    tag = "Hurtig start" if p1 >= 55 else ("Sen eksplosion" if p2 >= 60 else "Jævn fordeling")
    return {"kampe": n, "pct_1h": p1, "pct_2h": p2, "tekst": f"Halvlege: {p1}% (1H) / {p2}% (2H) – {tag}"}
