import streamlit as st

from udvidelser.bet_builder_forslag import byg_bet_builder

_P = chr(46)
VIS_BET_BUILDER = True

GRUPPE_ETIKETTER = (
    ("maal_og_assist", "Spiller scorer / maal eller assist"),
    ("skud", "Skud paa maal / skud"),
    ("forseelser", "Forseelser begaaet og imod"),
    ("kort", "Kort"),
    ("kamp_maal", "BTTS / over-under maal"),
)
_ETIKET_MAP = dict(GRUPPE_ETIKETTER)


def _komma(tal, decimaler=2):
    return str(round(float(tal), decimaler)).replace(_P, ",")


def vis_bet_builder_panel(kandidater, hjemmehold, udehold, kamp_event_id):
    if not VIS_BET_BUILDER:
        return
    st.subheader("Bet Builder (samme kamp)")
    valgte_grupper = st.multiselect(
        "Vaelg markeder til Bet Builder",
        options=[noegle for noegle, _ in GRUPPE_ETIKETTER],
        default=["maal_og_assist", "skud"],
        format_func=lambda g: _ETIKET_MAP.get(g, g),
        key="bb_grupper_" + str(kamp_event_id or "ingen"),
    )
    maal_odds = st.number_input(
        "Oensket ca. odds",
        min_value=1.50,
        max_value=200.00,
        value=10.00,
        step=0.50,
        key="bb_maal_" + str(kamp_event_id or "ingen"),
    )
    resultat = byg_bet_builder(
        kandidater=kandidater,
        hjemmehold=hjemmehold,
        udehold=udehold,
        kamp_event_id=kamp_event_id,
        maal_odds=maal_odds,
        valgte_grupper=valgte_grupper,
    )
    if resultat is None:
        st.info(
            "Ikke nok reelle markeder paa denne kamp (med matchende event_id) "
            "inden for de valgte markeder."
        )
        return

    st.write(
        "Kamp: "
        + resultat["kamp"]
        + " | Ben: "
        + str(resultat["antal_ben"])
        + " | Estimeret odds: "
        + _komma(resultat["estimeret_samlet_odds"], 2)
        + " (raat produkt: "
        + _komma(resultat["raat_produkt_odds"], 2)
        + ", korrelationsfaktor: "
        + _komma(resultat["korrelations_faktor"], 3)
        + ")"
    )
    if not resultat["naaede_maal_odds"]:
        st.caption(
            "Reelle markeder paa kampen naaede ikke maal-odds "
            + _komma(resultat["maal_odds"], 2)
            + " (mangler faktor "
            + _komma(resultat["mangler_faktor"], 2)
            + "). Ingen kunstige ben tilfoejet."
        )
    st.caption(resultat["pris_status"])

    for idx, ben in enumerate(resultat["ben"], start=1):
        marked = str(ben.get("market") or ben.get("marked") or "")
        valg = str(ben.get("selection") or ben.get("spiller") or ben.get("player") or "")
        linje = str(ben.get("linje") or ben.get("line") or "")
        odds_txt = _komma(ben.get("odds") or 0.0, 2)
        sub_txt = " | Sub-garanti aktiv" if ben.get("sub_garanti") else ""
        dele = [marked, valg]
        if linje:
            dele.append("linje " + linje)
        st.write(str(idx) + ". " + " | ".join(d for d in dele if d) + " | odds " + odds_txt + sub_txt)
