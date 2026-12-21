import requests
import streamlit as st

_P = chr(46)
_ESPN = f"https://site{_P}api{_P}espn{_P}com/apis/site/v2/sports/soccer"

def _form_ppg(form_str):
    f = "".join(c for c in str(form_str or "").upper() if c in ("W", "D", "L"))[:5]
    return round((f.count("W") * 3 + f.count("D")) / len(f), 2) if f else None

@st.cache_data(ttl=21600, show_spinner=False)
def hent_hjemme_ude_tendens_v2(slug, team_id, er_hjemme):
    if not slug or not team_id:
        return {"n": 0, "ppg": None, "pct_1h": None, "pct_2h": None, "kontrast": ""}
    try:
        r = requests.get(f"{_ESPN}/{slug}/teams/{team_id}/schedule", timeout=5)
        if r.status_code != 200:
            return {"n": 0, "ppg": None, "pct_1h": None, "pct_2h": None, "kontrast": ""}
        alle_pt, rolle_pt, n_ht, m1h, o15_2h = [], [], 0, 0, 0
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
            ls1, ls2 = mig.get("linescores") or [], mod.get("linescores") or []
            if ls1 and ls2:
                n_ht += 1
                g1 = int(float(ls1[0].get("value") or 0)) + int(float(ls2[0].get("value") or 0))
                g2 = (s_mig + s_mod) - g1
                if g1 >= 1:
                    m1h += 1
                if g2 >= 2:
                    o15_2h += 1
        ppg_r = round(sum(rolle_pt) / len(rolle_pt), 2) if rolle_pt else None
        ppg_a = round(sum(alle_pt) / len(alle_pt), 2) if alle_pt else None
        diff = round(ppg_r - ppg_a, 2) if (ppg_r is not None and ppg_a is not None) else 0.0
        kontrast = f"+{diff} PPG stærkere {'hjemme' if er_hjemme else 'ude'}" if diff >= 0.35 else (f"{diff} PPG svagere {'hjemme' if er_hjemme else 'ude'}" if diff <= -0.35 else ("Stabil form" if ppg_r is not None else ""))
        return {"n": len(rolle_pt), "ppg": ppg_r, "pct_1h": round((m1h / n_ht) * 100) if n_ht else None, "pct_2h": round((o15_2h / n_ht) * 100) if n_ht else None, "kontrast": kontrast}
    except Exception:
        return {"n": 0, "ppg": None, "pct_1h": None, "pct_2h": None, "kontrast": ""}

def vis_dybde_kort(ctx, hj, ud):
    trup = ctx.get("trup_info") or {}
    h_t, u_t = ctx.get("hj_tendens") or {}, ctx.get("ud_tendens") or {}
    h_ppg = h_t.get("ppg") if h_t.get("ppg") is not None else _form_ppg(ctx.get("hj_form"))
    u_ppg = u_t.get("ppg") if u_t.get("ppg") is not None else _form_ppg(ctx.get("ud_form"))
    h_1h = f"{h_t['pct_1h']}%" if h_t.get("pct_1h") is not None else "Ingen 1H-data"
    u_1h = f"{u_t['pct_1h']}%" if u_t.get("pct_1h") is not None else "Ingen 1H-data"
    with st.expander(f"📊 Trup, Opstilling & Hjemme/Ude-form: {hj} vs {ud}", expanded=False):
        c1, c2 = st.columns(2)
        c1.metric(f"{hj} (Hjemme)", f"{h_ppg if h_ppg is not None else '-'} PPG", f"{h_t.get('kontrast') or 'Seneste 5 kampe'} | 1H: {h_1h}")
        c2.metric(f"{ud} (Ude)", f"{u_ppg if u_ppg is not None else '-'} PPG", f"{u_t.get('kontrast') or 'Seneste 5 kampe'} | 1H: {u_1h}")
        st.caption(f"Opstillingsstatus: {trup.get('opstilling_type', 'Ukendt')}")
        for hold, spillere in (trup.get("opstilling") or {}).items():
            st.write(f"**{hold}:** {', '.join(spillere)}")
        for hold, sk in (trup.get("skader_detaljer") or {}).items():
            if sk:
                st.warning(f"Skader/fravær {hold}: {', '.join(sk)}")
