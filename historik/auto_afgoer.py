import datetime
import re
import requests
import streamlit as st
from historik.kamp_hukommelse import HOST, LIGAER, norm_hold

_P = chr(46)
FD_HOST = f"api{_P}football-data{_P}org"

def _synk_navn(txt):
    t = str(txt or "").lower().replace("ø", "o").replace("ö", "o").replace("ü", "u").replace("ä", "a").replace("/", " ")
    t = norm_hold(t)
    t = re.sub(r"\b(1|fc|cf|ac|sc|bk|if|fk|fco|93|1846|98)\b", "", t)
    for g, n in [("sheffield wednesday", "sheff wed"), ("athletic bilbao", "athletic"), ("munich", "munchen"), ("cologne", "koln")]:
        t = t.replace(g, n)
    return re.sub(r"\s+", " ", t).strip()

@st.cache_data(ttl=300, show_spinner=False)
def _hent_fd_resultater(d_fra, d_til):
    res = []
    key = st.secrets.get("FOOTBALL_DATA_KEY", "")
    if not key:
        return res
    try:
        u = f"https://{FD_HOST}/v4/matches"
        r = requests.get(u, headers={"X-Auth-Token": key}, params={"dateFrom": d_fra, "dateTo": d_til, "status": "FINISHED"}, timeout=5).json()
        for m in (r.get("matches") or []):
            ft = ((m.get("score") or {}).get("fullTime") or {})
            if ft.get("home") is None:
                continue
            res.append({
                "eid": "", "lg": "",
                "hj": _synk_navn((m.get("homeTeam") or {}).get("name")),
                "ud": _synk_navn((m.get("awayTeam") or {}).get("name")),
                "hs": int(ft["home"]), "as": int(ft["away"]),
            })
    except Exception:
        pass
    return res

@st.cache_data(ttl=600, show_spinner=False)
def _hent_kamp_stats(lg, eid):
    if not lg or not eid:
        return {"kort": None, "hjoerne": None}
    try:
        u = f"https://{HOST}/apis/site/v2/sports/soccer/{lg}/summary"
        d = requests.get(u, params={"event": eid}, timeout=4).json()
        kort, hjoerne = 0, 0
        for tm in ((d.get("boxscore") or {}).get("teams") or []):
            for st_item in (tm.get("statistics") or []):
                nm = str(st_item.get("name") or "").lower()
                val = int(float(st_item.get("displayValue") or 0))
                if nm in ("yellowcards", "redcards"):
                    kort += val
                elif nm == "woncorners":
                    hjoerne += val
        return {"kort": kort, "hjoerne": hjoerne}
    except Exception:
        return {"kort": None, "hjoerne": None}

@st.cache_data(ttl=180, show_spinner=False)
def _hent_dato_kampe(dato_str):
    res = []
    try:
        d1 = f"{dato_str[:4]}-{dato_str[4:6]}-{dato_str[6:8]}"
        d2 = f"{dato_str[9:13]}-{dato_str[13:15]}-{dato_str[15:17]}"
        res.extend(_hent_fd_resultater(d1, d2))
    except Exception:
        pass
    for lg in LIGAER + ["fra.3"]:
        try:
            u = f"https://{HOST}/apis/site/v2/sports/soccer/{lg}/scoreboard"
            data = requests.get(u, params={"dates": dato_str}, timeout=3).json()
            for ev in (data.get("events") or []):
                st_type = (((ev.get("status") or {}).get("type")) or {})
                if not (st_type.get("completed") or st_type.get("state") == "post"):
                    continue
                for comp in (ev.get("competitions") or []):
                    cs = list(comp.get("competitors") or [])
                    if len(cs) >= 2:
                        h = next((c for c in cs if c.get("homeAway") == "home"), cs[0])
                        a = next((c for c in cs if c.get("homeAway") == "away"), cs[1])
                        res.append({
                            "eid": str(ev.get("id") or ""), "lg": lg,
                            "hj": _synk_navn((h.get("team") or {}).get("displayName")),
                            "ud": _synk_navn((a.get("team") or {}).get("displayName")),
                            "hs": int(float(h.get("score") or 0)), "as": int(float(a.get("score") or 0)),
                        })
        except Exception:
            continue
    return res

def _match(q, n):
    q1, n1 = _synk_navn(q)[:5], _synk_navn(n)
    return bool(q1) and (q1 in n1 or n1[:5] in q1)

def vurd_ben(txt, res_liste, huk, ny_huk):
    for m_d in re.findall(r"\[(\d{2}-\d{2}-\d{4})", txt):
        try:
            d = datetime.datetime.strptime(m_d, "%d-%m-%Y").date()
            res_liste.extend(_hent_dato_kampe(f"{d.strftime('%Y%m%d')}-{(d + datetime.timedelta(days=2)).strftime('%Y%m%d')}"))
        except Exception:
            pass
    m_hold = re.search(r"([A-Za-zÀ-ÿ0-9\s\.\-\/]+?)\s+-\s+([A-Za-zÀ-ÿ0-9\s\.\-\/]+?)(?:\s*\(|$)", txt)
    if not m_hold:
        return None
    hj_r, ud_r = m_hold.group(1).strip(), m_hold.group(2).strip()
    kamp = next((r for r in res_liste if _match(hj_r, r["hj"]) and _match(ud_r, r["ud"])), None)
    if not kamp:
        return None
    key = f"{kamp['hj']}_vs_{kamp['ud']}"
    if key not in huk:
        huk[key] = kamp
        ny_huk[0] = True
    m_sp = re.search(r"\((.+)\)(?:\s*[@\[]|$)", txt)
    spil = _synk_navn(m_sp.group(1) if m_sp else "")
    if not spil or "byg" in spil:
        return None
    hs, as_, tot = kamp["hs"], kamp["as"], kamp["hs"] + kamp["as"]
    hj_k, ud_k = _synk_navn(hj_r)[:5], _synk_navn(ud_r)[:5]
    for d in [p.strip() for p in spil.split("&")]:
        m_tal = re.search(r"(over|under)\s+(\d+(?:\.\d+)?)", d)
        if "kort" in d or "hjørne" in d or "hjorne" in d:
            if not m_tal:
                return None
            if kamp.get("kort") is None and kamp.get("eid"):
                kamp.update(_hent_kamp_stats(kamp["lg"], kamp["eid"]))
                huk[key] = kamp
                ny_huk[0] = True
            val = kamp.get("kort") if "kort" in d else kamp.get("hjoerne")
            if val is None:
                return None
            gr = float(m_tal.group(2))
            if not ((val > gr) if m_tal.group(1) == "over" else (val < gr)):
                return False
        elif "begge hold scorer" in d or "btts" in d:
            if not ((hs == 0 or as_ == 0) if "nej" in d else (hs > 0 and as_ > 0)):
                return False
        elif m_tal:
            gr = float(m_tal.group(2))
            if not ((tot > gr) if m_tal.group(1) == "over" else (tot < gr)):
                return False
        elif "el. uafgjort" in d or "eller uafgjort" in d or "1x" in d or "x2" in d:
            if (hj_k in d and not (hs >= as_)) or (ud_k in d and not (as_ >= hs)):
                return False
        elif "vinder" in d:
            if (hj_k in d and not (hs > as_)) or (ud_k in d and not (as_ > hs)):
                return False
        else:
            return None
    return True
