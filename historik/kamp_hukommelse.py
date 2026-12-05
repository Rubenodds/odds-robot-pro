import base64
import datetime
import json
import re
import urllib.request
import requests
import streamlit as st
from historik.gem_data import _gh_cfg

_P = chr(46)
HOST = f"site{_P}api{_P}espn{_P}com"
HUK_STI = "historik/kamp_hukommelse.json"
LIGAER = [
    "eng.1", "eng.2", "eng.3", "eng.4", "fa.cup", "eng.league_cup",
    "esp.1", "esp.2", "esp.copa_del_rey", "ger.1", "ger.2", "ger.dfb_pokal",
    "ita.1", "ita.2", "ita.coppa_italia", "fra.1", "fra.2", "fra.coupe_de_france",
    "den.1", "den.2", "ned.1", "por.1", "bel.1", "nor.1", "swe.1",
    "uefa.champions", "uefa.europa", "uefa.europa.conf", "fifa.worldq.uefa",
]

def norm_hold(txt):
    t = str(txt or "").lower().strip()
    t = t.replace("athletic club", "athletic bilbao").replace("sheff wed", "sheffield wednesday")
    t = t.replace("deportivo a coruna", "deportivo la coruna")
    t = re.sub(r"\b(fc|cf|ac|sc|bk|if|fk|club|united|city|de)\b", "", t)
    return re.sub(r"\s+", " ", t).strip()

def _gh_huk_url(repo):
    return f"https://api{_P}github{_P}com/repos/{repo}/contents/{HUK_STI}"

def laes_hukommelse():
    if "kamp_huk_cache" in st.session_state:
        return st.session_state["kamp_huk_cache"]
    tok, repo = _gh_cfg()
    if not tok:
        return {}
    req = urllib.request.Request(
        _gh_huk_url(repo),
        headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "User-Agent": "OddsRobotPro"},
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as res:
            d = json.loads(res.read().decode("utf-8"))
            st.session_state["kamp_huk_sha"] = d.get("sha")
            data = json.loads(base64.b64decode(d["content"]).decode("utf-8"))
            st.session_state["kamp_huk_cache"] = data
            return data
    except Exception:
        return {}

def gem_hukommelse(data):
    st.session_state["kamp_huk_cache"] = data
    tok, repo = _gh_cfg()
    if not tok:
        return
    body = {
        "message": "Opdater evig kamphukommelse",
        "content": base64.b64encode(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")).decode("utf-8"),
    }
    if st.session_state.get("kamp_huk_sha"):
        body["sha"] = st.session_state["kamp_huk_sha"]
    req = urllib.request.Request(
        _gh_huk_url(repo),
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "User-Agent": "OddsRobotPro"},
        method="PUT",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as res:
            d = json.loads(res.read().decode("utf-8"))
            st.session_state["kamp_huk_sha"] = (d.get("content") or {}).get("sha")
    except Exception:
        pass
