import requests
import streamlit as st

_P = chr(46)
_ESPN = f"https://site{_P}api{_P}espn{_P}com/apis/site/v2/sports/soccer"
_MAKS_SUMMARY = 5


def _tal(raw):
    if isinstance(raw, dict):
        raw = raw.get("value", raw.get("displayValue"))
    if raw is None or raw == "":
        return None
    try:
        return int(float(raw))
    except (TypeError, ValueError):
        return None


def _form_ppg(form_str):
    f = "".join(c for c in str(form_str or "").upper() if c in ("W", "D", "L"))[:5]
    return round((f.count("W") * 3 + f.count("D")) / len(f), 2) if f else None


def _tom_tendens():
    return {
        "n": 0,
        "n_ht": 0,
        "ppg": None,
        "pct_1h": None,
        "pct_2h": None,
        "kontrast": "",
    }


def _formater_ht(t):
    n_ht = int(t.get("n_ht") or 0)
    p1 = t.get("pct_1h")
    p2 = t.get("pct_2h")
    if p1 is None and p2 is None:
        return "Ingen 1H/2H-data (n_ht=0)"
    s1 = f"{p1}%" if p1 is not None else "-"
    s2 = f"{p2}%" if p2 is not None else "-"
    stik = f"n_ht={n_ht}" if n_ht else "n_ht=?"
    return f"1H O0,5: {s1} | 2H O1,5: {s2} ({stik})"


@st.cache_data(ttl=86400, show_spinner=False)
def _hent_pause_maal_fra_summary(slug, event_id):
    if not slug or not event_id:
        return None
    try:
        r = requests.get(f"{_ESPN}/{slug}/summary", params={"event": str(event_id)}, timeout=4)
        if r.status_code != 200:
            return None
        header = r.json().get("header") or {}
        comp = (header.get("competitions") or [{}])[0]
        cs = comp.get("competitors") or []
        if len(cs) < 2:
            return None
        ls1 = cs[0].get("linescores") or []
        ls2 = cs[1].get("linescores") or []
        if not ls1 or not ls2:
            return None
        ht1 = _tal(ls1[0])
        ht2 = _tal(ls2[0])
        if ht1 is None or ht2 is None or ht1 < 0 or ht2 < 0:
            return None
        return ht1 + ht2
    except Exception:
        return None


@st.cache_data(ttl=21600, show_spinner=False)
def hent_hjemme_ude_tendens_v2(slug, team_id, er_hjemme):
    if not slug or not team_id:
        return _tom_tendens()
    try:
        r = requests.get(f"{_ESPN}/{slug}/teams/{team_id}/schedule", timeout=5)
        if r.status_code != 200:
            return _tom_tendens()
        alle_pt, rolle_pt, n_ht, m1h, o15_2h = [], [], 0, 0, 0
        mangler_ht = []
        for ev in (r.json().get("events") or []):
            comp = (ev.get("competitions") or [{}])[0]
            if not (comp.get("status") or {}).get("type", {}).get("completed"):
                continue
            cs = comp.get("competitors") or []
            mig = next(
                (c for c in cs if str((c.get("team") or {}).get("id")) == str(team_id)),
                None,
            )
            mod = next(
                (c for c in cs if str((c.get("team") or {}).get("id")) != str(team_id)),
                None,
            )
            if not mig or not mod:
                continue
            s_mig = _tal(mig.get("score"))
            s_mod = _tal(mod.get("score"))
            if s_mig is None or s_mod is None:
                continue
            total_maal = s_mig + s_mod
            pt = 3 if s_mig > s_mod else (1 if s_mig == s_mod else 0)
            alle_pt.append(pt)
            if (mig.get("homeAway") == "home") != bool(er_hjemme):
                continue
            rolle_pt.append(pt)
            ls1 = mig.get("linescores") or []
            ls2 = mod.get("linescores") or []
            g1 = None
            if ls1 and ls2:
                ht1 = _tal(ls1[0])
                ht2 = _tal(ls2[0])
                if ht1 is not None and ht2 is not None and ht1 >= 0 and ht2 >= 0:
                    g1 = ht1 + ht2
            if g1 is not None:
                g2 = total_maal - g1
                if g2 >= 0:
                    n_ht += 1
                    if g1 >= 1:
                        m1h += 1
                    if g2 >= 2:
                        o15_2h += 1
            else:
                ev_id = ev.get("id") or comp.get("id")
                if ev_id:
                    mangler_ht.append((str(ev_id), total_maal))
        if n_ht < _MAKS_SUMMARY and mangler_ht:
            for ev_id, total_maal in reversed(mangler_ht):
                if n_ht >= _MAKS_SUMMARY:
                    break
                g1 = _hent_pause_maal_fra_summary(slug, ev_id)
                if g1 is None:
                    continue
                g2 = total_maal - g1
                if g2 >= 0:
                    n_ht += 1
                    if g1 >= 1:
                        m1h += 1
                    if g2 >= 2:
                        o15_2h += 1
        ppg_r = round(sum(rolle_pt) / len(rolle_pt), 2) if rolle_pt else None
        ppg_a = round(sum(alle_pt) / len(alle_pt), 2) if alle_pt else None
        diff = round(ppg_r - ppg_a, 2) if (ppg_r is not None and ppg_a is not None) else 0.0
        rolle_navn = "hjemme" if er_hjemme else "ude"
        if diff >= 0.35:
            kontrast = f"+{diff} PPG stærkere {rolle_navn}"
        elif diff <= -0.35:
            kontrast = f"{diff} PPG svagere {rolle_navn}"
        else:
            kontrast = "Stabil form" if ppg_r is not None else ""
        return {
            "n": len(rolle_pt),
            "n_ht": n_ht,
            "ppg": ppg_r,
            "pct_1h": round((m1h / n_ht) * 100) if n_ht else None,
            "pct_2h": round((o15_2h / n_ht) * 100) if n_ht else None,
            "kontrast": kontrast,
        }
    except Exception:
        return _tom_tendens()


