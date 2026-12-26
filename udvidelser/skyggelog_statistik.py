import json
from pathlib import Path
import streamlit as st

_P = chr(46)
STANDARD_STI = Path("historik") / ("skyggelog_forslag" + _P + "jsonl")


def _laes_forslag(sti=None):
    fil = Path(sti) if sti else STANDARD_STI
    if not fil.exists():
        return []
    raekker = []
    with fil.open("r", encoding="utf-8") as fh:
        for linje in fh:
            tekst = linje.strip()
            if not tekst:
                continue
            try:
                post = json.loads(tekst)
            except json.JSONDecodeError:
                continue
            if isinstance(post, dict):
                raekker.append(post)
    return raekker


def _normaliser_status(post):
    raa = str(
        post.get("status")
        or post.get("resultat")
        or post.get("outcome")
        or "afventer"
    ).strip().lower()
    if raa in {"vandt", "won", "win", "hit", "ramt"}:
        return "vandt"
    if raa in {"tabt", "lost", "loss", "miss", "tab"}:
        return "tabt"
    if raa in {"void", "push", "refunderet", "annulleret"}:
        return "void"
    return "afventer"


def _hent_odds(post):
    for noegle in ("odds", "valgt_odds", "forslag_odds", "price"):
        vaerdi = post.get(noegle)
        if vaerdi is None:
            continue
        try:
            tal = float(vaerdi)
        except (TypeError, ValueError):
            continue
        if tal > 1.0:
            return tal
    return None


def _er_spillet(post):
    for noegle in ("spillet", "er_spillet", "played", "placed"):
        if noegle in post and post[noegle] is not None:
            return bool(post[noegle])
    return False


def _markedskategori(post):
    return str(
        post.get("markedskategori")
        or post.get("market")
        or post.get("marked")
        or "ukendt"
    ).strip()


def beregn_statistik(raekker):
    vandt = 0
    tabt = 0
    afventer = 0
    netto = 0.0
    afgjorte_med_odds = 0

    for post in raekker:
        status = _normaliser_status(post)
        odds = _hent_odds(post)
        if status == "vandt":
            vandt += 1
            if odds is not None:
                netto += odds - 1.0
                afgjorte_med_odds += 1
        elif status == "tabt":
            tabt += 1
            if odds is not None:
                netto -= 1.0
                afgjorte_med_odds += 1
        elif status == "afventer":
            afventer += 1

    afgjorte = vandt + tabt
    roi = (netto / afgjorte_med_odds * 100.0) if afgjorte_med_odds > 0 else None
    return {
        "total": len(raekker),
        "vandt": vandt,
        "tabt": tabt,
        "afventer": afventer,
        "afgjorte": afgjorte,
        "netto": round(netto, 2),
        "roi": round(roi, 1) if roi is not None else None,
    }


def _vis_gruppe(titel, stats):
    st.markdown(f"**{titel}**")
    st.write(
        f"{stats['vandt']} af {stats['afgjorte']} forslag gået hjem "
        f"(i alt {stats['total']} | afventer: {stats['afventer']})"
    )
    if stats["roi"] is not None:
        st.caption(
            f"Netto (1 enhed pr. spil): {stats['netto']:+.2f} enheder | "
            f"ROI: {stats['roi']:+.1f}%"
        )
    else:
        st.caption("Netto og ROI vises, så snart mindst ét forslag med gyldigt odds er afgjort.")


def vis_skyggelog_statistik(sti=None):
    raekker = _laes_forslag(sti)
    if not raekker:
        st.info("Ingen loggede forslag fundet endnu.")
        return

    alle_stats = beregn_statistik(raekker)
    spillede = [r for r in raekker if _er_spillet(r)]
    ikke_spillede = [r for r in raekker if not _er_spillet(r)]

    _vis_gruppe("Alle forslag", alle_stats)
    _vis_gruppe("Spillede", beregn_statistik(spillede))
    _vis_gruppe("Ikke spillet", beregn_statistik(ikke_spillede))

    grupper = {}
    for post in raekker:
        kat = _markedskategori(post)
        grupper.setdefault(kat, []).append(post)

    if grupper:
        st.markdown("**Fordeling pr. markedskategori**")
        for kat in sorted(grupper):
            s = beregn_statistik(grupper[kat])
            roi_tekst = f" | ROI: {s['roi']:+.1f}%" if s["roi"] is not None else ""
            st.write(
                f"- {kat}: {s['vandt']} af {s['afgjorte']} gået hjem "
                f"(logget: {s['total']} | afventer: {s['afventer']}){roi_tekst}"
            )
