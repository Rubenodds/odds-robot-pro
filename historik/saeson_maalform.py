import json
from pathlib import Path
import re
import unicodedata

_P = chr(46)
STANDARD_ARKIV_STI = Path("historik") / ("saeson_kampdata" + _P + "jsonl")
VAEGT_AKTUEL = 0.75
VAEGT_FORRIGE = 0.25


def _normaliser_navn(tekst):
    raa = str(tekst or "").lower()
    raa = raa.replace("&", " and ")
    raa = raa.replace("æ", "ae").replace("ø", "o").replace("å", "aa")
    raa = unicodedata.normalize("NFKD", raa).encode("ascii", "ignore").decode("ascii")
    raa = re.sub(r"[^a-z0-9\s]", " ", raa)
    return " ".join(raa.split())


def _til_tal(vaerdi):
    if vaerdi in (None, ""):
        return None
    if isinstance(vaerdi, str):
        vaerdi = vaerdi.replace(",", _P).strip()
    try:
        return float(vaerdi)
    except (TypeError, ValueError):
        return None


def laes_saeson_arkiv(sti=None):
    fil = Path(sti) if sti else STANDARD_ARKIV_STI
    if not fil.exists():
        return []
    raekker = []
    with fil.open("r", encoding="utf-8") as fh:
        for linje in fh:
            tekst = linje.strip()
            if not tekst:
                continue
            try:
                post = json.loads(tekst)
            except json.JSONDecodeError:
                continue
            if isinstance(post, dict):
                raekker.append(post)
    return raekker


def _vaegtet_snit(aktuel_val, forrige_val, vaegt_aktuel=VAEGT_AKTUEL):
    if aktuel_val is not None and forrige_val is not None:
        vaegt_forrige = max(0.0, 1.0 - float(vaegt_aktuel))
        return round((aktuel_val * float(vaegt_aktuel)) + (forrige_val * vaegt_forrige), 2)
    if aktuel_val is not None:
        return round(aktuel_val, 2)
    if forrige_val is not None:
        return round(forrige_val, 2)
    return None


def _hold_kamp_raekker(raekker, hold_norm, saeson, bane=None):
    fundne = []
    for post in raekker:
        if str(post.get("saeson") or "").strip() != str(saeson).strip():
            continue
        if str(post.get("type") or "hold").strip().lower() == "spiller":
            continue
        hjemme = _normaliser_navn(post.get("hjemme") or post.get("home_team"))
        ude = _normaliser_navn(post.get("ude") or post.get("away_team"))
        maal_h = _til_tal(post.get("maal_hjemme", post.get("home_goals")))
        maal_u = _til_tal(post.get("maal_ude", post.get("away_goals")))
        if maal_h is None or maal_u is None:
            continue
        dato = str(post.get("dato") or post.get("date") or "").strip()
        if hjemme == hold_norm and bane in (None, "hjemme"):
            fundne.append({"dato": dato, "scoret": maal_h, "indkasseret": maal_u})
        elif ude == hold_norm and bane in (None, "ude"):
            fundne.append({"dato": dato, "scoret": maal_u, "indkasseret": maal_h})
    fundne.sort(key=lambda r: r["dato"], reverse=True)
    return fundne


def _snit_hold_liste(poster):
    if not poster:
        return None, None
    antal = float(len(poster))
    scoret = sum(p["scoret"] for p in poster) / antal
    indkasseret = sum(p["indkasseret"] for p in poster) / antal
    return round(scoret, 2), round(indkasseret, 2)


def beregn_hold_maalform(
    raekker,
    holdnavn,
    aktuel_saeson,
    forrige_saeson=None,
    seneste_vindue=5,
    vaegt_aktuel=VAEGT_AKTUEL,
):
    hold_norm = _normaliser_navn(holdnavn)
    if not hold_norm:
        return None

    resultat = {}
    for bane in ("alle", "hjemme", "ude"):
        bane_filter = None if bane == "alle" else bane
        akt_liste = _hold_kamp_raekker(raekker, hold_norm, aktuel_saeson, bane=bane_filter)
        for_liste = (
            _hold_kamp_raekker(raekker, hold_norm, forrige_saeson, bane=bane_filter)
            if forrige_saeson
            else []
        )
        akt_sc, akt_ind = _snit_hold_liste(akt_liste)
        for_sc, for_ind = _snit_hold_liste(for_liste)
        seneste_sc, seneste_ind = _snit_hold_liste(akt_liste[: max(1, int(seneste_vindue))])
        resultat[bane] = {
            "kampe_aktuel": len(akt_liste),
            "kampe_forrige": len(for_liste),
            "scoret_pr_kamp": _vaegtet_snit(akt_sc, for_sc, vaegt_aktuel=vaegt_aktuel),
            "indkasseret_pr_kamp": _vaegtet_snit(akt_ind, for_ind, vaegt_aktuel=vaegt_aktuel),
            "seneste_scoret_snit": seneste_sc,
            "seneste_indkasseret_snit": seneste_ind,
        }

    return {
        "hold": str(holdnavn).strip(),
        "aktuel_saeson": str(aktuel_saeson),
        "forrige_saeson": str(forrige_saeson) if forrige_saeson else None,
        "samlet": resultat["alle"],
        "hjemme": resultat["hjemme"],
        "ude": resultat["ude"],
    }