def _vis_h2h_blok(ctx):
    h2h = ctx.get("h2h") or []
    if not h2h:
        st.caption("H2H: Ingen registrerede indbyrdes kampe (n=0)")
        return
    st.caption(f"Indbyrdes opgør (H2H, n={len(h2h)})")
    for k in h2h[:5]:
        if isinstance(k, dict):
            dato = k.get("dato") or ""
            res = k.get("resultat") or k.get("score") or "-"
            ht = k.get("ht") or k.get("pause") or ""
            ht_txt = f" (pause {ht})" if ht else ""
            st.write(f"- {dato}: {res}{ht_txt}")
        else:
            st.write(f"- {k}")


def vis_dybde_kort(ctx, hj, ud):
    trup = ctx.get("trup_info") or {}
    h_t = ctx.get("hj_tendens") or {}
    u_t = ctx.get("ud_tendens") or {}
    h_ppg = h_t.get("ppg") if h_t.get("ppg") is not None else _form_ppg(ctx.get("hj_form"))
    u_ppg = u_t.get("ppg") if u_t.get("ppg") is not None else _form_ppg(ctx.get("ud_form"))
    h_n = int(h_t.get("n") or 0)
    u_n = int(u_t.get("n") or 0)
    h_delta = h_t.get("kontrast") or ("Seneste 5 kampe" if h_ppg is not None else "Ingen formdata")
    u_delta = u_t.get("kontrast") or ("Seneste 5 kampe" if u_ppg is not None else "Ingen formdata")
    with st.expander(f"📊 Trup, Opstilling, 1H/2H & H2H: {hj} vs {ud}", expanded=False):
        c1, c2 = st.columns(2)
        c1.metric(f"{hj} (Hjemme, n={h_n})", f"{h_ppg if h_ppg is not None else '-'} PPG", h_delta)
        c1.caption(_formater_ht(h_t))
        c2.metric(f"{ud} (Ude, n={u_n})", f"{u_ppg if u_ppg is not None else '-'} PPG", u_delta)
        c2.caption(_formater_ht(u_t))
        _vis_h2h_blok(ctx)
        st.caption(f"Opstillingsstatus: {trup.get('opstilling_type', 'Ukendt')}")
        for hold, spillere in (trup.get("opstilling") or {}).items():
            st.write(f"**{hold}:** {', '.join(spillere)}")
        for hold, sk in (trup.get("skader_detaljer") or {}).items():
            if sk:
                st.warning(f"Skader/fravær {hold}: {', '.join(sk)}")
