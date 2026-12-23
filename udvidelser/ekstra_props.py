import requests
import streamlit as st

_P = chr(46)

NICHE_MARKEDER = (
    "fouls_won",
    "fouls_committed",
    "tackles",
    "goalkeeper_saves",
    "passes",
    "throw_ins",
    "cards",
    "offsides",
)

def _hent_secret(navn):
    try:
        return str(st.secrets.get(navn, "")).strip()
    except Exception:
        return ""

@st.cache_data(ttl=21600, show_spinner=False)
def hent_ekstra_props_markeder(liga_kode=""):
    url = _hent_secret("PROPS_API_URL")
    key = _hent_secret("PROPS_API_KEY")
    if not url or not key:
        return []
    params = {"markets": ",".join(NICHE_MARKEDER)}
    if liga_kode:
        params["league"] = str(liga_kode)
    headers = {"Authorization": f"Bearer {key}", "x-api-key": key}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=8)
        if r.status_code != 200:
            return []
        raw = r.json()
    except Exception:
        return []
    poster = raw.get("markets", raw) if isinstance(raw, dict) else raw
    if not isinstance(poster, list):
        return []
    ud = []
    for p in poster:
        if not isinstance(p, dict):
            continue
        priser = p.get("priser") or p.get("bookmakers") or p.get("prices")
        marked = str(p.get("marked") or p.get("market") or "").strip()
        if marked and isinstance(priser, dict) and len(priser) >= 3:
            ud.append(
                {
                    "liga": str(p.get("liga") or p.get("league") or liga_kode).strip(),
                    "marked": marked,
                    "priser": dict(priser),
                    "kamp_odds": p.get("kamp_odds"),
                    "fair_odds": p.get("fair_odds"),
                    "udfald_odds": p.get("udfald_odds"),
                    "udfald": p.get("udfald"),
                }
            )
    return ud
