from concurrent.futures import ThreadPoolExecutor
from odds_motor.kamp_hjaelp import HOLD_BY, hent_summary_data, hent_vejr_direkte

try:
    from udvidelser.trup_og_form import analyser_trup_og_form
    from udvidelser.halvleg_h2h_visning import hent_hjemme_ude_tendens_v2
except Exception:
    analyser_trup_og_form = None
    hent_hjemme_ude_tendens_v2 = None

LIGA_TIL_SLUG = {
    "bundesliga": "ger.1", "2. bundesliga": "ger.2", "premier league": "eng.1",
    "championship": "eng.2", "la liga": "esp.1", "laliga": "esp.1",
    "segunda": "esp.2", "serie a": "ita.1", "serie b": "ita.2",
    "ligue 1": "fra.1", "ligue 2": "fra.2", "superliga": "den.1",
    "1. division": "den.2", "eredivisie": "ned.1", "primeira liga": "por.1",
    "pro league": "bel.1", "champions league": "uefa.champions",
    "europa league": "uefa.europa", "nations league": "uefa.nations",
}

INDENDOERS = ("nba", "euroleague", "basket", "handball", "håndbold", "nhl", "hockey")

def _gaet_slug(k, ctx):
    for cand in (ctx.get("slug"), k.get("liga_kode")):
        if cand and str(cand) not in ("all", "uefa.nations"):
            return str(cand)
    liga_txt = str(k.get("liga") or "").lower()
    return next((slug for noegle, slug in LIGA_TIL_SLUG.items() if noegle in liga_txt), "den.1")

def til_decimal_odds(val):
    try:
        o = float(str(val).replace(",", ".").replace("+", "").strip())
        if o <= -100:
            return round(1.0 + (100.0 / abs(o)), 2)
        if o >= 100:
            return round(1.0 + (o / 100.0), 2)
        return round(o, 2) if o > 1.0 else 0.0
    except Exception:
        return 0.0

def hurtig_kontekst(comp, hj, ud, slug="all"):
    teams = comp.get("competitors") or []
    h_obj = next((c for c in teams if c.get("homeAway") == "home"), {})
    u_obj = next((c for c in teams if c.get("homeAway") == "away"), {})
    hj_id, ud_id = str((h_obj.get("team") or {}).get("id") or ""), str((u_obj.get("team") or {}).get("id") or "")
    hj_form = h_obj.get("form") or next((r.get("summary") for r in (h_obj.get("records") or []) if r.get("type") == "total"), "Ukendt")
    ud_form = u_obj.get("form") or next((r.get("summary") for r in (u_obj.get("records") or []) if r.get("type") == "total"), "Ukendt")
    addr = (comp.get("venue") or {}).get("address") or {}
    by_navn = addr.get("city") or (next(iter(HOLD_BY[hj])) if hj in HOLD_BY else hj)
    return {"ev_id": str(comp.get("id") or ""), "slug": slug, "hj_id": hj_id, "ud_id": ud_id, "dt_iso": comp.get("date") or "", "by": by_navn, "hj_form": hj_form, "ud_form": ud_form, "dommer": "Ikke udpeget endnu", "h2h": "", "vejr": None, "skader": 0, "justering_pct": 0.0, "odds_raw": comp.get("odds") or []}

def _udtraek_h2h(s, hj, ud):
    try:
        alle = [ev for b in (s.get("headToHeadGames") or []) for ev in (b.get("events") or [])]
        if not alle:
            return ""
        hv, uv, uaf, sen = 0, 0, 0, []
        hk = str(hj or "").lower().split()[0][:4]
        for ev in alle[:5]:
            cs = list(ev.get("competitors") or [])
            if len(cs) >= 2:
                c1, c2 = cs[0], cs[1]
                n1, n2 = (c1.get("team") or {}).get("displayName", ""), (c2.get("team") or {}).get("displayName", "")
                s1, s2 = int(float(c1.get("score") or 0)), int(float(c2.get("score") or 0))
                if len(sen) < 2:
                    sen.append(f"{n1} {s1}-{s2} {n2}")
                if s1 == s2:
                    uaf += 1
                elif (s1 > s2 and hk in n1.lower()) or (s2 > s1 and hk in n2.lower()):
                    hv += 1
                else:
                    uv += 1
        return f"Sidste {len(alle[:5])} indbyrdes: {hj} {hv}V - {uaf}U - {ud} {uv}V" + (f" (senest: {', '.join(sen)})" if sen else "")
    except Exception:
        return ""

def _berig_en_kamp(k):
    try:
        ctx = dict(k.get("ctx") or {})
        ev_id = str(ctx.get("ev_id") or k.get("id") or "")
        slug = _gaet_slug(k, ctx)
        ctx["slug"] = slug
        hj, ud = k.get("hj", ""), k.get("ud", "")
        er_indendoers = any(x in str(k.get("liga") or "").lower() for x in INDENDOERS)
        dommer = ""
        try:
            from odds_motor import dommer_intelligens
            dommer = dommer_intelligens.hent_dommer(hj, ud) or ""
        except Exception:
            pass
        s = hent_summary_data(slug, ev_id) if not er_indendoers else {}
        if s:
            h_comps = ((s.get("header") or {}).get("competitions") or [{}])[0].get("competitors") or []
            for hc in h_comps:
                tid = str((hc.get("team") or {}).get("id") or "")
                if tid and hc.get("homeAway") == "home" and not ctx.get("hj_id"):
                    ctx["hj_id"] = tid
                elif tid and hc.get("homeAway") == "away" and not ctx.get("ud_id"):
                    ctx["ud_id"] = tid
            ctx["skader"] = sum(len(x.get("injuries") or []) for x in (s.get("injuries") or []))
            if not dommer or "ikke" in dommer.lower():
                offs = ((s.get("gameInfo") or {}).get("officials") or [])
                dommer = next((o.get("displayName") or o.get("fullName") or "" for o in offs if o.get("displayName") or o.get("fullName")), dommer)
            ctx["h2h"] = _udtraek_h2h(s, hj, ud) or ctx.get("h2h", "")
            if callable(analyser_trup_og_form):
                ctx["trup_info"] = analyser_trup_og_form(s, slug, hj, ud)
        if not er_indendoers and callable(hent_hjemme_ude_tendens_v2):
            ctx["hj_tendens"] = hent_hjemme_ude_tendens_v2(slug, ctx.get("hj_id", ""), True)
            ctx["ud_tendens"] = hent_hjemme_ude_tendens_v2(slug, ctx.get("ud_id", ""), False)
        ctx["dommer"] = dommer or ("Indendørs" if er_indendoers else "Ikke udpeget endnu")
        ctx["vejr"] = None if er_indendoers else hent_vejr_direkte(hj, ctx.get("by", ""))
        ctx["justering_pct"] = round((1.5 if ctx["vejr"] and ctx["vejr"]["effekt"] != "Tørt & roligt" else 0.0) + (1.0 if "ikke" not in ctx["dommer"].lower() else 0.0) + min(3.0, ctx.get("skader", 0) * 0.5), 1)
        k["ctx"] = ctx
    except Exception:
        k.setdefault("ctx", {"dommer": "Ikke udpeget endnu", "h2h": "", "vejr": None})
    return k

def berig_valgte_kampe(kampe):
    if not kampe:
        return []
    with ThreadPoolExecutor(max_workers=6) as pool:
        return list(pool.map(_berig_en_kamp, list(kampe)))
