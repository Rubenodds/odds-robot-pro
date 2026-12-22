import math
import streamlit as st

_P = chr(46)

try:
    from odds_motor import kamp_intelligens as ki
except Exception:
    ki = None

try:
    from udvidelser import kupon_kort as kk
except Exception:
    kk = None

_SAET = [
    ("Vinder + Begge hold scorer", f"Vinder + Over 1{_P}5 mål", "1X/X2 + Begge hold scorer", "Begge hold scorer (JA)"),
    (f"Vinder + Over 2{_P}5 mål", f"1X/X2 + Over 2{_P}5 mål", f"Begge hold scorer + Over 2{_P}5", f"Over 2{_P}5 mål i kampen"),
    (f"Vinder i 1{_P} halvleg + Fuldtid", "Vinder + Flest hjørnespark", f"1X/X2 + Over 1{_P}5 mål", f"Holdet scorer Over 1{_P}5 mål"),
]


def _f(v, std=1.85):
    try:
        x = float(str(v).replace(",", _P))
        return x if math.isfinite(x) and x > 1.0 else std
    except Exception:
        return std


def _gulv50(val, orig):
    return round(max(1.25, orig * 0.50, val), 2)


def _udled_pct(odds, info):
    imp = 100.0 / max(1.05, odds)
    hp = info.get("træfsikkerhed") or info.get("pct")
    if isinstance(hp, (int, float)) and 15.0 <= float(hp) <= 92.0:
        return round((imp * 0.65) + (float(hp) * 0.35), 1)
    return round(max(8.0, min(88.0, imp)), 1)


def _byg_4_valg(odds, v_idx):
    t1, t2, t3, t4 = _SAET[v_idx % len(_SAET)]
    o1 = _gulv50(odds * (1.02 if v_idx % 2 else 0.98), odds)
    o2 = _gulv50(odds * 0.82, odds)
    o3 = _gulv50(odds * 0.66, odds)
    o4 = _gulv50(odds * 0.52, odds)
    specs = [
        (f"🔥 Samme niveau (mål-odds ~{o1:.2f}): {t1}", o1, "Skaleret mål-odds (~100% af kuponens odds) – tjek bookmakerens reelle pris på markedet."),
        (f"⚖️ Balanceret (mål-odds ~{o2:.2f}): {t2}", o2, "Skaleret mål-odds (~82% af kuponens odds) – ikke et hentet live-odds."),
        (f"🛡️ Solid sikring (mål-odds ~{o3:.2f}): {t3}", o3, "Skaleret mål-odds (~66% af kuponens odds) – fjerner et led, tjek aktuel pris."),
        (f"🎯 50%-gulv (mål-odds ~{o4:.2f}): {t4}", o4, "Skaleret mål-odds over 50%-gulvet – verificér faktisk odds hos bookmaker."),
    ]
    out = []
    for lbl, o_val, hv in specs:
        p_val = round(100.0 / max(1.01, o_val), 1)
        out.append({"label": f"{lbl} [impl. {p_val}%]", "odds": o_val, "pct": p_val, "hvorfor": hv})
    return out


def analyser_kupon_kamp(k: dict) -> dict:
    kamp = str(k.get("kamp") or f"{k.get('hjemme', '')} - {k.get('ude', '')}").strip(" -")
    spil = str(k.get("spil") or k.get("valg") or "1X2").strip()
    odds = _f(k.get("odds"), 1.85)
    v_key = f"bh_v_{kamp}"
    v_idx = int(st.session_state.get(v_key, 0))
    if st.button(f"🔄 Skift 4 nye forslag til {kamp}", key=f"btn_{v_key}"):
        st.session_state[v_key] = v_idx + 1
        st.rerun()
    info = ki.hent_kamp_indsigt(kamp) or {} if (ki and hasattr(ki, "hent_kamp_indsigt")) else {}
    pct = _udled_pct(odds, info)
    ks = info.get("kort_snit")
    return {
        "kamp": kamp,
        "spil": spil,
        "odds": round(odds, 2),
        "pct": pct,
        "stjerner": max(1, min(5, round((pct * odds) / 22.0))),
        "risiko": max(1, min(5, round(odds * 1.25))),
        "meta": f"🟨 Kortsnit: {ks:.1f}/kamp" if isinstance(ks, (int, float)) and ks > 0 else "",
        "alternativer": _byg_4_valg(odds, v_idx),
    }


def samlet_kupon_analyse(valg: list, indsats: float) -> dict:
    if not valg:
        return {"odds": 1.0, "pct": 0.0, "gevinst": 0.0, "dom": "Ingen kampe valgt."}
    tot = round(math.prod(max(1.01, float(x.get("odds", 1.0))) for x in valg), 2)
    pct = round(math.prod(max(0.03, min(0.95, float(x.get("pct", 50.0)) / 100.0)) for x in valg) * 100.0, 1)
    dom = f"Kupon med samlet mål-odds {tot:.2f} (impl. {pct}%) – alle niveauer respekterer 50%-gulvet."
    return {"odds": tot, "pct": pct, "gevinst": round(tot * float(indsats or 100.0), 2), "dom": dom}


def analyser_manuel_kupon(raekker: list, indsats: float = 100.0, titel: str = "Manuel kupon (OCR-fallback)") -> dict:
    analyserede = [analyser_kupon_kamp(r) for r in (raekker or []) if isinstance(r, dict)]
    samlet = samlet_kupon_analyse(analyserede, indsats)
    if kk and hasattr(kk, "vis_kupon_kort") and raekker:
        kk.vis_kupon_kort(raekker, titel=titel, indsats=indsats, status="Manuel fallback")
    return {"kampe": analyserede, "samlet": samlet}
