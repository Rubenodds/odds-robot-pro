import json
import os
import time
import requests
import streamlit as st

_P = chr(46)
_ODDS_HOST = _P.join(["api", "the-odds-api", "com"])
_ESPN_HOST = _P.join(["site", "api", "espn", "com"])

CACHE_SEK = 21600
LAERT_FIL = f"udvidelser/laert_special_data{_P}json"
LIGA_MAP = {
    f"eng{_P}1": "soccer_epl",
    f"eng{_P}2": "soccer_efl_champ",
    f"esp{_P}1": "soccer_spain_la_liga",
    f"ger{_P}1": "soccer_germany_bundesliga",
    f"ita{_P}1": "soccer_italy_serie_a",
    f"fra{_P}1": "soccer_france_ligue_one",
    f"den{_P}1": "soccer_denmark_superliga",
    f"uefa{_P}champions": "soccer_uefa_champs_league",
    f"uefa{_P}europa": "soccer_uefa_europa_league",
    f"uefa{_P}nations": "soccer_uefa_nations_league",
    f"fifa{_P}worldq{_P}uefa": "soccer_fifa_world_cup_qualifiers_europe",
}
HOVED_MARKEDER = "h2h,spreads,totals"
ALLE_API_MARKEDER = (
    "h2h,spreads,totals,btts,draw_no_bet,double_chance,h2h_h1,totals_h1,"
    "player_goal_scorer_anytime,player_shots_on_target,player_shots,player_assists"
)

def oversaet_da(tekst):
    erstat = {
        "Over": "Over",
        "Under": "Under",
        "Yes": "Ja",
        "No": "Nej",
        "Draw": "Uafgjort",
        "Home": "Hjemmesejr",
        "Away": "Udesejr",
        "1st Half": f"1{_P} halvleg",
    }
    res = str(tekst)
    for eng, da in erstat.items():
        res = res.replace(eng, da)
    return res

def hent_startopstilling(espn_id, liga_kode=f"eng{_P}1"):
    if not espn_id:
        return []
    url = f"https://{_ESPN_HOST}/apis/site/v2/sports/soccer/{liga_kode}/summary"
    try:
        data = requests.get(url, params={"event": str(espn_id)}, timeout=5).json()
        return [
            p.get("athlete", {}).get("displayName", "")
            for h in data.get("rosters", [])
            for p in h.get("roster", [])
            if p.get("starter") and p.get("athlete", {}).get("displayName")
        ]
    except Exception:
        return []

def _laes_db():
    if os.path.exists(LAERT_FIL):
        try:
            with open(LAERT_FIL, "r", encoding="utf-8") as f:
                db = json.load(f)
                return db if isinstance(db, dict) else {}
        except Exception:
            pass
    return {}

def _cache_noegle(liga_kode, event_id):
    return f"{liga_kode}|{event_id}" if event_id else str(liga_kode)

def _gem_laert(noegle, poster):
    if not poster:
        return
    os.makedirs("udvidelser", exist_ok=True)
    db = _laes_db()
    db[noegle] = {"ts": time.time(), "data": poster[:25]}
    with open(LAERT_FIL, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

def _laes_cache(noegle, kraev_frisk=False):
    post = _laes_db().get(noegle)
    if isinstance(post, dict) and isinstance(post.get("data"), list):
        alder = time.time() - float(post.get("ts") or 0.0)
        if not kraev_frisk or alder < CACHE_SEK:
            return post["data"]
    elif isinstance(post, list) and not kraev_frisk:
        return post
    return None

@st.cache_data(ttl=CACHE_SEK, show_spinner=False)
def hent_kamp_tilbud(liga_kode, event_id="", api_noegle=""):
    sport = LIGA_MAP.get(liga_kode)
    noegle = _cache_noegle(liga_kode, event_id)
    frisk = _laes_cache(noegle, kraev_frisk=True)
    if frisk is not None:
        return frisk, None, "Delt fil-cache (0 kreditter brugt)"
    if not api_noegle or not sport:
        return _laes_cache(noegle) or [], None, "Selvlærende historik (0 kreditter brugt)"
    base = f"https://{_ODDS_HOST}/v4/sports/{sport}"
    url = f"{base}/events/{event_id}/odds" if event_id else f"{base}/odds"
    params = {
        "apiKey": api_noegle,
        "regions": "eu",
        "markets": ALLE_API_MARKEDER if event_id else HOVED_MARKEDER,
        "oddsFormat": "decimal",
    }
    try:
        r = requests.get(url, params=params, timeout=7)
        rest = r.headers.get("x-requests-remaining")
        if r.status_code == 200:
            raw = r.json()
            data = [raw] if isinstance(raw, dict) else raw
            _gem_laert(noegle, data)
            return data, rest, "Live Bookmaker API (Dansk)"
    except Exception:
        pass
    return _laes_cache(noegle) or [], 0, "Selvlærende historik (API-fallback)"

def konverter_til_afvigelse_markeder(events, liga_navn=""):
    samlet = {}
    for ev in (events or []):
        if not isinstance(ev, dict):
            continue
        hj = str(ev.get("home_team") or "").strip()
        ud = str(ev.get("away_team") or "").strip()
        kamp = f"{hj} - {ud}".strip(" -")
        liga = str(liga_navn or ev.get("sport_title") or ev.get("sport_key") or "").strip()
        for bm in (ev.get("bookmakers") or []):
            if not isinstance(bm, dict):
                continue
            udbyder = str(bm.get("title") or bm.get("key") or "").strip()
            if not udbyder:
                continue
            for mkt in (bm.get("markets") or []):
                if not isinstance(mkt, dict):
                    continue
                m_key = str(mkt.get("key") or "").strip()
                for out in (mkt.get("outcomes") or []):
                    if not isinstance(out, dict):
                        continue
                    pris = out.get("price")
                    if pris is None:
                        continue
                    navn = oversaet_da(out.get("name") or "")
                    desc = str(out.get("description") or "").strip()
                    pkt = out.get("point")
                    dele = [p for p in [kamp, m_key, desc, navn] if p]
                    label = " | ".join(dele)
                    if pkt is not None and pkt != "":
                        label = f"{label} ({pkt})"
                    noegle = (liga, label)
                    if noegle not in samlet:
                        samlet[noegle] = {"liga": liga, "marked": label, "priser": {}}
                    samlet[noegle]["priser"][udbyder] = pris
    return list(samlet.values())
