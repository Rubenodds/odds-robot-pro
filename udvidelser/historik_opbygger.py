import datetime
import json
import os
import requests
import streamlit as st

_P = chr(46)
_ESPN = f"https://site{_P}api{_P}espn{_P}com/apis/site/v2/sports/soccer"
_STI = os.path.join("historik", "kamp_hukommelse.json")
_LIGAER = ["eng.1", "esp.1", "ger.1", "ita.1", "fra.1", "den.1", "uefa.champions"]

def _laes_fil():
    if not os.path.exists(_STI):
        return []
    try:
        with open(_STI, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, list) else d.get("kampe", [])
    except Exception:
        return []

def _skriv_fil(kampe):
    try:
        os.makedirs("historik", exist_ok=True)
        with open(_STI, "w", encoding="utf-8") as f:
            json.dump(kampe[-1500:], f, ensure_ascii=False, indent=2)
    except Exception:
        pass

@st.cache_data(ttl=43200, show_spinner=False)
def sikr_start_historik():
    eksisterende = _laes_fil()
    sete = {(str(k.get("dato", ""))[:10], str(k.get("hjemmehold", "")).lower(), str(k.get("udehold", "")).lower()) for k in eksisterende}
    nu = datetime.date.today()
    sp = f"{(nu - datetime.timedelta(days=14)).strftime('%Y%m%d')}-{nu.strftime('%Y%m%d')}"
    nye = 0
    for lg in _LIGAER:
        try:
            r = requests.get(f"{_ESPN}/{lg}/scoreboard", params={"dates": sp}, timeout=4)
            if r.status_code != 200:
                continue
            for ev in (r.json().get("events") or []):
                comp = (ev.get("competitions") or [{}])[0]
                if not (comp.get("status") or {}).get("type", {}).get("completed"):
                    continue
                cs = comp.get("competitors") or []
                h = next((c for c in cs if c.get("homeAway") == "home"), {})
                u = next((c for c in cs if c.get("homeAway") == "away"), {})
                hn, un = (h.get("team") or {}).get("displayName", ""), (u.get("team") or {}).get("displayName", "")
                dato = str(ev.get("date", ""))[:10]
                if not hn or not un or (dato, hn.lower(), un.lower()) in sete:
                    continue
                ls_h, ls_u = h.get("linescores") or [], u.get("linescores") or []
                st_h = {s.get("name"): s.get("displayValue") for s in (h.get("statistics") or [])}
                st_u = {s.get("name"): s.get("displayValue") for s in (u.get("statistics") or [])}
                eksisterende.append({
                    "dato": dato, "liga": lg, "hjemmehold": hn, "udehold": un,
                    "ft_hjemme": int(float(h.get("score") or 0)), "ft_ude": int(float(u.get("score") or 0)),
                    "ht_hjemme": int(float(ls_h[0].get("value") or 0)) if ls_h else None,
                    "ht_ude": int(float(ls_u[0].get("value") or 0)) if ls_u else None,
                    "kort_hjemme": int(float(st_h["yellowCards"])) if st_h.get("yellowCards") is not None else None,
                    "kort_ude": int(float(st_u["yellowCards"])) if st_u.get("yellowCards") is not None else None,
                })
                sete.add((dato, hn.lower(), un.lower()))
                nye += 1
        except Exception:
            continue
    if nye > 0:
        _skriv_fil(eksisterende)
    return eksisterende
