_P = chr(46)

SPORTS_REGLER = {
    "fodbold": {
        "navn": "Fodbold",
        "perioder": 2,
        "periode_type": "halvleg",
        "periode_minutter": 45,
        "standard_afregning": "ordinaer_tid",
        "har_uafgjort_ordinaer": True,
        "espn_sti": f"apis/site/v2/sports/soccer",
        "gyldige_markeder": (
            "1x2",
            "dobbeltchance",
            "begge_hold_scorer",
            "over_under_maal",
            "hjoernespark",
            "kort",
            "1h_over_0_5",
            "2h_over_1_5",
        ),
    },
    "haandbold": {
        "navn": "Haandbold",
        "perioder": 2,
        "periode_type": "halvleg",
        "periode_minutter": 30,
        "standard_afregning": "ordinaer_tid",
        "har_uafgjort_ordinaer": True,
        "espn_sti": None,
        "gyldige_markeder": (
            "1x2",
            "dobbeltchance",
            "handicap",
            "over_under_maal",
            "hold_maal",
            "1h_resultat",
        ),
    },
    "basket": {
        "navn": "Basket",
        "perioder": 4,
        "periode_type": "quarter",
        "periode_minutter": 12,
        "standard_afregning": "inkl_forlaengelse",
        "har_uafgjort_ordinaer": False,
        "espn_sti": f"apis/site/v2/sports/basketball",
        "gyldige_markeder": (
            "moneyline",
            "spread",
            "over_under_point",
            "hold_point",
            "1h_spread",
        ),
    },
    "amerikansk_fodbold": {
        "navn": "Amerikansk fodbold",
        "perioder": 4,
        "periode_type": "quarter",
        "periode_minutter": 15,
        "standard_afregning": "inkl_forlaengelse",
        "har_uafgjort_ordinaer": False,
        "espn_sti": f"apis/site/v2/sports/football",
        "gyldige_markeder": (
            "moneyline",
            "spread",
            "over_under_point",
            "hold_point",
            "1h_spread",
        ),
    },
}

_ALIAS = {
    "fodbold": "fodbold",
    "football": "fodbold",
    "soccer": "fodbold",
    "haandbold": "haandbold",
    "håndbold": "haandbold",
    "handball": "haandbold",
    "basket": "basket",
    "basketball": "basket",
    "nba": "basket",
    "amerikansk_fodbold": "amerikansk_fodbold",
    "amerikansk fodbold": "amerikansk_fodbold",
    "american_football": "amerikansk_fodbold",
    "nfl": "amerikansk_fodbold",
}


def normaliser_sport(raw):
    tekst = str(raw or "").strip().lower()
    if not tekst:
        return None
    return _ALIAS.get(tekst)


def hent_sports_regel(sport):
    noegle = normaliser_sport(sport)
    if not noegle:
        return None
    return SPORTS_REGLER.get(noegle)


def er_gyldigt_marked(sport, marked):
    regel = hent_sports_regel(sport)
    if not regel:
        return False
    m = str(marked or "").strip().lower()
    return m in regel["gyldige_markeder"]


def valider_periode_tal(sport, periode_scorer):
    regel = hent_sports_regel(sport)
    if not regel or not isinstance(periode_scorer, (list, tuple)):
        return None
    forventet = regel["perioder"]
    if len(periode_scorer) < forventet:
        return None
    rensede = []
    for raw in periode_scorer[:forventet]:
        if isinstance(raw, dict):
            raw = raw.get("value", raw.get("displayValue"))
        if raw is None or raw == "":
            return None
        try:
            tal = int(float(str(raw).replace(",", _P)))
        except (TypeError, ValueError):
            return None
        if tal < 0:
            return None
        rensede.append(tal)
    return {
        "sport": normaliser_sport(sport),
        "perioder": forventet,
        "periode_type": regel["periode_type"],
        "scorer": rensede,
        "sum_ordinaer": sum(rensede),
    }
