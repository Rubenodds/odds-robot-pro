import os
import json
import time
import base64
import hashlib
import re
import threading
import urllib.request
import urllib.error
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
from udvidelser.bookmaker_link import vis_bookmaker_henvisning

FIL_STI = "historik/gemte_kuponer.json"
LOKAL_STI = os.path.join("historik", "backup_kuponer.json")
_SYNC_LAAS = threading.Lock()
_TILLADT_BRUGER = re.compile(r"[^a-z0-9_-]+")
_P = chr(46)


def _dansk_tid():
    try:
        return datetime.now(ZoneInfo("Europe/Copenhagen")).strftime("%d-%m-%Y %H:%M")
    except Exception:
        return datetime.now().strftime("%d-%m-%Y %H:%M")


def _aktiv_bruger_id():
    qp = ""
    try:
        qp = st.query_params.get("bruger", "")
        if isinstance(qp, list):
            qp = qp[0] if qp else ""
    except Exception:
        qp = ""
    raw = st.session_state.get("aktiv_bruger_id") or qp or ""
    tekst = _TILLADT_BRUGER.sub("_", str(raw).strip().lower()).strip("_-")
    return tekst[:32]


def _bruger_stier(bruger_id):
    if not bruger_id:
        return None, None
    digest = hashlib.sha256(bruger_id.encode("utf-8")).hexdigest()[:16]
    gh_sti = f"historik/brugere/kuponer_{digest}{_P}json"
    lokal_sti = os.path.join("historik", "brugere", f"kuponer_{digest}{_P}json")
    return gh_sti, lokal_sti


def _gh_cfg():
    try:
        gh = st.secrets.get("github") or {}
        tok = "".join(str(gh.get("token") or st.secrets.get("GITHUB_TOKEN") or "").split())
        user = "".join(str(gh.get("username") or "Rubenodds").split())
        repo_navn = "".join(str(gh.get("repo") or "odds-robot-pro").split())
        repo = repo_navn if "/" in repo_navn else f"{user}/{repo_navn}"
        if tok:
            return tok, repo
    except Exception:
        pass
    return None, None


def _gh_url(repo, fil_sti=FIL_STI):
    host = _P.join(["api", "github", "com"])
    return f"https://{host}/repos/{repo}/contents/{fil_sti}"


