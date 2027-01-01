"""Forklarer praecist hvor hoeje fejlodds ligger paa danske licenser.

Bruger eksisterende filnavn afvigelse.py (ingen dublet-fil).
Roerer ikke app.py (2885t) eller laaste kernefiler.
Ingen fake/random data, ingen Supabase, ingen inaktivitetspause.
"""

from __future__ import annotations

from dataclasses import dataclass
import statistics
from typing import Iterable, Mapping, Optional

try:
    from odds_motor.kredit_vogter import er_spilbar_dansk_licens
except ImportError:
    _DANSKE_LICENS_FALLBACK = (
        "nordicbet",
        "betsson",
        "leovegas",
        "leovegas_se",
        "unibet_uk",
        "betfair_ex_eu",
    )

    def er_spilbar_dansk_licens(bookmaker_key: str) -> bool:
        return bookmaker_key.strip().lower() in _DANSKE_LICENS_FALLBACK


_P = chr(46)
MIN_STIKPROEVE = 3
MIN_HISTORIK_AFGJORTE = 5
NY_SPILLER_MINUTTER_GRAENSE = 270.0


@dataclass(frozen=True)
class OddsTilbud:
    bookmaker_key: str
    bookmaker_navn: str
    odds: float


@dataclass(frozen=True)
class AfvigelseForklaring:
    spiller_navn: str
    marked: str
    status: str
    top_bookmaker_key: str
    top_bookmaker_navn: str
    top_odds: float
    median_odds: float
    nr2_odds: float
    pinnacle_odds: Optional[float]
    afvigelse_mod_median_pct: float
    afvigelse_mod_nr2_pct: float
    impl_forskel_pct_point: float
    stikproeve_n: int
    ny_spiller: bool
    forklaring_tekst: str


def _impl_sandsynlighed_pct(odds: float) -> float:
    return (1.0 / odds) * 100.0


def forklar_afvigelse(
    *,
    spiller_navn: str,
    marked: str,
    tilbud: Iterable[Mapping[str, object]],
    saeson_minutter: Optional[float] = None,
    afgjorte_historik: int = 0,
    min_afvigelse_pct: float = 12.0,
) -> Optional[AfvigelseForklaring]:
    """Finder og forklarer hvor det hoejeste fejlodds ligger for en spiller."""
    gyldige: list[OddsTilbud] = []
    for raekke in tilbud:
        key = str(raekke.get("bookmaker_key", "")).strip().lower()
        navn = str(raekke.get("bookmaker_navn", key)).strip()
        raa_odds = raekke.get("odds")
        if not key or raa_odds is None or isinstance(raa_odds, bool):
            continue
        try:
            odds = float(raa_odds)
        except (TypeError, ValueError):
            continue
        if odds <= 1.01:
            continue
        gyldige.append(OddsTilbud(bookmaker_key=key, bookmaker_navn=navn, odds=odds))

    if len(gyldige) < MIN_STIKPROEVE:
        return None

    alle_odds = sorted((t.odds for t in gyldige), reverse=True)
    median_odds = float(statistics.median(alle_odds))
    pinnacle_post = next((t.odds for t in gyldige if t.bookmaker_key == "pinnacle"), None)

    dk_tilbud = sorted(
        (t for t in gyldige if er_spilbar_dansk_licens(t.bookmaker_key)),
        key=lambda t: t.odds,
        reverse=True,
    )
    if dk_tilbud:
        top = dk_tilbud[0]
        status = "SPILBAR_DK_LICENS"
    else:
        top = max(gyldige, key=lambda t: t.odds)
        status = "BENCHMARK_IKKE_SPILBAR_DK"

    oevrige = sorted((t.odds for t in gyldige if t is not top), reverse=True)
    nr2_odds = oevrige[0] if oevrige else median_odds

    afv_median_pct = ((top.odds / median_odds) - 1.0) * 100.0
    if afv_median_pct < min_afvigelse_pct:
        return None

    afv_nr2_pct = ((top.odds / nr2_odds) - 1.0) * 100.0
    impl_forskel = _impl_sandsynlighed_pct(median_odds) - _impl_sandsynlighed_pct(top.odds)
    ny_spiller = saeson_minutter is None or saeson_minutter < NY_SPILLER_MINUTTER_GRAENSE

    stempel = (
        "Spilbar dansk licens"
        if status == "SPILBAR_DK_LICENS"
        else "Kun benchmark (ikke dansk licens)"
    )
    pin_tekst = f" | Pinnacle: {pinnacle_post:.2f}" if pinnacle_post is not None else ""
    spiller_note = (
        "Ny/tynd spillerprofil (beholdt til manuelt tjek)."
        if ny_spiller
        else f"Saesonminutter: {int(saeson_minutter)}."
    )
    historik_note = (
        f"Historik: {afgjorte_historik} afgjorte."
        if afgjorte_historik >= MIN_HISTORIK_AFGJORTE
        else f"Historik: for tynd (n={afgjorte_historik}, kraever mindst {MIN_HISTORIK_AFGJORTE} afgjorte)."
    )

    tekst = (
        f"Fejlodds fundet hos {top.bookmaker_navn} ({stempel}) paa {marked} "
        f"for {spiller_navn}: {top.odds:.2f} mod median {median_odds:.2f} "
        f"(+{afv_median_pct:.1f} pct.) og nr. 2 paa {nr2_odds:.2f} "
        f"(+{afv_nr2_pct:.1f} pct., n={len(gyldige)}, "
        f"{impl_forskel:.1f} pct.point lavere impl. krav){pin_tekst}. "
        f"{spiller_note} {historik_note}"
    )

    return AfvigelseForklaring(
        spiller_navn=spiller_navn,
        marked=marked,
        status=status,
        top_bookmaker_key=top.bookmaker_key,
        top_bookmaker_navn=top.bookmaker_navn,
        top_odds=round(top.odds, 2),
        median_odds=round(median_odds, 2),
        nr2_odds=round(nr2_odds, 2),
        pinnacle_odds=round(pinnacle_post, 2) if pinnacle_post is not None else None,
        afvigelse_mod_median_pct=round(afv_median_pct, 1),
        afvigelse_mod_nr2_pct=round(afv_nr2_pct, 1),
        impl_forskel_pct_point=round(impl_forskel, 1),
        stikproeve_n=len(gyldige),
        ny_spiller=ny_spiller,
        forklaring_tekst=tekst,
    )
