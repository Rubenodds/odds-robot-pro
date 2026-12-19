import streamlit as st

def _form_dk(f_str):
    f = "".join(c for c in str(f_str or "").upper() if c in ("W", "D", "L"))[:5]
    if not f:
        return "Ingen formdata"
    v, u, t = f.count("W"), f.count("D"), f.count("L")
    return f"{v}V-{u}U-{t}T ({v*3+u}/{len(f)*3} pt)"

def _sikr_dybde_ctx(k):
    ctx = dict(k.get("ctx") or {})
    if "trup_info" not in ctx or "hj_tendens" not in ctx:
        try:
            from odds_motor.kamp_intelligens import berig_valgte_kampe
            beriget = berig_valgte_kampe([k])
            if beriget:
                ctx = dict(beriget[0].get("ctx") or ctx)
        except Exception:
            pass
    dom = str(ctx.get("dommer") or "")
    if not dom or "ikke" in dom.lower():
        try:
            from odds_motor import dommer_intelligens
            fundet = dommer_intelligens.hent_dommer(
                k.get("hj", ""), k.get("ud", ""),
                str(ctx.get("ev_id") or k.get("id") or ""),
                str(ctx.get("slug") or k.get("liga_kode") or "all"),
                str(ctx.get("dt_iso") or ""), str(k.get("liga") or ""),
            )
            if fundet:
                ctx["dommer"] = fundet
        except Exception:
            pass
    k["ctx"] = ctx
    return ctx

def byg_dybde_begrundelse(k):
    ctx = _sikr_dybde_ctx(k)
    hj, ud = str(k.get("hj") or "Hjemmehold"), str(k.get("ud") or "Udehold")
    spil = ", ".join(k.get("kombinationer") or [k.get("spil") or "Valgt spil"])
    odds = float(k.get("b365") or k.get("odds") or 0.0)
    imp = round(100.0 / max(1.01, odds), 1) if odds > 1.0 else 0.0
    ht, ut = ctx.get("hj_tendens") or {}, ctx.get("ud_tendens") or {}
    trup = ctx.get("trup_info") or {}

    dele = [f"Odds **{odds}** på **{spil}** ({imp}% chance)" if odds > 1.0 else f"Valgt spil: **{spil}**"]
    if ht.get("kontrast"):
        dele.append(f"{hj} hjemme: {ht.get('ppg', 0)} PPG ({ht['kontrast']})")
    if ut.get("kontrast"):
        dele.append(f"{ud} ude: {ut.get('ppg', 0)} PPG ({ut['kontrast']})")

    meta = [f"🟨 **Dommer:** {ctx.get('dommer') or 'Ikke udpeget'}"]
    if ctx.get("h2h"):
        meta.append(f"⚔️ {ctx['h2h']}")
    else:
        meta.append(f"📈 **Form:** {hj} {_form_dk(ctx.get('hj_form'))} vs {ud} {_form_dk(ctx.get('ud_form'))}")
    if ht.get("n") or ut.get("n"):
        meta.append(f"⏱️ **1H mål:** {hj} {ht.get('pct_1h', 0)}% / {ud} {ut.get('pct_1h', 0)}% | **O1.5 2H:** {ht.get('pct_2h', 0)}% / {ut.get('pct_2h', 0)}%")

    skader = [f"{h}: {', '.join(s)}" for h, s in (trup.get("skader_detaljer") or {}).items() if s]
    if skader:
        meta.append(f"🏥 **Fravær:** {' | '.join(skader)}")
    if trup.get("opstilling"):
        meta.append(f"📋 **{trup.get('opstilling_type', 'Opstilling')}** klar")

    try:
        from udvidelser.halvleg_h2h_visning import vis_dybde_kort
        vis_dybde_kort(ctx, hj, ud)
    except Exception:
        pass

    return f"💡 **Fakta:** {'. '.join(dele)}.\n\n{' | '.join(meta)}"
