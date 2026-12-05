import datetime
import json
from collections import defaultdict
import streamlit as st
from historik.gem_data import hent_alle_kuponer, _gh_laes, _gh_skriv, _gh_cfg

try:
    from historik.regnskab_detaljer import vis_maaned_og_sport
except Exception:
    def vis_maaned_og_sport(_):
        pass

try:
    from historik.kamp_hukommelse import laes_hukommelse, gem_hukommelse
    from historik.auto_afgoer import _hent_dato_kampe, vurd_ben
    _AUTO_OK, _AUTO_FEJL = True, ""
except Exception as _e:
    _AUTO_OK, _AUTO_FEJL = False, str(_e)

def _formater_ben(item):
    if isinstance(item, dict):
        hj = item.get("hj") or item.get("hjemme") or ""
        ud = item.get("ud") or item.get("ude") or ""
        kombi = ", ".join(item.get("kombinationer") or []) or item.get("spil") or ""
        odds = item.get("b365") or item.get("odds") or ""
        return f"{hj} - {ud} ({kombi}){f' @ {odds}' if odds else ''}".strip()
    return str(item or "").strip()

def _dato_span(dato_txt):
    try:
        d = datetime.datetime.strptime(str(dato_txt)[:10], "%d-%m-%Y").date()
        return f"{d.strftime('%Y%m%d')}-{(d + datetime.timedelta(days=2)).strftime('%Y%m%d')}"
    except Exception:
        nu = datetime.date.today()
        return f"{(nu - datetime.timedelta(days=3)).strftime('%Y%m%d')}-{nu.strftime('%Y%m%d')}"

def _auto_tjek_afventende(raekker):
    if not _AUTO_OK:
        return raekker
    afv = [r for r in raekker if r.get("status") == "[AFVENTER]"]
    if not afv:
        return raekker
    huk, ny_huk, opd = laes_hukommelse(), [False], 0
    res_liste = list(huk.values())
    for sp in {_dato_span(r.get("dato")) for r in afv}:
        res_liste.extend(_hent_dato_kampe(sp))
    for r in afv:
        raw = r.get("detaljer") or r.get("kampe")
        try:
            ben = json.loads(raw) if isinstance(raw, str) and raw.startswith("[") else [raw]
        except Exception:
            ben = [raw]
        udf = [vurd_ben(_formater_ben(b), res_liste, huk, ny_huk) for b in ben]
        if any(u is False for u in udf):
            r["status"] = "TABT"
            opd += 1
        elif udf and all(u is True for u in udf):
            r["status"] = "VUNDET"
            opd += 1
    if ny_huk[0]:
        gem_hukommelse(huk)
    if opd > 0:
        st.session_state["kupon_ram_cache"] = raekker
        _, sha = _gh_laes()
        _gh_skriv(raekker, sha)
        st.toast(f"🏁 {opd} kupon(er) automatisk afgjort!", icon="✅")
    return raekker

def _handling(kid, valg):
    raekker = list(hent_alle_kuponer())
    ny = {"✅ Vundet": "VUNDET", "❌ Tabt": "TABT", "⏳ Afventer": "[AFVENTER]"}.get(valg)
    if valg == "🗑️ Slet":
        raekker = [r for r in raekker if int(r.get("id", -1)) != int(kid)]
    elif ny:
        for r in raekker:
            if int(r.get("id", -1)) == int(kid):
                r["status"] = ny
    st.session_state["kupon_ram_cache"] = raekker
    _, sha = _gh_laes()
    _gh_skriv(raekker, sha)

