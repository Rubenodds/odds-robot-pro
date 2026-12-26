import os

from historik.forslag_skyggelog import (
    auto_afgoer_skyggelog,
    hent_kampresultater_json,
    koer_og_log_forslag,
    opsummer_laering,
)

_P = chr(46)


def main():
    odds_url = os.environ.get("ODDS_FEED_URL", "").strip()
    odds_token = os.environ.get("ODDS_FEED_TOKEN", "").strip()
    resultat_url = os.environ.get("RESULTAT_FEED_URL", "").strip()
    resultat_token = os.environ.get("RESULTAT_FEED_TOKEN", "").strip()

    if odds_url:
        dagens_poster = hent_kampresultater_json(odds_url, odds_token)
        if isinstance(dagens_poster, list) and dagens_poster:
            koer_og_log_forslag(dagens_poster)

    if resultat_url:
        resultater = hent_kampresultater_json(resultat_url, resultat_token)
        if isinstance(resultater, list) and resultater:
            auto_afgoer_skyggelog(resultater)

    status = opsummer_laering()
    print("Skyggelog status:", status)


if __name__ == "__main__":
    main()