def _udled_kort(post, gule, roede):
    direkte = _til_tal(post.get("kort", post.get("cards")))
    if direkte is not None:
        return direkte
    if gule is not None or roede is not None:
        return (gule or 0.0) + (roede or 0.0)
    return None


def _spiller_raekker(raekker, spiller_norm, saeson, min_minutter=45):
    fundne = []
    for post in raekker:
        if str(post.get("saeson") or "").strip() != str(saeson).strip():
            continue
        navn = _normaliser_navn(post.get("spiller") or post.get("player"))
        if navn != spiller_norm:
            continue
        minutter = _til_tal(post.get("minutter", post.get("minutes")))
        if minutter is None or minutter < float(min_minutter):
            continue
        maal = _til_tal(post.get("maal", post.get("goals")))
        sot = _til_tal(post.get("skud_paa_maal", post.get("shots_on_target")))
        afleveringer = _til_tal(post.get("afleveringer", post.get("passes")))
        redninger = _til_tal(post.get("redninger", post.get("saves")))
        tacklinger = _til_tal(post.get("tacklinger", post.get("tackles")))
        frispark_begaaet = _til_tal(
            post.get("frispark_begaaet", post.get("fouls_committed"))
        )
        frispark_faaet = _til_tal(
            post.get("frispark_faaet", post.get("fouls_suffered", post.get("fouls_drawn")))
        )
        gule_kort = _til_tal(post.get("gule_kort", post.get("yellow_cards")))
        roede_kort = _til_tal(post.get("roede_kort", post.get("red_cards")))
        kort = _udled_kort(post, gule_kort, roede_kort)

        if all(
            v is None
            for v in (
                maal,
                sot,
                afleveringer,
                redninger,
                tacklinger,
                frispark_begaaet,
                frispark_faaet,
                kort,
                gule_kort,
                roede_kort,
            )
        ):
            continue
        dato = str(post.get("dato") or post.get("date") or "").strip()
        fundne.append(
            {
                "dato": dato,
                "minutter": minutter,
                "maal": maal,
                "skud_paa_maal": sot,
                "afleveringer": afleveringer,
                "redninger": redninger,
                "tacklinger": tacklinger,
                "frispark_begaaet": frispark_begaaet,
                "frispark_faaet": frispark_faaet,
                "kort": kort,
                "gule_kort": gule_kort,
                "roede_kort": roede_kort,
            }
        )
    fundne.sort(key=lambda r: r["dato"], reverse=True)
    return fundne


def _pr_90(poster, felt):
    gyldige = [p for p in poster if p[felt] is not None and p["minutter"] > 0]
    if not gyldige:
        return None
    total_stat = sum(p[felt] for p in gyldige)
    total_min = sum(p["minutter"] for p in gyldige)
    if total_min <= 0:
        return None
    return round((total_stat / total_min) * 90.0, 2)


def beregn_spiller_pr90(
    raekker,
    spillernavn,
    aktuel_saeson,
    forrige_saeson=None,
    min_minutter=45,
    vaegt_aktuel=VAEGT_AKTUEL,
):
    spiller_norm = _normaliser_navn(spillernavn)
    if not spiller_norm:
        return None

    akt_liste = _spiller_raekker(raekker, spiller_norm, aktuel_saeson, min_minutter=min_minutter)
    for_liste = (
        _spiller_raekker(raekker, spiller_norm, forrige_saeson, min_minutter=min_minutter)
        if forrige_saeson
        else []
    )

    felter = (
        ("maal_pr_90", "maal"),
        ("skud_paa_maal_pr_90", "skud_paa_maal"),
        ("afleveringer_pr_90", "afleveringer"),
        ("redninger_pr_90", "redninger"),
        ("tacklinger_pr_90", "tacklinger"),
        ("frispark_begaaet_pr_90", "frispark_begaaet"),
        ("frispark_faaet_pr_90", "frispark_faaet"),
        ("kort_pr_90", "kort"),
        ("gule_kort_pr_90", "gule_kort"),
        ("roede_kort_pr_90", "roede_kort"),
    )
    resultat = {
        "spiller": str(spillernavn).strip(),
        "aktuel_saeson": str(aktuel_saeson),
        "forrige_saeson": str(forrige_saeson) if forrige_saeson else None,
        "kampe_aktuel": len(akt_liste),
        "kampe_forrige": len(for_liste),
    }
    for ud_noegle, felt in felter:
        resultat[ud_noegle] = _vaegtet_snit(
            _pr_90(akt_liste, felt),
            _pr_90(for_liste, felt),
            vaegt_aktuel=vaegt_aktuel,
        )
    return resultat
