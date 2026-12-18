import json
import streamlit as st
import streamlit.components.v1 as components

_P = chr(46)

BOOKMAKERE = {
    "Bet365": "https://www" + _P + "bet365" + _P + "dk",
    "Unibet": "https://www" + _P + "unibet" + _P + "dk/betting/sports/home",
    "Danske Spil": "https://danskespil" + _P + "dk/oddset",
    "NordicBet": "https://www" + _P + "nordicbet" + _P + "dk/betting",
    "Betano": "https://www" + _P + "betano" + _P + "dk",
    "Expekt": "https://www" + _P + "expekt" + _P + "dk/sport",
}


def _find_url(navn):
    for k, url in BOOKMAKERE.items():
        if k.lower() in str(navn).lower():
            return url
    return "https://www" + _P + "google" + _P + "dk/search?q=" + str(navn).replace(" ", "+")


def _byg_liste(top_bm=None, genkendt_bm=None):
    liste = []
    if top_bm:
        liste.extend(top_bm)
    if genkendt_bm:
        for b in BOOKMAKERE:
            if b.lower() in str(genkendt_bm).lower() and b not in liste:
                liste.insert(0, b)
    for b in BOOKMAKERE:
        if not any(b.lower() in eks.lower() for eks in liste):
            liste.append(b)
    return liste


def formater_kupon_tekst(kampe):
    linjer = []
    for k in kampe:
        kamp = k.get("kamp") or f"{k.get('hjemme', '')} - {k.get('ude', '')}".strip(" -")
        spil = k.get("spil") or k.get("valg") or ""
        odds = k.get("odds")
        odds_str = f" @ {odds}" if odds else ""
        linjer.append(f"{kamp} | {spil}{odds_str}".strip())
    return "\n".join(linjer)


def vis_bookmaker_henvisning(kampe, top_bm=None, genkendt_bm=None, key_prefix="bm"):
    if not kampe:
        return
    st.markdown("---")
    svar = st.radio(
        "Vil du henvises til en bookmaker for at spille kuponen?",
        ["Nej tak", "Ja, vaelg bookmaker"],
        horizontal=True,
        key=f"{key_prefix}_svar",
    )
    if svar != "Ja, vaelg bookmaker":
        return

    sider = _byg_liste(top_bm=top_bm, genkendt_bm=genkendt_bm)
    valgt = st.selectbox(
        "Vaelg den side du vil spille paa:",
        sider,
        key=f"{key_prefix}_valg",
    )
    url = _find_url(valgt)
    tekst = formater_kupon_tekst(kampe)

    html = f"""
    <button id="b_{key_prefix}" style="
      width:100%;padding:12px 16px;border:none;border-radius:10px;
      background:#16a34a;color:#fff;font-weight:700;font-size:15px;
      cursor:pointer;"></button>
    <script>
      const b = document.getElementById("b_{key_prefix}");
      const txt = {json.dumps(tekst)};
      const url = {json.dumps(url)};
      b.textContent = {json.dumps(f"Kopier rettet kupon & aabn {valgt}")};
      b.onclick = async () => {{
        try {{ await navigator.clipboard.writeText(txt); }} catch (e) {{}}
        b.textContent = "Kopieret! Aabner...";
        window.open(url, "_blank", "noopener");
      }};
    </script>
    """
    components.html(html, height=54)