def _tegn_kuponer(liste_r, prefix):
    if not liste_r:
        st.caption("Ingen kuponer her endnu.")
        return
    dage = defaultdict(list)
    for r in liste_r:
        dage[str(r.get("dato", "Ukendt"))[:10]].append(r)
    valgm = ["✅ Vundet", "❌ Tabt", "⏳ Afventer"]
    idx_map = {"VUNDET": 0, "TABT": 1, "[AFVENTER]": 2}
    for dag, kuponer in dage.items():
        with st.expander(f"📁 {dag} ({len(kuponer)} kupon{'er' if len(kuponer) != 1 else ''})", expanded=False):
            for r in kuponer:
                kid = r["id"]
                st_ikon = {"VUNDET": "✅", "TABT": "❌"}.get(r.get("status"), "⏳")
                st.markdown(f"**{st_ikon} Kupon #{kid}** • Odds **{r.get('odds')}** • Indsats **{r.get('indsats', 100):.0f} kr.** • Gevinst **{r.get('mulig_gevinst')} kr.**")
                raw = r.get("detaljer") or r.get("kampe")
                try:
                    kampe = json.loads(raw) if isinstance(raw, str) and raw.startswith("[") else [raw]
                except Exception:
                    kampe = [raw]
                for k in kampe:
                    st.caption(f"⚽ {_formater_ben(k)}")
                c1, c2, c3 = st.columns((2, 1, 1))
                valg = c1.selectbox("Status", valgm, index=idx_map.get(r.get("status"), 2), key=f"s_{prefix}_{kid}", label_visibility="collapsed")
                if c2.button("Gem", key=f"b_{prefix}_{kid}", use_container_width=True):
                    _handling(kid, valg)
                    st.rerun()
                if c3.button("🗑️ Slet", key=f"del_{prefix}_{kid}", use_container_width=True):
                    _handling(kid, "🗑️ Slet")
                    st.rerun()
                st.divider()

def vis_regnskab():
    tok, _ = _gh_cfg()
    if not tok:
        st.warning("⚠️ Mangler GitHub-token i Secrets")
    if not _AUTO_OK:
        st.warning(f"⚠️ Auto-afgørelse: {_AUTO_FEJL}")
    raekker = _auto_tjek_afventende(list(hent_alle_kuponer()))
    if not raekker:
        st.info("Ingen gemte kuponer endnu.")
        return
    aar_liste = sorted({str(r.get("dato", ""))[6:10] for r in raekker if len(str(r.get("dato", ""))) >= 10}, reverse=True)
    aktuelt_aar = str(datetime.date.today().year)
    if aktuelt_aar not in aar_liste:
        aar_liste.insert(0, aktuelt_aar)
    c_aar, c_btn = st.columns((3, 1))
    valgt_aar = c_aar.selectbox("📅 Regnskabsår", aar_liste + ["Alle år (Total)"], index=0, key="regnskab_aar", label_visibility="collapsed")
    if c_btn.button("🔄 Tjek", key="btn_synk_cloud", use_container_width=True):
        st.cache_data.clear()
        st.session_state.pop("kupon_ram_cache", None)
        st.rerun()
    filtreret = raekker if valgt_aar.startswith("Alle") else [r for r in raekker if str(r.get("dato", ""))[6:10] == valgt_aar]
    afg = [r for r in filtreret if r.get("status") in ("VUNDET", "TABT")]
    vun = [r for r in afg if r.get("status") == "VUNDET"]
    tab = [r for r in afg if r.get("status") == "TABT"]
    oms = sum(float(r.get("indsats", 100)) for r in afg)
    udb = sum(float(r.get("mulig_gevinst", 0)) for r in vun)
    m1, m2, m3 = st.columns(3)
    m1.metric("💰 Netto", f"{udb - oms:+.0f} kr.", f"Indsats: {oms:.0f} kr.")
    m2.metric("🎯 Hitrate", f"{(len(vun)/len(afg)*100 if afg else 0):.1f}%", f"Udbetalt: {udb:.0f} kr.")
    m3.metric("📈 Tilbagebetaling", f"{(udb/oms*100 if oms else 0):.1f}%")
    k1, k2, k3 = st.columns(3)
    k1.metric("🎟️ Spillede", f"{len(filtreret)} stk.", f"{len(afg)} afgjort")
    k2.metric("✅ Vundne", f"{len(vun)} stk.")
    k3.metric("❌ Tabte", f"{len(tab)} stk.")
    vis_maaned_og_sport(filtreret)
    f1, f2, f3 = st.tabs(["⏳ Afventer", "✅ Afgjorte", "🗂️ Alle"])
    with f1:
        _tegn_kuponer([r for r in filtreret if r.get("status") == "[AFVENTER]"], "afv")
    with f2:
        _tegn_kuponer(afg, "afg")
    with f3:
        _tegn_kuponer(filtreret, "all")
