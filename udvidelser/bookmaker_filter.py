from statistics import median

_P = chr(46)

DK_TILLADTE_DOMAENER = frozenset(
    {
        "bet25" + _P + "dk",
        "derby25" + _P + "dk",
        "888sport" + _P + "dk",
        "888" + _P + "dk",
        "bet365" + _P + "dk",
        "unibet" + _P + "dk",
        "betinia" + _P + "dk",
        "comeon" + _P + "dk",
        "danskespil" + _P + "dk",
        "oddset" + _P + "dk",
        "nordicbet" + _P + "dk",
        "leovegas" + _P + "dk",
        "expekt" + _P + "dk",
        "mrgreen" + _P + "dk",
    }
)

DK_TILLADTE_NAVNE = frozenset(
    {
        "bet25",
        "derby25",
        "888sport",
        "888",
        "bet365",
        "unibet",
        "betinia",
        "comeon",
        "danskespil",
        "danske spil",
        "oddset",
        "nordicbet",
        "leovegas",
        "expekt",
        "mrgreen",
    }
)


def _normaliser_navn(raat_navn):
    tekst = str(raat_navn or "").strip().lower()
    if tekst.startswith("www" + _P):
        tekst = tekst[4:]
    return tekst


def er_dansk_bookmaker(bookmaker_navn, ekstra_domaener=None, ekstra_navne=None):
    navn = _normaliser_navn(bookmaker_navn)
    if not navn:
        return False
    domaener = DK_TILLADTE_DOMAENER | frozenset(ekstra_domaener or ())
    navne = DK_TILLADTE_NAVNE | frozenset(ekstra_navne or ())
    if navn in domaener or navn in navne:
        return True
    rod = navn.split(_P)[0]
    return navn.endswith(_P + "dk") and rod in navne


def _gyldigt_odds(vaerdi):
    try:
        tal = float(vaerdi)
    except (TypeError, ValueError):
        return None
    return tal if tal > 1.0 else None


def byg_dansk_forslag(
    noteringer,
    min_edge_pct=0.0,
    min_stikproeve=3,
    ekstra_domaener=None,
    ekstra_navne=None,
):
    alle_gyldige = []
    danske_gyldige = []

    for post in noteringer or ():
        odds = _gyldigt_odds(post.get("odds"))
        udbyder = post.get("bookmaker", "")
        if odds is None or not str(udbyder).strip():
            continue
        par = {"bookmaker": str(udbyder).strip(), "odds": odds}
        alle_gyldige.append(par)
        if er_dansk_bookmaker(udbyder, ekstra_domaener, ekstra_navne):
            danske_gyldige.append(par)

    n = len(alle_gyldige)
    if n < min_stikproeve or not danske_gyldige:
        return None

    bedste_dk = max(danske_gyldige, key=lambda p: p["odds"])
    ref_median = float(median(p["odds"] for p in alle_gyldige))
    sorteret = sorted((p["odds"] for p in alle_gyldige), reverse=True)
    nr_2 = sorteret[1] if len(sorteret) > 1 else ref_median

    edge_pct = ((bedste_dk["odds"] / ref_median) - 1.0) * 100.0
    if edge_pct < float(min_edge_pct):
        return None

    return {
        "bookmaker": bedste_dk["bookmaker"],
        "odds": round(bedste_dk["odds"], 2),
        "median": round(ref_median, 2),
        "nr_2": round(nr_2, 2),
        "n": n,
        "edge_pct": round(edge_pct, 1),
    }


def byg_danske_forslag_liste(
    udfald_poster,
    min_edge_pct=0.0,
    min_stikproeve=3,
    ekstra_domaener=None,
    ekstra_navne=None,
):
    resultat = []
    for post in udfald_poster or ():
        forslag = byg_dansk_forslag(
            post.get("noteringer"),
            min_edge_pct=min_edge_pct,
            min_stikproeve=min_stikproeve,
            ekstra_domaener=ekstra_domaener,
            ekstra_navne=ekstra_navne,
        )
        if forslag is None:
            continue
        samlet = {k: v for k, v in post.items() if k != "noteringer"}
        samlet.update(forslag)
        resultat.append(samlet)
    resultat.sort(key=lambda r: r["edge_pct"], reverse=True)
    return resultat
