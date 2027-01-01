"""Aerlig vurdering af brugerens faktiske Byg Vaeddemal-valg i Mappe 3.

Erstatter skalerede maal-odds og dublet-forslag i eksisterende
odds_motor/byg_kupon.py. Roerer ikke app.py (2885t) eller laaste kernefiler.
Ingen fake/random/skalerede data, ingen Supabase, ingen inaktivitetspause.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Optional
import streamlit as st

_P = chr(46)
MAPPE3_MIN_SANDSYNLIGHED = 0.50


def _dk_tal(val: float, dec: int = 2) -> str:
    return f"{float(val):.{dec}f}".replace(_P, ",")


def _til_float(raw: object) -> Optional[float]:
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, str):
        raw = raw.strip().replace(",", _P)
        if not raw:
            return None
    try:
        tal = float(raw)
    except (TypeError, ValueError):
        return None
    return tal if tal > 1.01 else None


def _normaliser_spiltekst(tekst: str) -> set[str]:
    """Udtraekker kanoniske noegleord saa dublet-spil genkendes."""
    ren = (
        str(tekst or "")
        .lower()
        .replace(",", _P)
        .replace("over 1.5", "over_1_5")
        .replace("over 1 maal", "over_1_5")
        .replace("over 1 mål", "over_1_5")
        .replace("over 2.5", "over_2_5")
        .replace("over 2 maal", "over_2_5")
        .replace("over 2 mål", "over_2_5")
        .replace("begge hold scorer", "btts_ja")
        .replace("btts", "btts_ja")
    )
    tokens: set[str] = set()
    for noegle in ("over_1_5", "over_2_5", "btts_ja", "1x", "x2", "vinder", "resultat"):
        if noegle in ren:
            tokens.add(noegle)
    return tokens


@dataclass(frozen=True)
class KuponVurdering:
    kamp: str
    valgt_spil: str
    spillet_odds: float
    impl_sandsynlighed_pct: float
    overskrift: str
    analyse_tekst: str
    aegte_alternativer: tuple[dict[str, object], ...]


def vurder_spillet_byg_vaeddemal(
    *,
    kamp: str,
    valgt_spil: str,
    spillet_odds: object,
    live_alternativer: Iterable[Mapping[str, object]] = (),
    fair_odds: object = None,
    kamp_note: str = "",
) -> Optional[KuponVurdering]:
    """Kvitterer for brugerens faktiske spil uden skalerede forslag."""
    odds = _til_float(spillet_odds)
    if odds is None:
        return None
    fair = _til_float(fair_odds)
    impl_pct = round((1.0 / odds) * 100.0, 1)
    egne_tokens = _normaliser_spiltekst(valgt_spil)

    overskrift = (
        f"Flot odds paa {kamp}: {valgt_spil} @ {_dk_tal(odds)} "
        f"(impl. {_dk_tal(impl_pct, 1)}%)"
    )
    dele = [
        f"Du har spillet {valgt_spil} til {_dk_tal(odds)} (kraever {_dk_tal(impl_pct, 1)}% hitrate).",
    ]
    if fair is not None:
        ev_pct = ((odds / fair) - 1.0) * 100.0
        dele.append(
            f"Mod hentet fair odds {_dk_tal(fair)} svarer det til {_dk_tal(ev_pct, 1)}% EV."
        )
    else:
        dele.append("Ingen hentet fair-pris endnu - ingen skalerede gaette-odds vist.")
    if kamp_note.strip():
        dele.append(kamp_note.strip())

    godkendte: list[dict[str, object]] = []
    for alt in live_alternativer or ():
        if not isinstance(alt, Mapping):
            continue
        alt_odds = _til_float(alt.get("live_odds"))
        if alt_odds is None:
            continue
        if (1.0 / alt_odds) < MAPPE3_MIN_SANDSYNLIGHED:
            continue
        alt_navn = str(alt.get("spil", "")).strip()
        if not alt_navn:
            continue
        alt_tokens = _normaliser_spiltekst(alt_navn)
        if egne_tokens and alt_tokens and alt_tokens == egne_tokens:
            continue
        godkendte.append(
            {
                "spil": alt_navn,
                "live_odds": round(alt_odds, 2),
                "impl_pct": round((1.0 / alt_odds) * 100.0, 1),
                "bookmaker": str(alt.get("bookmaker", "")).strip(),
            }
        )

    return KuponVurdering(
        kamp=str(kamp or "").strip(),
        valgt_spil=str(valgt_spil or "").strip(),
        spillet_odds=round(odds, 2),
        impl_sandsynlighed_pct=impl_pct,
        overskrift=overskrift,
        analyse_tekst=" ".join(dele),
        aegte_alternativer=tuple(godkendte),
    )


def vis_byg_kupon_vurdering(
    *,
    kamp: str,
    valgt_spil: str,
    spillet_odds: object,
    live_alternativer: Iterable[Mapping[str, object]] = (),
    fair_odds: object = None,
    kamp_note: str = "",
) -> Optional[KuponVurdering]:
    """Viser vurderingen direkte i Streamlit uden skalerede forslag."""
    vurdering = vurder_spillet_byg_vaeddemal(
        kamp=kamp,
        valgt_spil=valgt_spil,
        spillet_odds=spillet_odds,
        live_alternativer=live_alternativer,
        fair_odds=fair_odds,
        kamp_note=kamp_note,
    )
    if vurdering is None:
        return None
    st.markdown(f"**{vurdering.overskrift}**")
    st.caption(vurdering.analyse_tekst)
    for alt in vurdering.aegte_alternativer:
        bm = f" ({alt['bookmaker']})" if alt["bookmaker"] else ""
        st.caption(
            f"Hentet live-alternativ over 50%-gulv: {alt['spil']} @ "
            f"{_dk_tal(float(alt['live_odds']))} (impl. {_dk_tal(float(alt['impl_pct']), 1)}%){bm}"
        )
    return vurdering
