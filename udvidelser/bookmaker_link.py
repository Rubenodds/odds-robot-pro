import streamlit as st
import streamlit.components.v1 as components

_P = chr(46)

BOOKMAKERE = {
    "Bet365": f"https://www{_P}bet365{_P}dk/",
    "Danske Spil": f"https://danskespil{_P}dk/oddset",
    "Unibet": f"https://www{_P}unibet{_P}dk/betting",
    "Betano": f"https://www{_P}betano{_P}dk/",
}

def _kopier_js(tekst, knap_id):
    safe = str(tekst or "").replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$")
    components.html(
        f"""
        <button id="{knap_id}" style="width:100%;padding:8px 12px;border-radius:8px;
        border:1px solid #334155;background:#1e293b;color:#f8fafc;font-weight:600;
        font-size:14px;cursor:pointer;">📋 Kopier spil</button>
        <script>
        document.getElementById("{knap_id}").onclick = function() {{
            navigator.clipboard.writeText(`{safe}`);
            this.innerText = "✅ Kopieret!";
            this.style.background = "#16a34a";
        }};
        </script>
        """,
        height=44,
    )

def vis_bookmaker_genvej(kamp_navn, spil_tekst, uid="bm"):
    valgt = st.selectbox(
        "Bookmaker",
        list(BOOKMAKERE.keys()),
        index=list(BOOKMAKERE.keys()).index(st.session_state.get("foretrukken_bm", "Bet365")),
        key=f"bm_sel_{uid}",
        label_visibility="collapsed",
    )
    st.session_state["foretrukken_bm"] = valgt
    url = BOOKMAKERE[valgt]
    kopi_txt = f"{kamp_navn} | {spil_tekst}".strip(" |")

    c1, c2 = st.columns(2)
    with c1:
        _kopier_js(kopi_txt, f"btn_cp_{uid}")
    with c2:
        st.link_button(f"🔗 Åbn {valgt}", url, use_container_width=True)
