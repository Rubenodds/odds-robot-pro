import re
import unicodedata

_P = chr(46)
_STOJORD = {
    "fc",
    "afc",
    "cf",
    "sc",
    "ac",
    "fk",
    "bk",
    "if",
    "sk",
    "and",
    "the",
}
_NEUTRALE_ORD = (
    "over",
    "under",
    "uafgjort",
    "draw",
    "btts",
    "begge hold",
    "both teams",
    "ja",
    "nej",
    "yes",
    "no",
)
_NEUTRAL_MOENSTER = re.compile(
    r"\b(?:" + "|".join(re.escape(o) for o in _NEUTRALE_ORD) + r")\b"
)


def _normaliser(tekst):
    raa = str(tekst or "").lower()
    raa = raa.replace("&", " and ")
    raa = raa.replace("æ", "ae").replace("ø", "o").replace("å", "aa")
    raa = unicodedata.normalize("NFKD", raa).encode("ascii", "ignore").decode("ascii")
    raa = re.sub(r"\[[^\]]*\]", " ", raa)
    raa = re.sub(r"[+-]?\d+(?:[.,]\d+)?", " ", raa)
    raa = re.sub(r"[^a-z0-9\s]", " ", raa)
    dele = [d for d in raa.split() if d and d not in _STOJORD]
    return " ".join(dele) if dele else " ".join(raa.split())


def _er_holdmarked(valg_tekst, marked):
    m = str(marked or "").lower()
    v = str(valg_tekst or "").lower()
    if m.startswith("player_") or "spiller" in m or "scorer" in m:
        return False
    if "handicap" in m or "spread" in m or m in {"h2h", "1x2"}:
        return not _NEUTRAL_MOENSTER.search(v)
    if "[handicap]" in v or "[spread]" in v:
        return True
    if _NEUTRAL_MOENSTER.search(v):
        return False
    return False


def valg_matcher_kamp(valg, hjemmehold, udehold, kamp_event_id=None, krev_event_id=True):
    if not isinstance(valg, dict):
        return False

    valg_eid = valg.get("event_id") or valg.get("kamp_id")
    if kamp_event_id:
        if not valg_eid:
            if krev_event_id:
                return False
        elif str(valg_eid).strip() != str(kamp_event_id).strip():
            return False

    valg_tekst = str(
        valg.get("selection")
        or valg.get("valg")
        or valg.get("udfald")
        or valg.get("name")
        or valg.get("spil")
        or ""
    ).strip()
    marked = str(
        valg.get("marked")
        or valg.get("market")
        or valg.get("markedskategori")
        or ""
    ).strip()

    if not _er_holdmarked(valg_tekst, marked):
        return True

    valg_ord = _normaliser(valg_tekst).split()
    if not valg_ord:
        return False

    for hold in (hjemmehold, udehold):
        hold_ord = _normaliser(hold).split()
        if hold_ord and valg_ord == hold_ord:
            return True
    return False


def filtrer_valg_til_kamp(
    kandidater, hjemmehold, udehold, kamp_event_id=None, krev_event_id=True
):
    return [
        k
        for k in (kandidater or [])
        if valg_matcher_kamp(
            k,
            hjemmehold,
            udehold,
            kamp_event_id=kamp_event_id,
            krev_event_id=krev_event_id,
        )
    ]
