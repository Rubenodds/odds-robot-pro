from math import exp, factorial, sqrt
import re

from udvidelser.bookmaker_filter import byg_danske_forslag_liste

try:
    from udvidelser.hold_event_laas import valg_matcher_kamp
except Exception:
    valg_matcher_kamp = None

_P = chr(46)

KATEGORI_MAP = {
    "h2h": "hovedmarked",
    "spreads": "hovedmarked",
    "totals": "hovedmarked",
    "btts": "kamp_maal",
    "draw_no_bet": "hovedmarked",
    "double_chance": "hovedmarked",
    "alternate_totals": "kamp_maal",
    "team_totals": "hold_og_halvleg",
    "h2h_h1": "hold_og_halvleg",
    "totals_h1": "hold_og_halvleg",
    "spreads_h1": "hold_og_halvleg",
}


def _komma(tal, decimaler=2):
    return str(round(float(tal), decimaler)).replace(_P, ",")


def _til_tal(vaerdi):
    try:
        return float(vaerdi)
    except (TypeError, ValueError):
        return None


def _split_hold(post):
    hjemme = str(
        post.get("hjemme") or post.get("home_team") or post.get("hjemmehold") or ""
    ).strip()
    ude = str(
        post.get("ude") or post.get("away_team") or post.get("udehold") or ""
    ).strip()
    if hjemme and ude:
        return hjemme, ude
    kamp = str(post.get("kamp") or post.get("event") or "").strip()
    if kamp:
        dele = re.split(
            r"\s+(?:vs" + _P + r"?|v" + _P + r"?|-|–)\s+",
            kamp,
            maxsplit=1,
            flags=re.IGNORECASE,
        )
        if len(dele) == 2:
            return dele[0].strip(), dele[1].strip()
    return hjemme, ude


def _post_matcher_kamp(post):
    if valg_matcher_kamp is None or not isinstance(post, dict):
        return True
    hjemme, ude = _split_hold(post)
    if not (hjemme and ude):
        return True
    kamp_eid = post.get("kamp_event_id") or post.get("event_id") or post.get("kamp_id")
    return valg_matcher_kamp(
        post,
        hjemme,
        ude,
        kamp_event_id=kamp_eid,
        krev_event_id=bool(kamp_eid),
    )


def klassificer_marked(marked_navn):
    tekst = str(marked_navn or "").strip().lower()
    if tekst in KATEGORI_MAP:
        return KATEGORI_MAP[tekst]
    if tekst.startswith("player_"):
        return "spiller"
    if "_h1" in tekst or "_h2" in tekst or "half" in tekst:
        return "hold_og_halvleg"
    if "team_total" in tekst or "corner" in tekst or "card" in tekst:
        return "hold_og_halvleg"
    return "oevrige"


def beregn_rangscore(post):
    edge_pct = float(post.get("edge_pct") or 0.0)
    n = max(int(post.get("n") or 0), 1)
    odds = float(post.get("odds") or 0.0)
    nr_2 = float(post.get("nr_2") or 0.0)

    stikproeve_faktor = min(sqrt(n / 10.0), 1.4)
    nr2_edge_pct = ((odds / nr_2) - 1.0) * 100.0 if nr_2 > 1.0 else 0.0
    effektiv_edge = (edge_pct * 0.65) + (max(nr2_edge_pct, 0.0) * 0.35)
    return round(effektiv_edge * stikproeve_faktor, 2)


