import glob
import json
import os

_P = chr(46)
_MIN_STIKPROEVE = 5

def _udtraek_poster(raw):
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for k in ("kuponer", "spil", "historik", "items"):
            if isinstance(raw.get(k), list):
                return raw[k]
    return []

def vurder_mod_historik(liga, marked, odds, mappe="historik"):
    m_lav = str(marked or "").strip().lower()
    l_lav = str(liga or "").strip().lower()
    noegleord = [d.strip() for d in m_lav.split("|") if d.strip()]
    marked_tag = noegleord[1] if len(noegleord) >= 2 else m_lav

    vundet = 0
    afgjort = 0
    for sti in glob.glob(os.path.join(mappe, "**", f"*{_P}json"), recursive=True):
        try:
            with open(sti, "r", encoding="utf-8") as f:
                poster = _udtraek_poster(json.load(f))
        except Exception:
            continue
        for p in poster:
            if not isinstance(p, dict):
                continue
            status = str(p.get("status") or p.get("resultat") or "").strip().lower()
            if status not in ("vundet", "won", "tabt", "lost"):
                continue
            tekst = json.dumps(p, ensure_ascii=False).lower()
            if marked_tag and marked_tag not in tekst:
                continue
            if l_lav and l_lav not in tekst:
                continue
            afgjort += 1
            if status in ("vundet", "won"):
                vundet += 1

    if afgjort < _MIN_STIKPROEVE:
        return f"Historik: for tynd (n={afgjort}, kraever mindst {_MIN_STIKPROEVE} afgjorte)."
    hit_pct = round((vundet / afgjort) * 100.0, 1)
    krav_pct = round(100.0 / max(1.01, float(odds)), 1)
    diff = round(hit_pct - krav_pct, 1)
    dom = "stoetter spil" if diff > 0.0 else "advarer mod spil"
    return (
        f"Historik ({dom}): {vundet}/{afgjort} vundet "
        f"({hit_pct}% mod krav {krav_pct}%, diff {diff:+.1f} pct.)."
    )
