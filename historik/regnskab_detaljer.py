from collections import defaultdict
import streamlit as st

def _finn_sport(r):
    txt = f"{r.get('kilde', '')} {r.get('detaljer', '')}".lower()
    if any(w in txt for w in ("nba", "euroleague", "basket", "lakers", "celtics", "point")):
        return "🏀 Basket"
    if any(w in txt for w in ("håndbold", "handball", "ehf", "aalborg", "gog", "flensburg")):
        return "🤾 Håndbold"
    if any(w in txt for w in ("nfl", "touchdown", "chiefs", "eagles", "ravens", "cowboys")):
        return "🏈 Amerikansk fodbold"
    return "⚽ Fodbold"

def vis_maaned_og_sport(filtreret):
    afg = [r for r in filtreret if r.get("status") in ("VUNDET", "TABT")]
    if not afg:
        return
    sp_grp = defaultdict(list)
    for r in afg:
        sp_grp[_finn_sport(r)].append(r)
    flere_sporter = len(sp_grp) > 1
    titel = "📅 Regnskab måned for måned & 🏆 Sportsgrene" if flere_sporter else "📅 Regnskab måned for måned"

    with st.expander(titel, expanded=True):
        mdr = defaultdict(list)
        for r in afg:
            d = str(r.get("dato", ""))
            mdr[d[3:10] if len(d) >= 10 else "Ukendt"].append(r)
        for m_navn in sorted(mdr.keys(), reverse=True):
            liste = mdr[m_navn]
            v = sum(1 for x in liste if x.get("status") == "VUNDET")
            oms = sum(float(x.get("indsats", 100)) for x in liste)
            udb = sum(float(x.get("mulig_gevinst", 0)) for x in liste if x.get("status") == "VUNDET")
            hit = (v / len(liste) * 100.0) if liste else 0.0
            st.caption(f"• **{m_navn}:** {v}/{len(liste)} vundet ({hit:.0f}%) • Netto: **{udb - oms:+.0f} kr.**")

        if flere_sporter:
            st.markdown("**🏆 Hitrate pr. sportsgren**")
            rangeret = sorted(sp_grp.items(), key=lambda kv: (sum(1 for x in kv[1] if x.get("status") == "VUNDET") / len(kv[1])), reverse=True)
            for sp_navn, liste in rangeret:
                v = sum(1 for x in liste if x.get("status") == "VUNDET")
                oms = sum(float(x.get("indsats", 100)) for x in liste)
                udb = sum(float(x.get("mulig_gevinst", 0)) for x in liste if x.get("status") == "VUNDET")
                hit = (v / len(liste) * 100.0) if liste else 0.0
                st.caption(f"• **{sp_navn}:** {hit:.1f}% hitrate ({v}/{len(liste)}) • Netto: **{udb - oms:+.0f} kr.**")
