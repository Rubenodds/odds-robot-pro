import requests
import streamlit as st

_P = chr(46)
_ESPN = f"https://site{_P}api{_P}espn{_P}com/apis/site/v2/sports/soccer"

@st.cache_data(ttl=21600, show_spinner=False)
def hent_hjemme_ude_tendens(slug, team_id, er_hjemme):
    if not slug or not team_id:
        return {"n": 0, "ppg": 0.0, "pct_1h": 0, "pct_2h": 0, "kontrast": ""}
    try:
        r = requests.get(f"{_ESPN}/{slug}/teams/{team_id}/schedule", timeout=5)
        if r.status_code != 200:
            return {"n": 0, "ppg": 0.0, "pct_1h": 0, "pct_2h": 0, "kontrast": ""}
        alle_pt, rolle_pt, n, m1h, o15_2h = [], [], 0, 0, 0
        for ev in (r.json().get("events") or []):
            comp = (ev.get("competitions") or [{}])[0]
            if not (comp.get("status") or {}).get("type", {}).get("completed"):
                continue
            cs = comp.get("competitors") or []
            mig = next((c for c in cs if str((c.get("team") or {}).get("id")) == str(team_id)), None)
            mod = next((c for c in cs if str((c.get("team") or {}).get("id")) != str(team_id)), None)
            if not mig or not mod:
                continue
            s_mig, s_mod = int(float(mig.get("score") or 0)), int(float(mod.get("score") or 0))
            pt = 3 if s_mig > s_mod else (1 if s_mig == s_mod else 0)
            alle_pt.append(pt)
            if (mig.get("homeAway") == "home") != er_hjemme:
                continue
            rolle_pt.append(pt)
            n += 1
            ls1 = mig.get("linescores") or []
            ls2 = mod.get("linescores") or []
            if ls1 and ls2:
                g1 = int(float(ls1[0].get("value") or 0)) + int(float(ls2[0].get("value") or 0))
                g2 = (s_mig + s_mod) - g1
                if g1 >= 1:
                    m1h += 1
                if g2 >= 2:
                    o15_2h += 1
        ppg_rolle = round(sum(rolle_pt) / len(rolle_pt), 2) if rolle_pt else 0.0
        ppg_alle = round(sum(alle_pt) / len(alle_pt), 2) if alle_pt else 0.0
        diff = round(ppg_rolle - ppg_alle, 2)
        kontrast = f"+{diff} PPG stærkere {'hjemme' if er_hjemme else 'ude'}" if diff >= 0.35 else (f"{diff} PPG svagere {'hjemme' if er_hjemme else 'ude'}" if diff <= -0.35 else "Stabil form")
        return {"n": n, "ppg": ppg_rolle, "pct_1h": round((m1h / n) * 100) if n else 0, "pct_2h": round((o15_2h / n) * 100) if n else 0, "kontrast": kontrast}
    except Exception:
        return {"n": 0, "ppg": 0.0, "pct_1h": 0, "pct_2h": 0, "kontrast": ""}

def vis_dybde_kort(ctx, hj, ud):
    trup = ctx.get("trup_info") or {}
    h_t = ctx.get("hj_tendens") or {}
    u_t = ctx.get("ud_tendens") or {}
    with st.expander(f"📊 Trup, Opstilling & Hjemme/Ude-form: {hj} vs {ud}", expanded=False):
        c1, c2 = st.columns(2)
        c1.metric(f"{hj} (Hjemme)", f"{h_t.get('ppg', 0)} PPG", f"{h_t.get('kontrast', '')} | 1H: {h_t.get('pct_1h', 0)}%")
        c2.metric(f"{ud} (Ude)", f"{u_t.get('ppg', 0)} PPG", f"{u_t.get('kontrast', '')} | 1H: {u_t.get('pct_1h', 0)}%")
        st.caption(f"Opstillingsstatus: {trup.get('opstilling_type', 'Ukendt')}")
        for hold, spillere in (trup.get("opstilling") or {}).items():
            st.write(f"**{hold}:** {', '.join(spillere)}")
        for hold, sk in (trup.get("skader_detaljer") or {}).items():
            if sk:
                st.warning(f"Skader/fravær {hold}: {', '.join(sk)}")
