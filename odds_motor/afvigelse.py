"""Afvigelses- og vaerdiberegning inkl. dansk-licenseret fejlodds-forklaring.

Indeholder alle oprindelige funktioner (gyldigt_odds, dk_tal,
beregn_fair_odds_gruppe, beregn_reel_vaerdi, anbefal_indsats) samt
forklar_afvigelse() til danske licenser og nye spillere.
Roerer ikke app.py (2885t) eller laaste kernefiler.
Ingen fake/random data, ingen Supabase, ingen inaktivitetspause.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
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


def gyldigt_odds(raw):
    if isinstance(raw, dict):
        raw = raw.get("value", raw.get("displayValue"))
    if raw is None or raw == "":
        return None
    if isinstance(raw, str):
        raw = raw.strip().replace(",", _P)
    try:
        val = float(raw)
        return val if math.isfinite(val) and val > 1.0 else None
    except (TypeError, ValueError):
        return None


def dk_tal(val, dec=2):
    if val is None:
        return "-"
    return f"{val:.{dec}f}".replace(_P, ",")


def beregn_fair_odds_gruppe(udfald_odds):
    gyldige = {
        str(k): o
        for k, v in (udfald_odds or {}).items()
        if (o := gyldigt_odds(v)) is not None
    }
    if len(gyldige) < 2:
        return None
    ra_impl = {k: 1.0 / v for k, v in gyldige.items()}
    total = sum(ra_impl.values())
    if total <= 0.0:
        return None
    return {
        "fair_odds": {k: round(total / p, 2) for k, p in ra_impl.items()},
        "margin_pct": round((total - 1.0) * 100.0, 2),
    }


def beregn_reel_vaerdi(top_odds, fair_odds, naest_hoejeste, kamp_odds=None):
    top = gyldigt_odds(top_odds)
    fair = gyldigt_odds(fair_odds)
    nr2 = gyldigt_odds(naest_hoejeste)
    if top is None or fair is None or nr2 is None:
        return None
    ref = gyldigt_odds(kamp_odds)
    if ref is not None and top < round(ref * 0.5, 4):
        return None
    ev_pct = round(((top / fair) - 1.0) * 100.0, 1)
    spring_nr2_pct = round(((top / nr2) - 1.0) * 100.0, 1)
    return {
        "reel_ev_pct": ev_pct,
        "fair_odds": round(fair, 2),
        "spring_nr2_pct": spring_nr2_pct,
        "er_reel_vaerdi": ev_pct > 0.0 and spring_nr2_pct > 0.0,
    }


def anbefal_indsats(
    top_odds,
    fair_odds,
    n_afgjorte=0,
    bankroll_kr=2500.0,
    standard_kr=100.0,
    min_spil_foer_justering=30,
    kelly_broek=0.25,
    min_kr=25.0,
    maks_kr=200.0,
    kamp_odds=None,
):
    odds = gyldigt_odds(top_odds)
    fair = gyldigt_odds(fair_odds)
    if odds is None or fair is None:
        return None
    ref = gyldigt_odds(kamp_odds)
    if ref is not None and odds < round(ref * 0.5, 4):
        return None
    ev_pct = round(((odds / fair) - 1.0) * 100.0, 1)
    n_spil = int(n_afgjorte)
    if n_spil < int(min_spil_foer_justering):
        return {
            "indsats_kr": round(float(standard_kr), 2),
            "ev_pct": ev_pct,
            "handling": "behold_standard",
            "grund": f"For faa afgjorte spil (n={n_spil} < {int(min_spil_foer_justering)}).",
        }
    fuld_kelly = ((odds * (1.0 / fair)) - 1.0) / (odds - 1.0)
    if fuld_kelly <= 0.0:
        return {
            "indsats_kr": 0.0,
            "ev_pct": ev_pct,
            "handling": "spring_over",
            "grund": f"Ingen reel vaerdi over fair odds (EV {dk_tal(ev_pct, 1)}%).",
        }
    afrundet = round((float(bankroll_kr) * fuld_kelly * float(kelly_broek)) / 25.0) * 25.0
    styret_kr = max(float(min_kr), min(float(maks_kr), afrundet))
    if styret_kr > float(standard_kr):
        handling = "oeg"
    elif styret_kr < float(standard_kr):
        handling = "minimer"
    else:
        handling = "behold_standard"
    return {
        "indsats_kr": round(styret_kr, 2),
        "ev_pct": ev_pct,
        "handling": handling,
        "grund": f"Kvart-Kelly ved EV {dk_tal(ev_pct, 1)}% og odds {dk_tal(odds)} (n={n_spil}).",
    }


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
        odds = gyldigt_odds(raekke.get("odds"))
        if not key or odds is None or odds <= 1.01:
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
    pin_tekst = f" | Pinnacle: {pin_val}" if (pin_val := dk_tal(pinnacle_post) if pinnacle_post is not None else None) else ""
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
        f"for {spiller_navn}: {dk_tal(top.odds)} mod median {dk_tal(median_odds)} "
        f"(+{dk_tal(afv_median_pct, 1)} pct.) og nr. 2 paa {dk_tal(nr2_odds)} "
        f"(+{dk_tal(afv_nr2_pct, 1)} pct., n={len(gyldige)}, "
        f"{dk_tal(impl_forskel, 1)} pct.point lavere impl. krav){pin_tekst}. "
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
