import streamlit as st

def begrundelse(k):
    if not isinstance(k, dict):
        return "💡 **Hvorfor?** Verificeret bookmaker-marked."
    try:
        from udvidelser.dybde_begrundelse import byg_dybde_begrundelse
        return byg_dybde_begrundelse(k)
    except Exception:
        return f"💡 **Fakta:** {k.get('hj', 'Hjemme')} vs {k.get('ud', 'Ude')} — **{k.get('spil', '')}** @ **{float(k.get('b365') or k.get('odds') or 0.0)}**."

def _hent_kun_rigtigt_marked(k, maal_pr_kamp, kun_res=False):
    try:
        from udvidelser.marked_motor import hent_reelle_muligheder
        mul, kilde, _ = hent_reelle_muligheder({"id": k.get("id", ""), "liga_kode": (k.get("ctx") or {}).get("slug") or k.get("liga_kode", "eng.1"), "hjemme": k.get("hj", ""), "ude": k.get("ud", ""), "odds_api_id": k.get("odds_api_id", "")})
        valgt = str(k.get("valgt_hold") or "").lower().strip()
        if valgt:
            matchet = [m for m in mul if valgt in str(m.get("valg", "")).lower()]
            mul = matchet or mul
        if kun_res:
            mul = [m for m in mul if any(x in m["marked"].lower() for x in ("kampvinder", "dobbeltchance", "uafgjort", "handicap"))]
        gyldige = [m for m in mul if float(m.get("b365") or 0) > 1.01]
        if gyldige:
            b = min(gyldige, key=lambda m: abs(float(m["b365"]) - maal_pr_kamp))
            return f"[{b['marked']}] {b['valg']}", round(float(b["b365"]), 2), kilde
    except Exception:
        pass
    d = float(k.get("b365") or k.get("odds") or 0.0)
    return (f"{k.get('valgt_hold') or k.get('hj', 'Hjemmehold')} vinder (1X2)", round(d, 2), "Kampfeed") if d > 1.01 else (None, None, "")

def _sikr_kamp(k, maal_pr_kamp=1.85, kun_res=False):
    ny = dict(k) if isinstance(k, dict) else {}
    valg, odds, kilde = _hent_kun_rigtigt_marked(ny, maal_pr_kamp, kun_res)
    if not valg or not odds:
        return None
    pct = round(100.0 / max(1.01, odds), 1)
    ny.setdefault("hj", ny.get("hjemme", "Hjemmehold"))
    ny.setdefault("ud", ny.get("ude", "Udehold"))
    ny.setdefault("liga", "Øvrige")
    ny.setdefault("start", "I dag")
    ny.update({"api_kilde": kilde, "spil": valg, "odds": odds, "b365": odds, "unibet": float(ny.get("unibet") or odds), "ds": float(ny.get("ds") or odds), "kombinationer": [valg], "vinderchance_pct": pct, "pct": pct})
    ny["stj"] = max(1, min(5, int(round((pct * odds) / 20.0))))
    ny["flm"] = max(1, min(5, int(round((100.0 - pct) / 17.0))))
    return ny

def byg_forslag(maal_liste, maks_odds=10.0, kun_res=False):
    liste = list(maal_liste or [])
    if not liste:
        return {"kampe": [], "total_odds": 1.0, "odds": 1.0}
    maal_pr_kamp = max(1.15, float(maks_odds)) ** (1.0 / len(liste))
    forslag, samlet = [], 1.0
    for k in liste:
        ny = _sikr_kamp(k, maal_pr_kamp, kun_res)
        if ny is not None:
            forslag.append(ny)
            samlet *= ny["b365"]
    return {"kampe": forslag, "total_odds": round(samlet, 2), "odds": round(samlet, 2)}
