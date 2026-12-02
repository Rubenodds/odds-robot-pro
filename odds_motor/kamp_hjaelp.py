import requests
import streamlit as st

def _h(*parts):
    return ".".join(parts)

HDR = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
SUM_HOST = _h("site", "api", "espn", "com")
WX_HOST = _h("api", "open-meteo", "com")
WTTR_HOST = _h("wttr", "in")

HOLD_BY = {
    "Albania": ("Tirana", 41.33, 19.82), "Finland": ("Helsinki", 60.17, 24.94),
    "Czechia": ("Prague", 50.08, 14.44), "Spain": ("Madrid", 40.42, -3.70),
    "England": ("London", 51.51, -0.13), "Croatia": ("Zagreb", 45.82, 15.98),
    "Denmark": ("Copenhagen", 55.68, 12.57), "Sweden": ("Stockholm", 59.33, 18.07),
    "Norway": ("Oslo", 59.91, 10.75), "Germany": ("Berlin", 52.52, 13.41),
    "France": ("Paris", 48.86, 2.35), "Italy": ("Rome", 41.90, 12.50),
    "Portugal": ("Lisbon", 38.72, -9.14), "Netherlands": ("Amsterdam", 52.37, 4.90),
    "Belgium": ("Brussels", 50.85, 4.35), "Turkey": ("Istanbul", 41.01, 28.98),
    "Scotland": ("Glasgow", 55.86, -4.25), "Poland": ("Warsaw", 52.23, 21.01),
}

@st.cache_data(ttl=1800, show_spinner=False)
def hent_vejr_direkte(hj, by):
    info = HOLD_BY.get(hj)
    by_navn = by or hj
    if info:
        by_navn, lat, lon = info
        try:
            cur = requests.get(f"https://{WX_HOST}/v1/forecast", params={"latitude": lat, "longitude": lon, "current": "temperature_2m,precipitation,wind_speed_10m"}, timeout=2.5).json().get("current") or {}
            if "temperature_2m" in cur:
                tp, regn, vind = float(cur["temperature_2m"]), float(cur.get("precipitation", 0)), float(cur.get("wind_speed_10m", 0)) / 3.6
                eff = "Kraftig regn/blæst" if (regn >= 1.5 or vind >= 10) else ("Vådt/frisk vind" if (regn > 0.2 or vind >= 6.5) else "Tørt & roligt")
                return {"temp": round(tp, 1), "regn": round(regn, 1), "vind": round(vind, 1), "effekt": eff}
        except Exception:
            pass
    try:
        c0 = next(iter(requests.get(f"https://{WTTR_HOST}/{by_navn}", params={"format": "j1"}, headers=HDR, timeout=2.5).json().get("current_condition") or []), {})
        if "temp_C" in c0:
            tp, regn, vind = float(c0["temp_C"]), float(c0.get("precipMM", 0)), float(c0.get("windspeedKmph", 0)) / 3.6
            eff = "Kraftig regn/blæst" if (regn >= 1.5 or vind >= 10) else ("Vådt/frisk vind" if (regn > 0.2 or vind >= 6.5) else "Tørt & roligt")
            return {"temp": round(tp, 1), "regn": round(regn, 1), "vind": round(vind, 1), "effekt": eff}
    except Exception:
        pass
    return None

@st.cache_data(ttl=1800, show_spinner=False)
def hent_summary_data(slug, ev_id):
    if not ev_id:
        return {}
    try:
        return requests.get(f"https://{SUM_HOST}/apis/site/v2/sports/soccer/{slug}/summary", params={"event": ev_id}, headers=HDR, timeout=2.5).json()
    except Exception:
        return {}