def _poisson_over(lambda_val, linje):
    if lambda_val <= 0.0:
        return 0.0
    graense = int(float(linje) // 1)
    kumulativ = 0.0
    for k in range(graense + 1):
        kumulativ += (exp(-lambda_val) * (lambda_val ** k)) / factorial(k)
    return max(0.0, min(1.0, 1.0 - kumulativ))


def _evaluer_spiller(post, seneste_vindue=5, min_kampe=5, min_minutter=45):
    stat_noegle = post.get("stat_noegle", "skud")
    linje = _til_tal(post.get("linje"))
    if linje is None:
        return None

    gyldige = []
    for kamp in post.get("kamp_logs") or ():
        minutter = _til_tal(kamp.get("minutter"))
        stat = _til_tal(kamp.get(stat_noegle))
        if minutter is None or stat is None or minutter < min_minutter:
            continue
        gyldige.append(
            {
                "minutter": minutter,
                "stat": stat,
                "felt_beroeringer": _til_tal(kamp.get("felt_beroeringer")),
            }
        )

    antal = len(gyldige)
    if antal < min_kampe:
        return None

    total_stat = sum(k["stat"] for k in gyldige)
    total_min = sum(k["minutter"] for k in gyldige)
    if total_min <= 0:
        return None

    snit_pr_90 = (total_stat / total_min) * 90.0
    vindue = gyldige[: min(seneste_vindue, antal)]
    traef = sum(1 for k in vindue if k["stat"] > linje)
    if (traef / float(len(vindue))) < 0.4:
        return None

    en_plus = sum(1 for k in vindue if k["stat"] >= 1.0)
    snit_min = sum(k["minutter"] for k in vindue) / len(vindue)
    seneste_3 = [
        int(k["stat"]) if k["stat"].is_integer() else round(k["stat"], 1)
        for k in vindue[:3]
    ]

    forventet = snit_pr_90 * (snit_min / 90.0)
    samlet_p = ((traef / float(len(vindue))) * 0.60) + (
        _poisson_over(forventet, linje) * 0.40
    )
    if samlet_p <= 0.01:
        return None

    fair_odds = 1.0 / samlet_p
    odds = float(post.get("odds") or 0.0)
    form_edge_pct = ((odds / fair_odds) - 1.0) * 100.0
    if form_edge_pct < 5.0:
        return None

    grunde = [
        "Pris: "
        + str(post.get("bookmaker", ""))
        + " giver "
        + _komma(odds, 2)
        + " mod median "
        + _komma(post.get("median", 0.0), 2)
        + " og nr. 2 "
        + _komma(post.get("nr_2", 0.0), 2)
        + " (n="
        + str(post.get("n", 0))
        + ", +"
        + _komma(post.get("edge_pct", 0.0), 1)
        + " pct.).",
        "Hvorfor for hoejt sat: Model-fair odds ligger omkring "
        + _komma(fair_odds, 2)
        + " (+"
        + _komma(form_edge_pct, 1)
        + " pct. over fair), fordi nyere form ("
        + str(traef)
        + "/"
        + str(len(vindue))
        + " over "
        + _komma(linje, 1)
        + ") ligger over saesonsnittet ("
        + _komma(snit_pr_90, 2)
        + " pr. 90 min).",
        "Seneste 3 kampe: "
        + ", ".join(str(x) for x in seneste_3)
        + " (1+ i "
        + str(en_plus)
        + "/"
        + str(len(vindue))
        + ", snit "
        + str(round(snit_min))
        + " min).",
    ]

    forrige = gyldige[3:15]
    if forrige:
        sum_3 = sum(k["stat"] for k in gyldige[:3])
        sum_forrige = sum(k["stat"] for k in forrige)
        grunde.append(
            "Udvikling: "
            + _komma(sum_3, 1)
            + " i seneste 3 mod "
            + _komma(sum_forrige, 1)
            + " i de foregaaende "
            + str(len(forrige))
            + "."
        )

    beroeringer = [
        k["felt_beroeringer"] for k in gyldige if k["felt_beroeringer"] is not None
    ]
    if beroeringer:
        grunde.append(
            "Beroeringer i feltet: "
            + str(round(sum(beroeringer)))
            + " over "
            + str(len(beroeringer))
            + " kampe."
        )

    mod_data = post.get("modstander_data")
    if isinstance(mod_data, dict):
        mod_navn = str(mod_data.get("navn") or "").strip()
        mod_tilladt = _til_tal(mod_data.get("tilladt_pr_90"))
        if mod_navn and mod_tilladt is not None:
            grunde.append(
                mod_navn
                + " tillader "
                + _komma(mod_tilladt, 1)
                + " pr. kamp."
            )

    return {
        "fair_odds": round(fair_odds, 2),
        "form_edge_pct": round(form_edge_pct, 1),
        "hvorfor_for_hoejt": grunde,
    }


def koer_forslag_pipeline(
    udfald_poster,
    min_edge_pct=0.0,
    min_stikproeve=3,
    maks_total=12,
    maks_pr_kategori=None,
    ekstra_domaener=None,
    ekstra_navne=None,
):
    danske = byg_danske_forslag_liste(
        udfald_poster,
        min_edge_pct=min_edge_pct,
        min_stikproeve=min_stikproeve,
        ekstra_domaener=ekstra_domaener,
        ekstra_navne=ekstra_navne,
    )

    kvoter = {
        "hovedmarked": 4,
        "kamp_maal": 3,
        "hold_og_halvleg": 3,
        "spiller": 2,
        "oevrige": 2,
    }
    if maks_pr_kategori:
        kvoter.update(maks_pr_kategori)

    kandidater = []
    for post in danske:
        if not _post_matcher_kamp(post):
            continue
        marked = post.get("market") or post.get("marked")
        kat = klassificer_marked(marked)
        kopi = dict(post)
        kopi["kategori"] = kat
        kopi["rangscore"] = beregn_rangscore(kopi)

        if kat == "spiller":
            analyse = _evaluer_spiller(kopi)
            if analyse is None:
                continue
            kopi.update(analyse)
        else:
            kopi["hvorfor_for_hoejt"] = [
                "Pris: "
                + str(kopi.get("bookmaker", ""))
                + " giver "
                + _komma(kopi.get("odds", 0.0), 2)
                + " mod median "
                + _komma(kopi.get("median", 0.0), 2)
                + " og nr. 2 "
                + _komma(kopi.get("nr_2", 0.0), 2)
                + " (n="
                + str(kopi.get("n", 0))
                + ", +"
                + _komma(kopi.get("edge_pct", 0.0), 1)
                + " pct.)."
            ]
        kandidater.append(kopi)

    kandidater.sort(key=lambda r: r["rangscore"], reverse=True)

    valgte = []
    kat_taeller = {}
    kamp_marked_taeller = {}
    for post in kandidater:
        if len(valgte) >= maks_total:
            break
        kat = post["kategori"]
        if kat_taeller.get(kat, 0) >= kvoter.get(kat, 2):
            continue
        kamp = str(post.get("kamp") or post.get("event") or "").strip().lower()
        marked = str(post.get("market") or post.get("marked") or "").strip().lower()
        noegle = (kamp, marked)
        if kamp and marked and kamp_marked_taeller.get(noegle, 0) >= 1:
            continue
        valgte.append(post)
        kat_taeller[kat] = kat_taeller.get(kat, 0) + 1
        if kamp and marked:
            kamp_marked_taeller[noegle] = kamp_marked_taeller.get(noegle, 0) + 1

    return valgte
