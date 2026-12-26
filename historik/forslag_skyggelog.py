from datetime import datetime
import json
from pathlib import Path

from udvidelser.samlet_forslag_pipeline import koer_forslag_pipeline

_P = chr(46)
STANDARD_LOGFIL = Path("historik") / ("skyggelog_forslag" + _P + "jsonl")


def _nu_tekst():
    return datetime.now().strftime("%d-%m-%Y %H:%M")


def _forslag_id(post):
    dele = [
        str(post.get("kamp") or post.get("event") or "").strip().lower(),
        str(post.get("market") or post.get("marked") or "").strip().lower(),
        str(post.get("udfald") or post.get("spiller") or "").strip().lower(),
        str(post.get("linje") if post.get("linje") is not None else "").strip(),
        str(post.get("bookmaker") or "").strip().lower(),
    ]
    return "|".join(dele)


def _laes_alle(logfil):
    sti = Path(logfil)
    if not sti.exists():
        return []
    poster = []
    with sti.open("r", encoding="utf-8") as fh:
        for linje in fh:
            tekst = linje.strip()
            if not tekst:
                continue
            poster.append(json.loads(tekst))
    return poster


def _skriv_alle(logfil, poster):
    sti = Path(logfil)
    sti.parent.mkdir(parents=True, exist_ok=True)
    with sti.open("w", encoding="utf-8") as fh:
        for post in poster:
            fh.write(json.dumps(post, ensure_ascii=False) + "\n")


def koer_og_log_forslag(
    udfald_poster,
    logfil=STANDARD_LOGFIL,
    min_edge_pct=0.0,
    min_stikproeve=3,
    maks_total=12,
):
    valgte = koer_forslag_pipeline(
        udfald_poster,
        min_edge_pct=min_edge_pct,
        min_stikproeve=min_stikproeve,
        maks_total=maks_total,
    )
    eksisterende = _laes_alle(logfil)
    kendte_ider = {p.get("id") for p in eksisterende}

    for post in valgte:
        fid = _forslag_id(post)
        if fid in kendte_ider:
            continue
        eksisterende.append(
            {
                "id": fid,
                "oprettet": _nu_tekst(),
                "kamp": post.get("kamp") or post.get("event") or "",
                "marked": post.get("market") or post.get("marked") or "",
                "kategori": post.get("kategori") or "",
                "udfald": post.get("udfald") or post.get("spiller") or "",
                "linje": post.get("linje"),
                "bookmaker": post.get("bookmaker") or "",
                "odds": post.get("odds"),
                "fair_odds": post.get("fair_odds"),
                "edge_pct": post.get("edge_pct"),
                "spillet": False,
                "status": "afventer",
                "enhed_resultat": None,
            }
        )
        kendte_ider.add(fid)

    _skriv_alle(logfil, eksisterende)
    return valgte


def marker_spillet(forslag_id, spillet=True, logfil=STANDARD_LOGFIL):
    poster = _laes_alle(logfil)
    fundet = False
    for post in poster:
        if post.get("id") == forslag_id:
            post["spillet"] = bool(spillet)
            fundet = True
    if fundet:
        _skriv_alle(logfil, poster)
    return fundet


def afgoer_skyggelog(forslag_id, udfald_status, logfil=STANDARD_LOGFIL):
    tilladte = {"vandt", "tabt", "push"}
    status = str(udfald_status or "").strip().lower()
    if status not in tilladte:
        return False

    poster = _laes_alle(logfil)
    fundet = False
    for post in poster:
        if post.get("id") != forslag_id:
            continue
        odds = float(post.get("odds") or 0.0)
        if odds <= 1.0:
            continue
        post["status"] = status
        if status == "vandt":
            post["enhed_resultat"] = round(odds - 1.0, 3)
        elif status == "tabt":
            post["enhed_resultat"] = -1.0
        else:
            post["enhed_resultat"] = 0.0
        fundet = True
    if fundet:
        _skriv_alle(logfil, poster)
    return fundet


def opsummer_laering(logfil=STANDARD_LOGFIL):
    afgjorte = [
        p
        for p in _laes_alle(logfil)
        if p.get("status") in {"vandt", "tabt", "push"}
        and p.get("enhed_resultat") is not None
    ]

    def _opsummer_gruppe(gruppe):
        antal = len(gruppe)
        if antal == 0:
            return {"antal": 0, "netto_enheder": 0.0, "roi_pct": 0.0}
        netto = sum(float(p["enhed_resultat"]) for p in gruppe)
        return {
            "antal": antal,
            "netto_enheder": round(netto, 2),
            "roi_pct": round((netto / float(antal)) * 100.0, 1),
        }

    return {
        "alle_viste": _opsummer_gruppe(afgjorte),
        "spillede": _opsummer_gruppe([p for p in afgjorte if p.get("spillet")]),
        "sprunget_over": _opsummer_gruppe(
            [p for p in afgjorte if not p.get("spillet")]
        ),
    }
