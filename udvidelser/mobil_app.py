import json
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

try:
    from udvidelser.marked_motor import vis_live_afvigelse_scanner
except Exception:
    vis_live_afvigelse_scanner = None

_SKYGGELOG_FEJL = ""
try:
    from udvidelser.skyggelog_statistik import vis_skyggelog_statistik
except Exception as fejl:
    vis_skyggelog_statistik = None
    _SKYGGELOG_FEJL = f"{type(fejl).__name__}: {fejl}"

FANE_TITEL = "📱 5. Mobil App & Deling"
VIS_SKYGGELOG_STATISTIK = True
_P = chr(46)

def _er_web_admin():
    try:
        val = str(st.query_params.get("admin", "")).strip().lower()
        if val in ("1", "true", "ja"):
            st.session_state["er_web_admin"] = True
            return True
    except Exception:
        pass
    return bool(st.session_state.get("er_web_admin", False))

def _indsaet_pwa_meta():
    svg_host = f"www{_P}w3{_P}org"
    components.html(
        f"""
        <script>
        (function() {{
            const doc = window.parent.document;
            const head = doc.head;
            if (!head.querySelector('meta[name="apple-mobile-web-app-capable"]')) {{
                const m1 = doc.createElement('meta');
                m1.name = 'apple-mobile-web-app-capable';
                m1.content = 'yes';
                head.appendChild(m1);

                const m2 = doc.createElement('meta');
                m2.name = 'apple-mobile-web-app-status-bar-style';
                m2.content = 'black-translucent';
                head.appendChild(m2);

                const m3 = doc.createElement('meta');
                m3.name = 'apple-mobile-web-app-title';
                m3.content = 'Odds Robot Pro';
                head.appendChild(m3);

                const svgIcon = "data:image/svg+xml," + encodeURIComponent(
                    '<svg xmlns="http://{svg_host}/2000/svg" viewBox="0 0 180 180">' +
                    '<rect width="180" height="180" rx="40" fill="#0f172a"/>' +
                    '<text x="90" y="118" font-size="96" text-anchor="middle">🤖</text>' +
                    '</svg>'
                );
                const link = doc.createElement('link');
                link.rel = 'apple-touch-icon';
                link.href = svgIcon;
                head.appendChild(link);
            }}
        }})();
        </script>
        """,
        height=0,
        width=0,
    )

def _vis_direkte_skyggelog_fallback():
    sti = Path("historik") / ("skyggelog_forslag" + _P + "jsonl")
    st.subheader("Hvad hvis du havde spillet alle forslag (1 enhed pr. spil)")
    if _SKYGGELOG_FEJL:
        st.warning(f"Import af skyggelog_statistik fejlede: {_SKYGGELOG_FEJL}")
    if not sti.exists():
        st.info("Filen historik/skyggelog_forslag.jsonl blev ikke fundet.")
        return
    poster = []
    with sti.open("r", encoding="utf-8") as fh:
        for linje in fh:
            tekst = linje.strip()
            if not tekst:
                continue
            try:
                obj = json.loads(tekst)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                poster.append(obj)
    afventer = sum(1 for p in poster if p.get("status") == "afventer")
    vandt = sum(1 for p in poster if p.get("status") == "vandt")
    tabt = sum(1 for p in poster if p.get("status") == "tabt")
    st.info(
        f"Logget i alt: {len(poster)} | Vandt: {vandt} | Tabt: {tabt} | Afventer: {afventer}"
    )

def vis_modul():
    _indsaet_pwa_meta()

    if VIS_SKYGGELOG_STATISTIK:
        if vis_skyggelog_statistik is not None:
            try:
                vis_skyggelog_statistik()
            except Exception as fejl:
                st.error(f"Fejl i vis_skyggelog_statistik: {type(fejl).__name__}: {fejl}")
                _vis_direkte_skyggelog_fallback()
        else:
            _vis_direkte_skyggelog_fallback()

    if not _er_web_admin():
        return

    st.markdown("---")
    st.subheader("📲 Del Odds Robot Pro som Mobil App")
    st.caption("Admin-værktøjer (kun synlige via ?admin=1).")

    app_url = f"https://a4fvsw9j8o{_P}streamlit{_P}app"
    st.markdown("### 🔗 1. Kopier og send dette link")
    st.code(app_url, language=None)

    st.markdown("### 📱 2. Sådan får de den ned på telefonen")
    st.info(
        "**iPhone (Safari):**\n"
        "1. Åbn linket i Safari.\n"
        "2. Tryk på **Del-ikonet** (firkanten med pil op ⬆️) nederst.\n"
        "3. Vælg **Føj til hjemmeskærm** -> **Tilføj**.\n\n"
        "**Android (Chrome):**\n"
        "1. Åbn linket i Chrome.\n"
        "2. Tryk på de **tre prikker (⋮)** øverst til højre.\n"
        "3. Vælg **Føj til startskærm** / **Installer app**."
    )

    if vis_live_afvigelse_scanner is not None:
        st.markdown("---")
        vis_live_afvigelse_scanner(key_prefix="mobil_afv")

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("⚡ Ryd RAM-cache nu", use_container_width=True, key="btn_clear_ram"):
            st.cache_data.clear()
            for k in list(st.session_state.keys()):
                if not k.startswith(("kupon_ram_cache", "kupon_sha")) and k not in (
                    "aktiv_bruger_id",
                    "er_web_admin",
                ):
                    st.session_state.pop(k, None)
            st.success("✅ RAM-cache er nulstillet!")
            st.rerun()

    with c2:
        reboot_url = f"https://share{_P}streamlit{_P}io/"
        st.link_button("🌐 Åbn Streamlit Cloud", reboot_url, use_container_width=True)

_indsaet_pwa_meta()
