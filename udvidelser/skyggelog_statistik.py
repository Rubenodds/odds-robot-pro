import json
from pathlib import Path
import streamlit as st

_P = chr(46)
SKYGGELOG_STI = Path("historik") / ("skyggelog_forslag" + _P + "jsonl")
KUPONER_STI = Path("historik") / ("gemte_kuponer" + _P + "json")


def _laes_jsonl(sti):
    fil = Path(sti)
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


def _laes_kuponer(sti=None):
    fil = Path(sti) if sti else KUPONER_STI
    if not fil.exists():
        return []
    try:
        data = json.loads(fil.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if isinstance(data, list):
        return [p for p in data if isinstance(p, dict)]
    if isinstance(data, dict):
        for noegle in ("kuponer", "coupons", "items", "data"):
            val = data.get(noegle)
            if isinstance(val, list):
                return [p for p in val if isinstance(p, dict)]
    return []


def _normaliser_status(post):
    raa = str(
        post.get("status")
        or post.get("resultat")
        or post.get("outcome")
        or "afventer"
    ).strip().lower()
    if raa in {"vandt", "won", "win", "hit", "ramt", "gevinst"}:
        return "vandt"
    if raa in {"tabt", "lost", "loss", "miss", "tab"}:
        return "tabt"
    if raa in {"void", "push", "refunderet", "annulleret"}:
        return "void"
    return "afventer"


def _hent_tal(post, noegler):
    for noegle in noegler:
        vaerdi = post.get(noegle)
        if vaerdi in (None, ""):
            continue
        if isinstance(vaerdi, str):
            vaerdi = vaerdi.replace(",", ".").strip()
        try:
            return float(vaerdi)
        except (TypeError, ValueError):
            continue
    return None


def _markedskategori(post):
    return str(
        post.get("markedskategori")
        or post.get("market")
        or post.get("marked")
        or "ukendt"
    ).strip()


def beregn_model_statistik(raekker):
    ramt = 0
    ikke_ramt = 0
    afventer = 0
    netto_enheder = 0.0
    afgjorte_med_odds = 0

    for post in raekker:
        status = _normaliser_status(post)
        odds = _hent_tal(post, ("odds", "valgt_odds", "forslag_odds", "price"))
        if status == "vandt":
            ramt += 1
            if odds is not None and odds > 1.0:
                netto_enheder += odds - 1.0
                afgjorte_med_odds += 1
        elif status == "tabt":
            ikke_ramt += 1
            if odds is not None and odds > 1.0:
                netto_enheder -= 1.0
                afgjorte_med_odds += 1
        elif status == "afventer":
            afventer += 1

    afgjorte = ramt + ikke_ramt
    hitrate = (ramt / afgjorte * 100.0) if afgjorte > 0 else None
    roi = (netto_enheder / afgjorte_med_odds * 100.0) if afgjorte_med_odds > 0 else None
    return {
        "total": len(raekker),
        "ramt": ramt,
        "ikke_ramt": ikke_ramt,
        "afventer": afventer,
        "afgjorte": afgjorte,
        "hitrate": round(hitrate, 1) if hitrate is not None else None,
        "netto_enheder": round(netto_enheder, 2),
        "roi": round(roi, 1) if roi is not None else None,
    }


def beregn_kupon_regnskab(kuponer):
    spillet_indsats = 0.0
    samlet_udbetaling = 0.0
    vandt = 0
    tabt = 0
    afventer = 0
    mangler_beloeb = 0

    for kupon in kuponer:
        status = _normaliser_status(kupon)
        indsats = _hent_tal(kupon, ("indsats", "stake", "beloeb", "amount"))
        odds = _hent_tal(kupon, ("samlet_odds", "total_odds", "odds"))
        udbetaling = _hent_tal(
            kupon, ("udbetaling", "gevinst", "payout", "return", "tilbage")
        )

        if status == "vandt":
            vandt += 1
            if indsats is None:
                mangler_beloeb += 1
                continue
            faktisk_ud = (
                udbetaling
                if udbetaling is not None
                else (indsats * odds if odds is not None and odds > 1.0 else None)
            )
            if faktisk_ud is None:
                mangler_beloeb += 1
                continue
            spillet_indsats += indsats
            samlet_udbetaling += faktisk_ud
        elif status == "tabt":
            tabt += 1
            if indsats is None:
                mangler_beloeb += 1
                continue
            spillet_indsats += indsats
        elif status == "void":
            continue
        else:
            afventer += 1

    netto_kr = samlet_udbetaling - spillet_indsats
    roi = (netto_kr / spillet_indsats * 100.0) if spillet_indsats > 0 else None
    return {
        "total": len(kuponer),
        "vandt": vandt,
        "tabt": tabt,
        "afventer": afventer,
        "indsats": round(spillet_indsats, 2),
        "udbetaling": round(samlet_udbetaling, 2),
        "netto_kr": round(netto_kr, 2),
        "roi": round(roi, 1) if roi is not None else None,
        "mangler_beloeb": mangler_beloeb,
    }


def vis_skyggelog_statistik(sti=None, kupon_sti=None):
    forslag = _laes_jsonl(sti if sti else SKYGGELOG_STI)
    st.markdown("**Skjult modellæring (forslag ramt vs. ikke ramt)**")
    if not forslag:
        st.info("Ingen stille forslag evalueret endnu.")
    else:
        s = beregn_model_statistik(forslag)
        st.write(
            f"Ramt: {s['ramt']} | Ikke ramt: {s['ikke_ramt']} | "
            f"Afventer: {s['afventer']} (i alt {s['total']})"
        )
        if s["hitrate"] is not None:
            roi_del = (
                f" | Teoretisk enheds-ROI: {s['roi']:+.1f}% ({s['netto_enheder']:+.2f} enh.)"
                if s["roi"] is not None
                else ""
            )
            st.caption(f"Træfsikkerhed på afgjorte forslag: {s['hitrate']:.1f}%{roi_del}")
        else:
            st.caption("Robotten samler data i baggrunden. Træfsikkerhed vises, når kampe afgøres.")

        grupper = {}
        for post in forslag:
            kat = _markedskategori(post)
            grupper.setdefault(kat, []).append(post)

        for kat in sorted(grupper):
            g = beregn_model_statistik(grupper[kat])
            st.write(
                f"- {kat}: ramt {g['ramt']} | ikke ramt {g['ikke_ramt']} | "
                f"afventer {g['afventer']}"
            )

    kuponer = _laes_kuponer(kupon_sti)
    st.markdown("**Regnskab for spillede kuponer**")
    if not kuponer:
        st.info("Ingen spillede kuponer registreret i historik/gemte_kuponer.json endnu.")
        return

    k = beregn_kupon_regnskab(kuponer)
    st.write(
        f"Kuponer i alt: {k['total']} | Vandt: {k['vandt']} | "
        f"Tabt: {k['tabt']} | Afventer: {k['afventer']}"
    )
    if k["indsats"] > 0:
        roi_tekst = f" | ROI: {k['roi']:+.1f}%" if k["roi"] is not None else ""
        st.caption(
            f"Indsats (afgjorte): {k['indsats']:.2f} kr. | "
            f"Udbetalt: {k['udbetaling']:.2f} kr. | "
            f"Netto: {k['netto_kr']:+.2f} kr.{roi_tekst}"
        )
    else:
        st.caption("Netto i kr. vises, så snart mindst én spillet kupon med indsats er afgjort.")
    if k["mangler_beloeb"] > 0:
        st.caption(
            f"Bemærk: {k['mangler_beloeb']} afgjorte kuponer mangler indsats/odds og er udeladt fra kr.-netto."
        )
