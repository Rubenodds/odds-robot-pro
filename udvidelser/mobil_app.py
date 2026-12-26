import streamlit as st
import streamlit.components.v1 as components

try:
    from udvidelser.marked_motor import vis_live_afvigelse_scanner
except Exception:
    vis_live_afvigelse_scanner = None

try:
    from udvidelser.skyggelog_statistik import vis_skyggelog_statistik
except Exception:
    vis_skyggelog_statistik = None

FANE_TITEL = "📱 5. Mobil App & Deling"
VIS_SKYGGELOG_STATISTIK = True
_P = chr(46)


def _er_web_admin():
    try:
        val = str(st.query_params.get("admin", "")).strip().lower()
        return val in ("1", "true", "ja")
    except Exception:
        return False


def _indsaet_pwa_og_skjul_fane5():
    er_admin = "true" if _er_web_admin() else "false"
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

            if (!{er_admin}) {{
                const skjul = () => {{
                    doc.querySelectorAll('button, label, div[role="tab"]').forEach(el => {{
                        const txt = (el.innerText || el.textContent || '').trim();
                        if (txt.includes('5. Mobil App') && el.children.length <= 2) {{
                            el.style.setProperty('display', 'none', 'important');
                        }}
                    }});
                }};
                skjul();
                const obs = new MutationObserver(skjul);
                obs.observe(doc.body, {{ childList: true, subtree: true }});
            }}
        }})();
        </script>
        """,
        height=0,
        width=0,
    )


def vis_modul():
    _indsaet_pwa_og_skjul_fane5()
    if not _er_web_admin():
        return

    st.subheader("📲 Del Odds Robot Pro som Mobil App")
    st.caption("Kun synlig for dig via admin-link. Andre ser kun Fane 1–4.")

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

    if VIS_SKYGGELOG_STATISTIK and vis_skyggelog_statistik is not None:
        st.markdown("---")
        vis_skyggelog_statistik()

    if vis_live_afvigelse_scanner is not None:
        st.markdown("---")
        vis_live_afvigelse_scanner(key_prefix="mobil_afv")

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("⚡ Ryd RAM-cache nu", use_container_width=True, key="btn_clear_ram"):
            st.cache_data.clear()
            for k in list(st.session_state.keys()):
                if not k.startswith(("kupon_ram_cache", "kupon_sha")) and k != "aktiv_bruger_id":
                    st.session_state.pop(k, None)
            st.success("✅ RAM-cache er nulstillet!")
            st.rerun()

    with c2:
        reboot_url = f"https://share{_P}streamlit{_P}io/"
        st.link_button("🌐 Åbn Streamlit Cloud", reboot_url, use_container_width=True)


_indsaet_pwa_og_skjul_fane5()
