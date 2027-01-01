from math import prod

try:
    from udvidelser.hold_event_laas import valg_matcher_kamp
except Exception:
    valg_matcher_kamp = None

_P = chr(46)

PRIORITEREDE_GRUPPER = (
    (
        "maal_og_assist",
        (
            "player_goals",
            "player_goal_scorer_anytime",
            "player_goal_or_assist",
            "player_assists",
        ),
    ),
    (
        "skud",
        (
            "player_shots_on_target",
            "player_shots",
        ),
    ),
    (
        "forseelser",
        (
            "player_fouls_committed",
            "player_fouls_suffered",
        ),
    ),
    (
        "kort",
        ("player_cards",),
    ),
    (
        "kamp_maal",
        (
            "btts",
            "totals",
        ),
    ),
)

GRUPPE_RANG = {}
TILLADTE_BB_MARKEDER = []
for _idx, (_gruppe_navn, _markeder) in enumerate(PRIORITEREDE_GRUPPER):
    for _m in _markeder:
        GRUPPE_RANG[_m] = _idx
        TILLADTE_BB_MARKEDER.append(_m)
TILLADTE_BB_MARKEDER = tuple(TILLADTE_BB_MARKEDER)
GRUPPE_MARKEDER = dict(PRIORITEREDE_GRUPPER)


def _til_float(vaerdi):
    try:
        return float(str(vaerdi).replace(",", _P).strip())
    except (TypeError, ValueError):
        return None


def _marked_navn(post):
    return str(post.get("market") or post.get("marked") or "").strip().lower()


def _korrelations_faktor(ben_liste):
    maal_ben = 0
    forseelse_ben = 0
    for ben in ben_liste:
        m = _marked_navn(ben)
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


def _sorter_prioriteret(poster, min_ben, loft, oensket):
    pr_gruppe = {}
    for post in poster:
        rang = GRUPPE_RANG.get(_marked_navn(post), 99)
        pr_gruppe.setdefault(rang, []).append(post)

    for rang in pr_gruppe:
        pr_gruppe[rang].sort(
            key=lambda r: (
                _til_float(r.get("edge_pct")) or 0.0,
                _til_float(r.get("odds")) or 0.0,
            ),
            reverse=True,
        )

    ordnede = []
    runde = 0
    while True:
        tilfoejet = False
        for rang in sorted(pr_gruppe):
            liste = pr_gruppe[rang]
            if runde < len(liste):
                ordnede.append(liste[runde])
                tilfoejet = True
        if not tilfoejet:
            break
        runde += 1

    valgte = []
    for post in ordnede:
        if len(valgte) >= loft:
            break
        valgte.append(post)
        if len(valgte) >= min_ben:
            _, _, est = _estimer_odds(valgte)
            if est >= oensket:
                break
    return valgte


def byg_bet_builder(
    kandidater,
    hjemmehold,
    udehold,
    kamp_event_id,
    maal_odds,
    min_ben=2,
    maks_ben=6,
    valgte_grupper=None,
):
    oensket = _til_float(maal_odds)
    if not kamp_event_id or oensket is None or oensket <= 1.10:
        return None

    if valgte_grupper is not None:
        tilladte = {
            m
            for g in valgte_grupper
            for m in GRUPPE_MARKEDER.get(g, ())
        }
        if not tilladte:
            return None
    else:
        tilladte = set(TILLADTE_BB_MARKEDER)

    gyldige = []
    sete_valg = set()
    for post in kandidater or ():
        if not isinstance(post, dict):
            continue
        marked = _marked_navn(post)
        if marked not in tilladte:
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

    min_antal = max(2, int(min_ben))
    loft = max(min_antal, int(maks_ben))
    valgte = _sorter_prioriteret(gyldige, min_antal, loft, oensket)
    if len(valgte) < min_antal:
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
