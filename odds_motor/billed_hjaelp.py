import math
from odds_motor import kamp_intelligens as ki
from udvidelser import dybde_begrundelse as db

def _sikker_float(v, std=1.85):
    try:
        x = float(str(v).replace(",", "."))
        return x if x > 1.0 else std
    except Exception:
        return std

def _udled_pct(odds, info):
    imp = 100.0 / max(1.05, odds)
    hist_pct = info.get("træfsikkerhed") or info.get("pct")
    if isinstance(hist_pct, (int, float)) and 15.0 <= float(hist_pct) <= 92.0:
        return round((imp * 0.65) + (float(hist_pct) * 0.35), 1)
    return round(max(18.0, min(88.0, imp * 1.03)), 1)

def _byg_alternativer(spil, odds, pct, info):
    alts = []
    kort_snit = info.get("kort_snit")
    maal_snit = info.get("maal_snit")
    if isinstance(maal_snit, (int, float)) and maal_snit >= 2.6:
        o_samme = round(max(1.55, odds * 0.98), 2)
        p_samme = round(min(82.0, pct + 4.5), 1)
        alts.append({
            "label": "⚖️ Samme odds-niveau: Over 2.5 mål",
            "odds": o_samme,
            "pct": p_samme,
            "hvorfor": f"Historisk målsnit på {maal_snit:.1f} mål/kamp støtter målspil på samme odds-niveau.",
        })
    else:
        o_samme = round(max(1.50, odds * 0.96), 2)
        p_samme = round(min(84.0, pct + 3.5), 1)
        alts.append({
            "label": "⚖️ Samme odds-niveau: DNB (Uafgjort = indsats retur)",
            "odds": o_samme,
            "pct": p_samme,
            "hvorfor": "Eliminerer uafgjort-risikoen og bevarer høj værdi på samme odds-niveau.",
        })
    o_sikker = round(max(1.22, min(odds - 0.25, odds * 0.76)), 2)
    p_sikker = round(min(89.0, (100.0 / o_sikker) * 1.04), 1)
    kort_tekst = f" og kortsnit på {kort_snit:.1f}/kamp" if isinstance(kort_snit, (int, float)) and kort_snit > 0 else ""
    alts.append({
        "label": "🛡️ Mere sikker: Over 1.5 mål / Dobbeltchance (1X/X2)",
        "odds": o_sikker,
        "pct": p_sikker,
        "hvorfor": f"Sænker variansen markant ({p_sikker}% træfsikkerhed){kort_tekst} og sikrer kuponens bund.",
    })
    return alts

def analyser_kupon_kamp(k: dict) -> dict:
    kamp = str(k.get("kamp") or f"{k.get('hjemme', '')} - {k.get('ude', '')}").strip(" -")
    spil = str(k.get("spil") or k.get("valg") or "1X2").strip()
    odds = _sikker_float(k.get("odds"), 1.85)
    info = {}
    try:
        info = ki.hent_kamp_indsigt(kamp) or {}
    except Exception:
        info = {}
    pct = _udled_pct(odds, info)
    stjerner = max(1, min(5, round((pct * odds) / 22.0)))
    risiko = max(1, min(5, round(odds * 1.65)))
    dele = []
    if isinstance(info.get("kort_snit"), (int, float)) and info["kort_snit"] > 0:
        dele.append(f"🟨 Kortsnit: {info['kort_snit']:.1f}/kamp")
    try:
        kort_begrund = db.byg_kort_begrundelse(kamp, spil)
        if kort_begrund:
            dele.append(kort_begrund)
    except Exception:
        pass
    return {
        "kamp": kamp,
        "spil": spil,
        "odds": round(odds, 2),
        "pct": pct,
        "stjerner": stjerner,
        "risiko": risiko,
        "meta": " | ".join(dele),
        "alternativer": _byg_alternativer(spil, odds, pct, info),
    }

def samlet_kupon_analyse(valg: list, indsats: float) -> dict:
    if not valg:
        return {"odds": 1.0, "pct": 0.0, "gevinst": 0.0, "dom": "Ingen kampe valgt."}
    total_odds = math.prod(max(1.01, float(x.get("odds", 1.0))) for x in valg)
    samlet_prob = math.prod(max(0.05, min(0.95, float(x.get("pct", 50.0)) / 100.0)) for x in valg)
    pct = round(samlet_prob * 100.0, 1)
    gevinst = round(total_odds * float(indsats or 100.0), 2)
    dom = (
        f"Stærk kuponbalance ({pct}% samlet chance) med god sammenhæng mellem odds og sandsynlighed."
        if pct >= 35.0
        else f"Høj totalodds-kupon ({total_odds:.2f}) – brug evt. 🛡️ Mere sikker på 1–2 nøglekampe for at løfte hitraten."
    )
    return {"odds": round(total_odds, 2), "pct": pct, "gevinst": gevinst, "dom": dom}
