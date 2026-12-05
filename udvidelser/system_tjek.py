import ast
import os
import traceback
import streamlit as st

ADMIN_NOEGLE = "admin"


def _er_web_admin():
    try:
        val = str(st.query_params.get(ADMIN_NOEGLE, "")).strip().lower()
        return val in ("1", "true", "ja")
    except Exception:
        return False


def _scan_repo():
    rapport = []
    for rod, mapper, filer in os.walk("."):
        mapper[:] = [m for m in mapper if not m.startswith(".") and m != "__pycache__"]
        for f in sorted(filer):
            if f.endswith(".py"):
                sti = os.path.join(rod, f).lstrip("./")
                try:
                    with open(sti, "r", encoding="utf-8") as fp:
                        kode = fp.read()
                    trae = ast.parse(kode)
                    funk = [n.name for n in trae.body if isinstance(n, ast.FunctionDef)]
                    rapport.append({"fil": sti, "tegn": len(kode), "funktioner": funk, "fejl": ""})
                except Exception as e:
                    rapport.append({"fil": sti, "tegn": 0, "funktioner": [], "fejl": str(e)})
    return rapport


def vis_system_tjek():
    if not _er_web_admin():
        return
    st.markdown(
        "<style>@media all and (display-mode: standalone) { .stExpander { display: none !important; } }</style>",
        unsafe_allow_html=True,
    )
    uid = len(traceback.extract_stack())
    with st.expander("🔧 Beta Systemtjek & Arkitektur-kort (Kun Web)", expanded=False):
        rapport = _scan_repo()
        for ff in [r for r in rapport if r["fejl"]]:
            st.error(f"Syntaksfejl i {ff['fil']}: {ff['fejl']}")

        c1, c2 = st.columns(2)
        h_test = c1.text_input("Hjemmehold", "Lens", key=f"sys_hj_{uid}")
        u_test = c2.text_input("Udehold", "Le Havre AC", key=f"sys_ud_{uid}")

        if st.button("🧪 Test dommer-kilder", key=f"btn_test_dommer_sys_{uid}"):
            try:
                from odds_motor import dommer_intelligens as di
                har_noegle = bool(st.secrets.get("FOOTBALL_DATA_KEY", ""))
                liste = di._hent_fd_dommere()
                samlet = di.hent_dommer(h_test, u_test)
                st.session_state["sys_dom_res"] = (
                    f"Nøgle fundet: {har_noegle} | Kampe med dommer: {len(liste)} | "
                    f"Match: '{samlet}' | Første 3: {liste[:3]}"
                )
            except Exception:
                st.session_state["sys_dom_res"] = traceback.format_exc()

        if "sys_dom_res" in st.session_state:
            st.info(st.session_state["sys_dom_res"])

        kort = "\n".join(f"- {r['fil']} ({r['tegn']}t): {', '.join(r['funktioner'])}" for r in rapport)
