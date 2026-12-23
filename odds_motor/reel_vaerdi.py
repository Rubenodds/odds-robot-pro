import math

_P = chr(46)


def gyldigt_odds(raw):
    if isinstance(raw, dict):
        raw = raw.get("value", raw.get("displayValue"))
    if raw is None or raw == "":
        return None
    if isinstance(raw, str):
        raw = raw.strip().replace(",", _P)
    try:
        val = float(raw)
        return val if math.isfinite(val) and val > 1.0 else None
    except (TypeError, ValueError):
        return None


def dk_tal(val, dec=2):
    if val is None:
        return "-"
    return f"{val:.{dec}f}".replace(_P, ",")


def beregn_fair_odds_gruppe(udfald_odds):
    gyldige = {
        str(k): o
        for k, v in (udfald_odds or {}).items()
        if (o := gyldigt_odds(v)) is not None
    }
    if len(gyldige) < 2:
        return None
    ra_impl = {k: 1.0 / v for k, v in gyldige.items()}
    total = sum(ra_impl.values())
    if total <= 0.0:
        return None
    return {
        "fair_odds": {k: round(total / p, 2) for k, p in ra_impl.items()},
        "margin_pct": round((total - 1.0) * 100.0, 2),
    }


def beregn_reel_vaerdi(top_odds, fair_odds, naest_hoejeste, kamp_odds=None):
    top = gyldigt_odds(top_odds)
    fair = gyldigt_odds(fair_odds)
    nr2 = gyldigt_odds(naest_hoejeste)
    if top is None or fair is None or nr2 is None:
        return None
    ref = gyldigt_odds(kamp_odds)
    if ref is not None and top < round(ref * 0.5, 4):
        return None
    ev_pct = round(((top / fair) - 1.0) * 100.0, 1)
    spring_nr2_pct = round(((top / nr2) - 1.0) * 100.0, 1)
    return {
        "reel_ev_pct": ev_pct,
        "fair_odds": round(fair, 2),
        "spring_nr2_pct": spring_nr2_pct,
        "er_reel_vaerdi": ev_pct > 0.0 and spring_nr2_pct > 0.0,
    }


def anbefal_indsats(
    top_odds,
    fair_odds,
    n_afgjorte=0,
    bankroll_kr=2500.0,
    standard_kr=100.0,
    min_spil_foer_justering=30,
    kelly_broek=0.25,
    min_kr=25.0,
    maks_kr=200.0,
    kamp_odds=None,
):
    odds = gyldigt_odds(top_odds)
    fair = gyldigt_odds(fair_odds)
    if odds is None or fair is None:
        return None
    ref = gyldigt_odds(kamp_odds)
    if ref is not None and odds < round(ref * 0.5, 4):
        return None
    ev_pct = round(((odds / fair) - 1.0) * 100.0, 1)
    n_spil = int(n_afgjorte)
    if n_spil < int(min_spil_foer_justering):
        return {
            "indsats_kr": round(float(standard_kr), 2),
            "ev_pct": ev_pct,
            "handling": "behold_standard",
            "grund": f"For faa afgjorte spil (n={n_spil} < {int(min_spil_foer_justering)}).",
        }
    fuld_kelly = ((odds * (1.0 / fair)) - 1.0) / (odds - 1.0)
    if fuld_kelly <= 0.0:
        return {
            "indsats_kr": 0.0,
            "ev_pct": ev_pct,
            "handling": "spring_over",
            "grund": f"Ingen reel vaerdi over fair odds (EV {dk_tal(ev_pct, 1)}%).",
        }
    afrundet = round((float(bankroll_kr) * fuld_kelly * float(kelly_broek)) / 25.0) * 25.0
    styret_kr = max(float(min_kr), min(float(maks_kr), afrundet))
    if styret_kr > float(standard_kr):
        handling = "oeg"
    elif styret_kr < float(standard_kr):
        handling = "minimer"
    else:
        handling = "behold_standard"
    return {
        "indsats_kr": round(styret_kr, 2),
        "ev_pct": ev_pct,
        "handling": handling,
        "grund": f"Kvart-Kelly ved EV {dk_tal(ev_pct, 1)}% og odds {dk_tal(odds)} (n={n_spil}).",
    }