def _lokal_laes(lokal_sti=LOKAL_STI):
    if os.path.exists(lokal_sti):
        try:
            with open(lokal_sti, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []


def _lokal_skriv(raekker, lokal_sti=LOKAL_STI):
    os.makedirs(os.path.dirname(lokal_sti) or "historik", exist_ok=True)
    with open(lokal_sti, "w", encoding="utf-8") as f:
        json.dump(raekker, f, ensure_ascii=False, indent=2)


def _gh_laes_direkte(tok, repo, fil_sti=FIL_STI, lokal_sti=LOKAL_STI):
    if not tok:
        return _lokal_laes(lokal_sti), None
    req = urllib.request.Request(
        _gh_url(repo, fil_sti),
        headers={
            "Authorization": f"Bearer {tok}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "OddsRobotPro",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as res:
            d = json.loads(res.read().decode("utf-8"))
            raekker = json.loads(base64.b64decode(d["content"]).decode("utf-8"))
            _lokal_skriv(raekker, lokal_sti)
            return raekker, d.get("sha")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return [], None
        return _lokal_laes(lokal_sti), None
    except Exception:
        return _lokal_laes(lokal_sti), None


def _gh_skriv_direkte(tok, repo, raekker, sha=None, fil_sti=FIL_STI, lokal_sti=LOKAL_STI):
    _lokal_skriv(raekker, lokal_sti)
    if not tok:
        return False
    body = {
        "message": "Opdater kuponer",
        "content": base64.b64encode(json.dumps(raekker, ensure_ascii=False, indent=2).encode("utf-8")).decode("utf-8"),
    }
    if sha:
        body["sha"] = sha
    req = urllib.request.Request(
        _gh_url(repo, fil_sti),
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {tok}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "OddsRobotPro",
        },
        method="PUT",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as res:
            return res.status in (200, 201)
    except Exception:
        return False


def _gh_laes():
    bruger_id = _aktiv_bruger_id()
    gh_sti, lokal_sti = _bruger_stier(bruger_id)
    if not gh_sti:
        st.session_state["kupon_sha"] = None
        return [], None
    tok, repo = _gh_cfg()
    raekker, sha = _gh_laes_direkte(tok, repo, gh_sti, lokal_sti)
    st.session_state["kupon_sha"] = sha
    return raekker, sha


def _gh_skriv(raekker, sha=None):
    bruger_id = _aktiv_bruger_id()
    gh_sti, lokal_sti = _bruger_stier(bruger_id)
    if not gh_sti:
        return False
    tok, repo = _gh_cfg()
    ok = _gh_skriv_direkte(tok, repo, raekker, sha, gh_sti, lokal_sti)
    if ok and tok:
        _, ny_sha = _gh_laes_direkte(tok, repo, gh_sti, lokal_sti)
        if ny_sha:
            st.session_state["kupon_sha"] = ny_sha
    return ok


def _baggrunds_sync(tok, repo, ny_post=None, slet_id=None, fil_sti=FIL_STI, lokal_sti=LOKAL_STI):
    if not tok:
        return
    with _SYNC_LAAS:
        friske, sha = _gh_laes_direkte(tok, repo, fil_sti, lokal_sti)
        if slet_id is not None:
            friske = [r for r in friske if int(r.get("id", -1)) != int(slet_id)]
        if ny_post is not None:
            nyt_id = max([int(r.get("id", 0)) for r in friske], default=0) + 1
            post_kopi = dict(ny_post)
            post_kopi["id"] = nyt_id
            friske.insert(0, post_kopi)
        _gh_skriv_direkte(tok, repo, friske, sha, fil_sti, lokal_sti)


def _vis_groen_bekraeftelse(msg):
    st.markdown(
        f"""
        <div style="background-color:#16a34a;color:#ffffff;padding:12px 16px;
        border-radius:8px;font-weight:700;text-align:center;margin:8px 0;">
        {msg}
        </div>
        """,
        unsafe_allow_html=True,
    )


def hent_alle_kuponer():
    bruger_id = _aktiv_bruger_id()
    if not bruger_id:
        return []
    cache_key = f"kupon_ram_cache_{bruger_id}"
    sha_key = f"kupon_sha_{bruger_id}"
    if cache_key not in st.session_state:
        gh_sti, lokal_sti = _bruger_stier(bruger_id)
        tok, repo = _gh_cfg()
        raekker, sha = _gh_laes_direkte(tok, repo, gh_sti, lokal_sti)
        st.session_state[cache_key] = raekker
        st.session_state[sha_key] = sha
    return st.session_state[cache_key]


def gem_kupon_i_historik(*args, **kwargs):
    nu = time.time()
    if nu - float(st.session_state.get("_sidste_gem_tid", 0.0)) < 1.5:
        if msg := st.session_state.get("sidste_gem_ok"):
            _vis_groen_bekraeftelse(msg)
        vis_bookmaker_henvisning()
        return True
    st.session_state["_sidste_gem_tid"] = nu

    bruger_id = _aktiv_bruger_id() or "standard"
    st.session_state["aktiv_bruger_id"] = bruger_id
    gh_sti, lokal_sti = _bruger_stier(bruger_id)

    kilde, kampe, tal = "Scanner", [], []
    for a in args:
        if isinstance(a, (list, tuple)) and a:
            kampe = list(a)
        elif isinstance(a, (int, float)):
            tal.append(float(a))
        elif isinstance(a, str) and a.strip():
            kilde = a.strip()
    kampe = kwargs.get("kampe") or kwargs.get("valg") or kampe
    odds = round(float(kwargs.get("odds") or kwargs.get("total_odds") or next(iter(tal), 1.0)), 2)
    indsats = float(kwargs.get("indsats") or (tal[-1] if len(tal) >= 2 and tal[-1] >= 10 else 100.0))
    dato = _dansk_tid()

    raekker = list(hent_alle_kuponer())
    nyt_id = max([int(r.get("id", 0)) for r in raekker], default=0) + 1
    ny_post = {
        "id": nyt_id,
        "dato": dato,
        "kilde": kilde,
        "kampe": f"{len(kampe)} kampe ({dato})",
        "detaljer": json.dumps(kampe, ensure_ascii=False),
        "odds": odds,
        "indsats": indsats,
        "mulig_gevinst": round(odds * indsats, 2),
        "status": "[AFVENTER]",
    }
    raekker.insert(0, ny_post)
    _lokal_skriv(raekker, lokal_sti)
    st.session_state[f"kupon_ram_cache_{bruger_id}"] = raekker

    tok, repo = _gh_cfg()
    if tok:
        t = threading.Thread(
            target=_baggrunds_sync,
            args=(tok, repo, ny_post, None, gh_sti, lokal_sti),
            daemon=True,
        )
        t.start()

    msg = f"✅ GEMT I HISTORIK – {len(kampe)} kampe @ {odds} (Cloud ☁️)"
    st.session_state["sidste_gem_ok"] = msg
    _vis_groen_bekraeftelse(msg)
    st.toast(msg, icon="✅")
    vis_bookmaker_henvisning(kampe, genkendt_bm=kilde, key_prefix=f"bm_{nyt_id}")
    return True


def slet_kupon(kupon_id):
    bruger_id = _aktiv_bruger_id()
    if not bruger_id:
        return False
    gh_sti, lokal_sti = _bruger_stier(bruger_id)
    raekker = list(hent_alle_kuponer())
    ny = [r for r in raekker if int(r.get("id", -1)) != int(kupon_id)]
    _lokal_skriv(ny, lokal_sti)
    st.session_state[f"kupon_ram_cache_{bruger_id}"] = ny
    tok, repo = _gh_cfg()
    if tok:
        t = threading.Thread(
            target=_baggrunds_sync,
            args=(tok, repo, None, kupon_id, gh_sti, lokal_sti),
            daemon=True,
        )
        t.start()
    return True


gem_kupon = gem_kupon_i_historik
gem_spil = gem_kupon_i_historik
hent_spil = hent_alle_kuponer
