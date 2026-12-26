from datetime import datetime
import json
from pathlib import Path
from urllib.request import Request, urlopen

from udvidelser.samlet_forslag_pipeline import koer_forslag_pipeline

_P = chr(46)
STANDARD_LOGFIL = Path("historik") / ("skyggelog_forslag" + _P + "jsonl")


def _nu_tekst():
    return datetime.now().strftime("%d-%m-%Y %H:%M")


def _normaliser(tekst):
    return str(tekst or "").strip().lower()


def _forslag_id(post):
    dele = [
        _normaliser(post.get("kamp") or post.get("event")),
        _normaliser(post.get("market") or post.get("marked")),
        _normaliser(post.get("spiller") or post.get("udfald")),
        _normaliser(post.get("retning")),
        str(post.get("linje") if post.get("linje") is not None else "").strip(),
        _normaliser(post.get("bookmaker")),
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
            try:
                obj = json.loads(tekst)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                poster.append(obj)
    return poster


def _skriv_alle(logfil, poster):
    sti = Path(logfil)
    sti.parent.mkdir(parents=True, exist_ok=True)
    with sti.open("w", encoding="utf-8") as fh:
        for post in poster:
            fh.write(json.dumps(post, ensure_ascii=False) + "\n")


def _beregn_enheder(odds, status):
    if status == "vandt":
        return round(odds - 1.0, 3)
    if status == "tabt":
        return -1.0
    if status == "push":
        return 0.0
    return None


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
                "hjemme": post.get("hjemme") or "",
                "ude": post.get("ude") or "",
                "marked": post.get("market") or post.get("marked") or "",
                "kategori": post.get("kategori") or "",
                "udfald": post.get("udfald") or post.get("spiller") or "",
                "spiller": post.get("spiller") or "",
                "retning": post.get("retning") or "",
                "stat_noegle": post.get("stat_noegle") or "skud",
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


def hent_kampresultater_json(url, bearer_token="", timeout=25):
    headers = {"Accept": "application/json"}
    if bearer_token:
        headers["Authorization"] = "Bearer " + str(bearer_token).strip()
    req = Request(str(url).strip(), headers=headers)
    with urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("kampe"), list):
        return data["kampe"]
    return []


def _split_hold(post):
    hjemme = str(post.get("hjemme") or "").strip()
    ude = str(post.get("ude") or "").strip()
    if hjemme and ude:
        return hjemme, ude
    kamp = str(post.get("kamp") or "")
    for separator in (" - ", " vs ", " v "):
        if separator in kamp:
            dele = kamp.split(separator, 1)
            return dele[0].strip(), dele[1].strip()
    return "", ""


def _evaluer_over_under(vaerdi, linje, retning_tekst):
    if linje is None:
        return None
    tal = float(vaerdi)
    graense = float(linje)
    tekst = _normaliser(retning_tekst)
    er_under = "under" in tekst
    if tal == graense:
        return "push"
    if er_under:
        return "vandt" if tal < graense else "tabt"
    return "vandt" if tal > graense else "tabt"


def _evaluer_post_mod_kamp(post, kamp_res):
    if not kamp_res.get("faerdig"):
        return None
    try:
        hm = int(kamp_res["hjemme_maal"])
        um = int(kamp_res["ude_maal"])
    except (KeyError, TypeError, ValueError):
        return None

    marked = _normaliser(post.get("marked"))
    udfald = _normaliser(post.get("udfald"))
    hjemme, ude = _split_hold(post)
    hjemme_n = _normaliser(hjemme)
    ude_n = _normaliser(ude)

    if marked.startswith("player_"):
        stat_noegle = post.get("stat_noegle") or "skud"
        spiller_maal = _normaliser(post.get("spiller") or udfald)
        retning_tekst = _normaliser(post.get("retning") or udfald)
        for sp in kamp_res.get("spiller_stats") or ():
            sp_navn = _normaliser(sp.get("spiller"))
            if not sp_navn or stat_noegle not in sp:
                continue
            if sp_navn == spiller_maal or sp_navn in spiller_maal:
                return _evaluer_over_under(
                    sp[stat_noegle], post.get("linje"), retning_tekst
                )
        return None

    if marked == "h2h":
        vinder = "uafgjort"
        if hm > um:
            vinder = hjemme_n
        elif um > hm:
            vinder = ude_n
        if udfald in ("uafgjort", "draw", "x"):
            return "vandt" if hm == um else "tabt"
        if udfald in (hjemme_n, ude_n):
            return "vandt" if udfald == vinder else "tabt"
        return None

    if marked == "totals":
        retning_tekst = _normaliser(post.get("retning") or udfald)
        return _evaluer_over_under(hm + um, post.get("linje"), retning_tekst)

    if marked == "btts":
        begge = hm > 0 and um > 0
        if udfald in ("ja", "yes"):
            return "vandt" if begge else "tabt"
        if udfald in ("nej", "no"):
            return "vandt" if not begge else "tabt"
        return None

    if marked == "spreads" and post.get("linje") is not None:
        linje = float(post["linje"])
        if udfald == hjemme_n:
            diff = (hm + linje) - um
        elif udfald == ude_n:
            diff = (um + linje) - hm
        else:
            return None
        if diff == 0.0:
            return "push"
        return "vandt" if diff > 0.0 else "tabt"

    return None


def auto_afgoer_skyggelog(kamp_resultater, logfil=STANDARD_LOGFIL):
    indeks = {}
    for kamp in kamp_resultater or ():
        noegle = _normaliser(kamp.get("kamp"))
        if noegle:
            indeks[noegle] = kamp

    poster = _laes_alle(logfil)
    afgjort_antal = 0

    for post in poster:
        if post.get("status") != "afventer":
            continue
        kamp_res = indeks.get(_normaliser(post.get("kamp")))
        if not kamp_res:
            continue
        status = _evaluer_post_mod_kamp(post, kamp_res)
        if status not in {"vandt", "tabt", "push"}:
            continue
        odds = float(post.get("odds") or 0.0)
        if odds <= 1.0:
            continue
        post["status"] = status
        post["enhed_resultat"] = _beregn_enheder(odds, status)
        post["afgjort"] = _nu_tekst()
        afgjort_antal += 1

    if afgjort_antal > 0:
        _skriv_alle(logfil, poster)
    return afgjort_antal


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
