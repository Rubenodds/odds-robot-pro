import math
import streamlit as st

_P = chr(46)

_BAAND = (
    ("<40%", 0.0, 40.0),
    ("40-55%", 40.0, 55.0),
    ("55-70%", 55.0, 70.0),
    (">=70%", 70.0, 100.01),
)

_VUNDET = {"vundet", "won", "win", "w", "gevinst", "1"}
_TABT = {"tabt", "lost", "loss", "l", "tab", "0"}
_UNDER_NOEGLER = ("kampe", "valg_liste", "ben", "raekker")

def _odds_eller_none(raw):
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

def _dk(val, dec=1):
    if val is None:
        return "-"
    return f"{val:.{dec}f}".replace(_P, ",")

def _afgoerelse_bool(r):
    raw = r.get("afgoerelse")
    if raw is None:
        raw = r.get("status")
    if raw is None:
        raw = r.get("resultat_status")
    if isinstance(raw, bool):
        return raw
    tekst = str(raw or "").strip().lower()
    if tekst in _VUNDET:
        return True
    if tekst in _TABT:
        return False
    return None

def pak_kuponer_ud(raekker):
    enkelte = []
    for r in (raekker or []):
        if not isinstance(r, dict):
            continue
        under = None
        for noegle in _UNDER_NOEGLER:
            kandidat = r.get(noegle)
            if isinstance(kandidat, list) and kandidat:
                under = kandidat
                break
        if not under:
            enkelte.append(r)
            continue
        for ben in under:
            if not isinstance(ben, dict):
                continue
            kopi = dict(ben)
            if "sport" not in kopi and r.get("sport"):
                kopi["sport"] = r.get("sport")
            enkelte.append(kopi)
    return enkelte

def _filtrer_sport(raekker, sport=None):
    oensket = str(sport or "").strip().lower()
    ud = []
    for r in pak_kuponer_ud(raekker):
        if oensket:
            r_sport = str(r.get("sport") or "fodbold").strip().lower()
            if r_sport != oensket:
                continue
        ud.append(r)
    return ud

def beregn_clv_raekke(taget_odds, lukke_odds):
    taget = _odds_eller_none(taget_odds)
    luk = _odds_eller_none(lukke_odds)
    if taget is None or luk is None:
        return None
    return round(((taget / luk) - 1.0) * 100.0, 2)

def beregn_clv_oversigt(raekker, sport="fodbold"):
    relevante = _filtrer_sport(raekker, sport=sport)
    clv_liste = []
    slog_luk = 0
    for r in relevante:
        taget = r.get("taget_odds")
        if taget is None:
            taget = r.get("odds")
        luk = r.get("lukke_odds")
        if luk is None:
            luk = r.get("closing_odds")
        clv = beregn_clv_raekke(taget, luk)
        if clv is None:
            continue
        clv_liste.append(clv)
        if clv > 0:
            slog_luk += 1
    n = len(clv_liste)
    if n == 0:
        return {
            "n": 0,
            "antal_total": len(relevante),
            "snit_clv_pct": None,
            "slog_luk_pct": None,
        }
    return {
        "n": n,
        "antal_total": len(relevante),
        "snit_clv_pct": round(sum(clv_liste) / n, 2),
        "slog_luk_pct": round((slog_luk / n) * 100.0, 1),
    }

def beregn_kalibrering(raekker, sport="fodbold"):
    relevante = _filtrer_sport(raekker, sport=sport)
    grupper = {navn: {"imp": [], "vundet": 0} for navn, _, _ in _BAAND}
    for r in relevante:
        udfald = _afgoerelse_bool(r)
        if udfald is None:
            continue
        taget = r.get("taget_odds")
        if taget is None:
            taget = r.get("odds")
        o = _odds_eller_none(taget)
        if o is None:
            continue
        imp = 100.0 / o
        for navn, nedre, oevre in _BAAND:
            if nedre <= imp < oevre:
                grupper[navn]["imp"].append(imp)
                if udfald:
                    grupper[navn]["vundet"] += 1
                break
    resultat = []
    for navn, _, _ in _BAAND:
        imps = grupper[navn]["imp"]
        n = len(imps)
        v = grupper[navn]["vundet"]
        resultat.append(
            {
                "baand": navn,
                "n": n,
                "forventet_pct": round(sum(imps) / n, 1) if n else None,
                "faktisk_pct": round((v / n) * 100.0, 1) if n else None,
            }
        )
    return resultat

def vis_clv_boks(raekker, sport="fodbold", titel="CLV & Kalibrering"):
    clv = beregn_clv_oversigt(raekker, sport=sport)
    baand = beregn_kalibrering(raekker, sport=sport)
    n_afgjort = sum(b["n"] for b in baand)
    with st.expander(f"{titel} (CLV n={clv['n']} | afgjort n={n_afgjort})", expanded=False):
        if clv["n"] == 0:
            st.caption(
                f"Ingen spil med baade taget odds og lukke_odds endnu (n=0 ud af {clv['antal_total']})."
            )
        else:
            c1, c2 = st.columns(2)
            c1.metric(f"Snit CLV (n={clv['n']})", f"{_dk(clv['snit_clv_pct'], 2)}%")
            c2.metric("Slog lukkeodds", f"{_dk(clv['slog_luk_pct'], 1)}%")
        if n_afgjort == 0:
            st.caption("Kalibrering: Ingen afgjorte spil endnu (n=0).")
        else:
            st.caption(f"Kalibrering pr. impl. sandsynlighed (afgjort n={n_afgjort})")
            for b in baand:
                if b["n"] == 0:
                    continue
                st.write(
                    f"- {b['baand']} (n={b['n']}): impl. {_dk(b['forventet_pct'])}% | faktisk {_dk(b['faktisk_pct'])}%"
                )
