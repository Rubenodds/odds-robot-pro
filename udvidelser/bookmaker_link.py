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


def _udtraek_sider(kampe, genkendt_bm=None):
    b365, k1, k2 = 1.0, 1.0, 1.0
    k1_n, k2_n = "", ""
    har_odds = False

    for k in kampe:
        if k.get("b365"):
            har_odds = True
            b365 *= float(k.get("b365", 1.0))
            k1 *= float(k.get("konk1", 1.0))
            k2 *= float(k.get("konk2", 1.0))
            k1_n = k.get("konk1_navn") or k1_n
            k2_n = k.get("konk2_navn") or k2_n

    liste = []
    if har_odds:
        par = [("Bet365", round(b365, 2))]
        if k1_n:
            par.append((k1_n, round(k1, 2)))
        if k2_n:
            par.append((k2_n, round(k2, 2)))
        par.sort(key=lambda x: x[1], reverse=True)
        for i, (navn, samlet) in enumerate(par):
            tag = " (Bedste odds)" if i == 0 else ""
            liste.append(f"{navn} @ {samlet}{tag}")

    if genkendt_bm:
        for b in BOOKMAKERE:
            if b.lower() in str(genkendt_bm).lower() and not any(b in x for x in liste):
                liste.insert(0, b)

    for b in BOOKMAKERE:
        if not any(b.lower() in x.lower() for x in liste):
            liste.append(b)
    return liste


def _formater_tekst(kampe):
    linjer = []
    for k in kampe:
        kamp = k.get("kamp") or f"{k.get('hjemme', '')} - {k.get('ude', '')}".strip(" -")
        spil = k.get("valg") or k.get("spil") or ""
        odds = k.get("b365") or k.get("odds")
        linjer.append(f"{kamp} | {spil}" + (f" @ {odds}" if odds else ""))
    return "\n".join(linjer)


def vis_bookmaker_henvisning(kampe, genkendt_bm=None, key_prefix="bm"):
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

    valgt = st.selectbox(
        "Hvilken side vil du spille paa?",
        _udtraek_sider(kampe, genkendt_bm=genkendt_bm),
        key=f"{key_prefix}_valg",
    )
    url = _find_url(valgt)
    tekst = _formater_tekst(kampe)
    navn_rent = valgt.split(" @")[0]

    html = f"""
    <button id="b_{key_prefix}" style="
      width:100%;padding:12px 16px;border:none;border-radius:10px;
      background:#16a34a;color:#fff;font-weight:700;font-size:15px;
      cursor:pointer;"></button>
    <script>
      const b = document.getElementById("b_{key_prefix}");
      const txt = {json.dumps(tekst)};
      const url = {json.dumps(url)};
      b.textContent = {json.dumps(f"Kopier kupon & aabn {navn_rent}")};
      b.onclick = async () => {{
        try {{ await navigator.clipboard.writeText(txt); }} catch (e) {{}}
        b.textContent = "Kopieret! Aabner...";
        window.open(url, "_blank", "noopener");
      }};
    </script>
    """
    components.html(html, height=54)
