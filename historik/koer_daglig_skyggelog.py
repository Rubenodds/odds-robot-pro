import json
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from historik.forslag_skyggelog import (
    auto_afgoer_skyggelog,
    koer_og_log_forslag,
    opsummer_laering,
)

_P = chr(46)
_ODDS_HOST = f"api{_P}the-odds-api{_P}com"
_FODBOLD_LIGAER = (
    "soccer_denmark_superliga",
    "soccer_epl",
    "soccer_spain_la_liga",
    "soccer_italy_serie_a",
    "soccer_germany_bundesliga",
    "soccer_france_ligue_one",
    "soccer_uefa_champs_league",
)


def _hent_json(url, timeout=25):
    req = Request(url, headers={"Accept": "application/json"})
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _konverter_odds_events(events):
    grupper = {}
    for ev in events or ():
        hjemme = str(ev.get("home_team") or "").strip()
        ude = str(ev.get("away_team") or "").strip()
        if not hjemme or not ude:
            continue
        kamp = f"{hjemme} - {ude}"
        for bm in ev.get("bookmakers") or ():
            bm_navn = str(bm.get("title") or bm.get("key") or "").strip()
            if not bm_navn:
                continue
            for mkt in bm.get("markets") or ():
                mkt_key = str(mkt.get("key") or "").strip().lower()
                if not mkt_key:
                    continue
                for out in mkt.get("outcomes") or ():
                    navn = str(out.get("name") or "").strip()
                    linje = out.get("point")
                    pris = out.get("price")
                    if not navn or pris is None:
                        continue
                    retning = ""
                    navn_lav = navn.lower()
                    if "under" in navn_lav:
                        retning = "under"
                    elif "over" in navn_lav:
                        retning = "over"
                    noegle = (kamp, mkt_key, navn_lav, str(linje), retning)
                    if noegle not in grupper:
                        grupper[noegle] = {
                            "kamp": kamp,
                            "hjemme": hjemme,
                            "ude": ude,
                            "marked": mkt_key,
                            "udfald": navn,
                            "retning": retning,
                            "linje": linje,
                            "noteringer": [],
                        }
                    grupper[noegle]["noteringer"].append(
                        {"bookmaker": bm_navn, "odds": pris}
                    )
    return list(grupper.values())


def _konverter_scores_events(events):
    resultater = []
    for ev in events or ():
        if not ev.get("completed"):
            continue
        hjemme = str(ev.get("home_team") or "").strip()
        ude = str(ev.get("away_team") or "").strip()
        scores = ev.get("scores") or []
        if not hjemme or not ude or len(scores) < 2:
            continue
        score_map = {}
        for post in scores:
            hold = str(post.get("name") or "").strip()
            if hold and post.get("score") is not None:
                score_map[hold] = post.get("score")
        if hjemme not in score_map or ude not in score_map:
            continue
        try:
            hm = int(float(score_map[hjemme]))
            um = int(float(score_map[ude]))
        except (TypeError, ValueError):
            continue
        resultater.append(
            {
                "kamp": f"{hjemme} - {ude}",
                "hjemme": hjemme,
                "ude": ude,
                "faerdig": True,
                "hjemme_maal": hm,
                "ude_maal": um,
            }
        )
    return resultater


def main():
    api_key = os.environ.get("ODDS_API_KEY", "").strip()
    if not api_key:
        print("Mangler ODDS_API_KEY i environment")
        return

    alle_udfald = []
    alle_resultater = []

    for liga in _FODBOLD_LIGAER:
        odds_params = urlencode(
            {
                "apiKey": api_key,
                "regions": "eu,uk",
                "markets": "h2h,totals,spreads",
                "oddsFormat": "decimal",
            }
        )
        odds_url = f"https://{_ODDS_HOST}/v4/sports/{liga}/odds/?{odds_params}"
        try:
            odds_data = _hent_json(odds_url)
            if isinstance(odds_data, list):
                alle_udfald.extend(_konverter_odds_events(odds_data))
        except Exception as fejl:
            print("Odds-opslag sprunget over for", liga, str(fejl))

        scores_params = urlencode({"apiKey": api_key, "daysFrom": "3"})
        scores_url = f"https://{_ODDS_HOST}/v4/sports/{liga}/scores/?{scores_params}"
        try:
            scores_data = _hent_json(scores_url)
            if isinstance(scores_data, list):
                alle_resultater.extend(_konverter_scores_events(scores_data))
        except Exception as fejl:
            print("Resultat-opslag sprunget over for", liga, str(fejl))

    if alle_udfald:
        koer_og_log_forslag(alle_udfald)
    if alle_resultater:
        auto_afgoer_skyggelog(alle_resultater)

    print("Hentede udfald:", len(alle_udfald), "Afgjorte kampe:", len(alle_resultater))
    print("Skyggelog status:", opsummer_laering())


if __name__ == "__main__":
    main()
