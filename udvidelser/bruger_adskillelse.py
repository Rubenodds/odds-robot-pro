import hashlib
import json
import os
import re
import tempfile
import streamlit as st

_P = chr(46)
_ROD_MAPPE = os.path.join("historik", "brugere")
_TILLADT = re.compile(r"[^a-z0-9_-]+")


def rens_bruger_id(raw):
    tekst = str(raw or "").strip().lower()
    if not tekst:
        return ""
    tekst = _TILLADT.sub("_", tekst).strip("_-")
    return tekst[:32]


def bruger_filsti(bruger_id, rod_mappe=_ROD_MAPPE):
    ren = rens_bruger_id(bruger_id)
    if not ren:
        return None
    digest = hashlib.sha256(ren.encode("utf-8")).hexdigest()[:16]
    return os.path.join(rod_mappe, f"bruger_{digest}{_P}json")


def hent_aktiv_bruger():
    qp = ""
    try:
        qp = st.query_params.get("bruger", "")
        if isinstance(qp, list):
            qp = qp[0] if qp else ""
    except Exception:
        qp = ""
    session_val = st.session_state.get("aktiv_bruger_id", "")
    return rens_bruger_id(session_val or qp)


def saet_aktiv_bruger(bruger_id):
    ren = rens_bruger_id(bruger_id)
    st.session_state["aktiv_bruger_id"] = ren
    try:
        if ren:
            st.query_params["bruger"] = ren
        elif "bruger" in st.query_params:
            del st.query_params["bruger"]
    except Exception:
        pass
    return ren


def laes_bruger_kuponer(bruger_id, rod_mappe=_ROD_MAPPE):
    sti = bruger_filsti(bruger_id, rod_mappe=rod_mappe)
    if not sti or not os.path.exists(sti):
        return []
    try:
        with open(sti, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("kuponer"), list):
            return data["kuponer"]
        return []
    except (OSError, ValueError, TypeError):
        return []


def gem_bruger_kupon(bruger_id, kupon, rod_mappe=_ROD_MAPPE):
    ren = rens_bruger_id(bruger_id)
    sti = bruger_filsti(ren, rod_mappe=rod_mappe)
    if not sti or not isinstance(kupon, dict):
        return False
    os.makedirs(rod_mappe, exist_ok=True)
    eksisterende = laes_bruger_kuponer(ren, rod_mappe=rod_mappe)
    eksisterende.append(kupon)
    payload = {"bruger_id": ren, "kuponer": eksisterende}
    fd, tmp_sti = tempfile.mkstemp(dir=rod_mappe, prefix="tmp_", suffix=f"{_P}json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp_sti, sti)
        return True
    except OSError:
        if os.path.exists(tmp_sti):
            os.remove(tmp_sti)
        return False


def filtrer_raekker_til_bruger(raekker, bruger_id):
    ren = rens_bruger_id(bruger_id)
    if not ren:
        return []
    udvalgte = []
    for r in (raekker or []):
        if isinstance(r, dict) and rens_bruger_id(r.get("bruger_id")) == ren:
            udvalgte.append(r)
    return udvalgte


def vis_bruger_vaelger():
    nuvaerende = hent_aktiv_bruger()
    with st.expander(f"Brugerprofil ({nuvaerende or 'ikke valgt'})", expanded=False):
        indtastet = st.text_input(
            "Profil-id eller delingskode (a-z, 0-9, _ og -)",
            value=nuvaerende,
            key="bruger_vaelger_input",
        )
        c1, c2 = st.columns(2)
        if c1.button("Skift profil", key="bruger_vaelger_skift"):
            ny = saet_aktiv_bruger(indtastet)
            if ny:
                st.success(f"Aktiv profil: {ny}")
            else:
                st.warning("Indtast et gyldigt profil-id.")
        if c2.button("Nulstil profil", key="bruger_vaelger_nulstil"):
            saet_aktiv_bruger("")
            st.caption("Profil nulstillet.")
        if nuvaerende:
            antal = len(laes_bruger_kuponer(nuvaerende))
            st.caption(f"Gemte kuponer pa profilen: n={antal}")
    return hent_aktiv_bruger()
