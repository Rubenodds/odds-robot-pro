from math import prod

try:
    from udvidelser.hold_event_laas import valg_matcher_kamp
except Exception:
    valg_matcher_kamp = None

_P = chr(46)

TILLADTE_BB_MARKEDER = (
    "player_goals",
    "player_goal_scorer_anytime",
    "player_assists",
    "player_goal_or_assist",
    "player_shots_on_target",
    "player_shots",
    "player_fouls_committed",
    "player_fouls_suffered",
    "player_cards",
    "btts",
    "totals",
)


def _til_float(vaerdi):
    try:
        return float(str(vaerdi).replace(",", _P).strip())
    except (TypeError, ValueError):
        return None


def _korrelations_faktor(ben_liste):
    maal_ben = 0
    forseelse_ben = 0
    for ben in ben_liste:
        m = str(ben.get("market") or ben.get("marked") or "").lower()
        if any(k in m for k in ("goal", "scorer", "assist", "btts", "total")):
            maal_ben += 1
        elif "foul" in m or "card" in m:
            forseelse_ben += 1
    faktor = 1.0
    if maal_ben >= 2:
        faktor *= 0.86 ** (maal_ben - 1)
    if forseelse_ben >= 2:
        faktor *= 0.94 ** (forseelse_ben - 1)
    return max(0.55, round(faktor, 3))


def _estimer_odds(ben_liste):
    raat = prod(_til_float(b.get("odds")) for b in ben_liste)
    faktor = _korrelations_faktor(ben_liste)
    return round(raat, 2), faktor, round(max(1.10, raat * faktor), 2)


def byg_bet_builder(
    kandidater,
    hjemmehold,
    udehold,
    kamp_event_id,
    maal_odds,
    min_ben=2,
    maks_ben=6,
):
    oensket = _til_float(maal_odds)
    if not kamp_event_id or oensket is None or oensket <= 1.10:
        return None

    gyldige = []
    sete_valg = set()
    for post in kandidater or ():
        if not isinstance(post, dict):
            continue
        marked = str(post.get("market") or post.get("marked") or "").strip().lower()
        if marked not in TILLADTE_BB_MARKEDER:
            continue
        odds = _til_float(post.get("odds"))
        if odds is None or odds <= 1.05:
            continue
        if valg_matcher_kamp is not None and not valg_matcher_kamp(
            post,
            hjemmehold,
            udehold,
            kamp_event_id=kamp_event_id,
            krev_event_id=True,
        ):
            continue
        spiller = str(post.get("spiller") or post.get("player") or "").strip().lower()
        linje = str(post.get("linje") or post.get("line") or "").strip()
        noegle = (marked, spiller, linje)
        if noegle in sete_valg:
            continue
        sete_valg.add(noegle)
        gyldige.append(post)

    gyldige.sort(
        key=lambda r: (_til_float(r.get("edge_pct")) or 0.0, _til_float(r.get("odds")) or 0.0),
        reverse=True,
    )

    loft = max(int(min_ben), int(maks_ben))
    valgte = []
    for post in gyldige:
        if len(valgte) >= loft:
            break
        valgte.append(post)
        if len(valgte) >= int(min_ben):
            _, _, est = _estimer_odds(valgte)
            if est >= oensket:
                break

    if len(valgte) < int(min_ben):
        return None

    raat_odds, faktor, estimeret_odds = _estimer_odds(valgte)
    naaet = estimeret_odds >= oensket
    return {
        "type": "bet_builder",
        "event_id": str(kamp_event_id),
        "kamp": str(hjemmehold) + " - " + str(udehold),
        "maal_odds": round(oensket, 2),
        "antal_ben": len(valgte),
        "ben": valgte,
        "raat_produkt_odds": raat_odds,
        "korrelations_faktor": faktor,
        "estimeret_samlet_odds": estimeret_odds,
        "naaede_maal_odds": naaet,
        "mangler_faktor": 1.0 if naaet else round(oensket / max(estimeret_odds, 1.01), 2),
        "pris_status": "korrelationsjusteret estimat (tjek bookmakerens live Bet Builder-odds)",
    }
