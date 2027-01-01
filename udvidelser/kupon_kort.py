import html
import math
import re
import textwrap
import streamlit as st

try:
    from udvidelser.bet_builder_visning import vis_bet_builder_panel
except Exception:
    vis_bet_builder_panel = None

_P = chr(46)

EKSEMPEL_KUPON = [
    {
        "kamp": "Chelsea vs Aston Villa",
        "valg": "Byg Vaeddemaal: Chelsea + BTTS + O3 hjoernespark Chelsea",
        "odds": 4.00,
        "kamp_odds": 4.00,
    },
    {
        "kamp": "Athletic Bilbao vs Real Betis",
        "valg": "Byg Vaeddemaal: Real Betis + BTTS + O2 hjoernespark Bilbao + O2 hjoernespark Betis",
        "odds": 7.00,
        "kamp_odds": 7.00,
    },
]


def _float_eller_none(raw):
    if isinstance(raw, dict):
        raw = raw.get("value", raw.get("displayValue"))
    if raw is None or raw == "":
        return None
    if isinstance(raw, str):
        raw = raw.strip().replace(",", _P)
    try:
        val = float(raw)
        return val if math.isfinite(val) and val > 0 else None
    except (TypeError, ValueError):
        return None


def _dk_tal(val, dec=2):
    if val is None:
        return "-"
    return f"{val:.{dec}f}".replace(_P, ",")


def _split_kamp_hold(raekke, kamp_tekst):
    hjemme = str(
        raekke.get("hjemme") or raekke.get("home_team") or raekke.get("hjemmehold") or ""
    ).strip()
    ude = str(
        raekke.get("ude") or raekke.get("away_team") or raekke.get("udehold") or ""
    ).strip()
    if hjemme and ude:
        return hjemme, ude
    if kamp_tekst:
        dele = re.split(
            r"\s+(?:vs" + _P + r"?|v" + _P + r"?|-|–)\s+",
            kamp_tekst,
            maxsplit=1,
            flags=re.IGNORECASE,
        )
        if len(dele) == 2:
            return dele[0].strip(), dele[1].strip()
    return hjemme, ude


def tjek_odds_gulv(odds, kamp_odds=None):
    o = _float_eller_none(odds)
    ref = _float_eller_none(kamp_odds)
    if o is None or ref is None:
        return {"ok": None, "gulv": None}
    gulv = round(ref * 0.5, 4)
    return {"ok": o >= gulv, "gulv": gulv}


def normaliser_valg(raekker):
    rensede = []
    for r in (raekker or []):
        if not isinstance(r, dict):
            continue
        kamp = str(r.get("kamp") or r.get("match") or "").strip()
        valg = str(r.get("valg") or r.get("spil") or r.get("pick") or "").strip()
        odds = _float_eller_none(r.get("odds"))
        ref = _float_eller_none(r.get("kamp_odds") or r.get("reference_odds"))
        if not kamp and not valg:
            continue
        hjemme, ude = _split_kamp_hold(r, kamp)
        event_id = r.get("kamp_event_id") or r.get("event_id") or r.get("kamp_id")
        gulv_info = tjek_odds_gulv(odds, ref)
        rensede.append(
            {
                "kamp": kamp or "Ukendt kamp",
                "hjemme": hjemme,
                "ude": ude,
                "event_id": str(event_id).strip() if event_id else "",
                "valg": valg or "Ikke angivet",
                "odds": odds,
                "kamp_odds": ref,
                "gulv": gulv_info["gulv"],
                "gulv_ok": gulv_info["ok"],
            }
        )
    return rensede


def beregn_kupon_tal(valg_liste, indsats=None):
    gyldige = [v["odds"] for v in valg_liste if v["odds"] is not None]
    if not gyldige or len(gyldige) != len(valg_liste):
        samlet = None
    else:
        produkt = 1.0
        for o in gyldige:
            produkt *= o
        samlet = round(produkt, 2)
    ind = _float_eller_none(indsats)
    gevinst = round(samlet * ind, 2) if (samlet is not None and ind is not None) else None
    brud = sum(1 for v in valg_liste if v["gulv_ok"] is False)
    return {
        "antal": len(valg_liste),
        "samlet_odds": samlet,
        "indsats": ind,
        "mulig_gevinst": gevinst,
        "gulv_brud": brud,
    }


def byg_kupon_svg(valg_liste, titel="Odds Robot Pro", tidsstempel="", indsats=None, status=""):
    tal = beregn_kupon_tal(valg_liste, indsats=indsats)
    bredde = 540
    raekke_h = 78
    top_h = 88
    bund_h = 104
    hoejde = top_h + max(1, len(valg_liste)) * raekke_h + bund_h

    linjer = [
        f'<svg xmlns="http://www{_P}w3{_P}org/2000/svg" width="{bredde}" height="{hoejde}" viewBox="0 0 {bredde} {hoejde}">',
        '<rect width="100%" height="100%" rx="16" fill="#0f172a"/>',
        '<rect x="12" y="12" width="516" height="' + str(hoejde - 24) + '" rx="12" fill="#111827" stroke="#334155" stroke-width="1.5"/>',
        f'<text x="30" y="46" fill="#f8fafc" font-family="Arial, sans-serif" font-size="20" font-weight="bold">{html.escape(str(titel))}</text>',
    ]
    meta = " | ".join(p for p in [str(tidsstempel).strip(), str(status).strip()] if p)
    if meta:
        linjer.append(
            f'<text x="30" y="69" fill="#94a3b8" font-family="Arial, sans-serif" font-size="12">{html.escape(meta)}</text>'
        )
    linjer.append('<line x1="28" y1="82" x2="512" y2="82" stroke="#334155" stroke-width="1"/>')

    y = top_h
    if not valg_liste:
        linjer.append(
            f'<text x="30" y="{y + 34}" fill="#94a3b8" font-family="Arial, sans-serif" font-size="14">Ingen valg pa kuponen (n=0)</text>'
        )
    else:
        for v in valg_liste:
            kamp_txt = html.escape(v["kamp"][:44])
            valg_linjer = textwrap.wrap(v["valg"], width=52)[:2]
            odds_txt = html.escape(_dk_tal(v["odds"]))
            if v["gulv_ok"] is True:
                gulv_txt = f"50%-gulv OK (min {_dk_tal(v['gulv'])})"
                gulv_farve = "#34d399"
            elif v["gulv_ok"] is False:
                gulv_txt = f"Under 50%-gulv (min {_dk_tal(v['gulv'])})"
                gulv_farve = "#f87171"
            else:
                gulv_txt = "Ingen ref-odds"
                gulv_farve = "#94a3b8"
            linjer.append(
                f'<text x="30" y="{y + 22}" fill="#e2e8f0" font-family="Arial, sans-serif" font-size="13" font-weight="bold">{kamp_txt}</text>'
            )
            for idx, vl in enumerate(valg_linjer):
                linjer.append(
                    f'<text x="30" y="{y + 40 + idx * 14}" fill="#cbd5e1" font-family="Arial, sans-serif" font-size="11">{html.escape(vl)}</text>'
                )
            linjer.append(
                f'<text x="30" y="{y + 70}" fill="{gulv_farve}" font-family="Arial, sans-serif" font-size="11">{html.escape(gulv_txt)}</text>'
            )
            linjer.append(
                f'<text x="510" y="{y + 38}" text-anchor="end" fill="#38bdf8" font-family="Arial, sans-serif" font-size="17" font-weight="bold">{odds_txt}</text>'
            )
            linjer.append(
                f'<line x1="28" y1="{y + raekke_h - 2}" x2="512" y2="{y + raekke_h - 2}" stroke="#1e293b" stroke-width="1"/>'
            )
            y += raekke_h

    bund_y = hoejde - bund_h + 26
    linjer.append(
        f'<text x="30" y="{bund_y}" fill="#94a3b8" font-family="Arial, sans-serif" font-size="13">Antal spil: {tal["antal"]} | Samlet odds</text>'
    )
    linjer.append(
        f'<text x="510" y="{bund_y}" text-anchor="end" fill="#f8fafc" font-family="Arial, sans-serif" font-size="18" font-weight="bold">{html.escape(_dk_tal(tal["samlet_odds"]))}</text>'
    )
    if tal["indsats"] is not None:
        linjer.append(
            f'<text x="30" y="{bund_y + 28}" fill="#94a3b8" font-family="Arial, sans-serif" font-size="13">Indsats: {_dk_tal(tal["indsats"])} kr | Mulig udbetaling</text>'
        )
        linjer.append(
            f'<text x="510" y="{bund_y + 28}" text-anchor="end" fill="#34d399" font-family="Arial, sans-serif" font-size="16" font-weight="bold">{html.escape(_dk_tal(tal["mulig_gevinst"]))} kr</text>'
        )
    if tal["gulv_brud"] > 0:
        linjer.append(
            f'<text x="30" y="{bund_y + 54}" fill="#f87171" font-family="Arial, sans-serif" font-size="12">Advarsel: {tal["gulv_brud"]} valg under 50%-odds-gulv</text>'
        )
    linjer.append("</svg>")
    return "\n".join(linjer)


def vis_kupon_kort(
    raekker,
    titel="Kupon-kvittering",
    tidsstempel="",
    indsats=None,
    status="",
    bet_builder_kandidater=None,
):
    valg_liste = normaliser_valg(raekker)
    if not valg_liste:
        st.caption("Kupon-kort: Ingen valg at vise (n=0)")
        return
    tal = beregn_kupon_tal(valg_liste, indsats=indsats)
    svg_tekst = byg_kupon_svg(
        valg_liste,
        titel=titel,
        tidsstempel=tidsstempel,
        indsats=indsats,
        status=status,
    )
    with st.expander(f"Kupon-kort ({tal['antal']} spil | odds {_dk_tal(tal['samlet_odds'])})", expanded=False):
        st.image(svg_tekst.encode("utf-8"), use_container_width=True)
        if tal["gulv_brud"] > 0:
            st.warning(f"{tal['gulv_brud']} valg ligger under 50%-odds-gulvet.")
        st.download_button(
            label="Download kupon-kort (SVG)",
            data=svg_tekst.encode("utf-8"),
            file_name="kupon_kort.svg",
            mime="image/svg+xml",
        )
        if vis_bet_builder_panel is not None and bet_builder_kandidater:
            bb_kampe = [
                v for v in valg_liste if v["event_id"] and v["hjemme"] and v["ude"]
            ]
            if bb_kampe:
                etiketter = [v["kamp"] for v in bb_kampe]
                valgt_idx = st.selectbox(
                    "Vaelg kamp til Bet Builder",
                    options=range(len(bb_kampe)),
                    format_func=lambda idx: etiketter[idx],
                    key="kk_bb_kamp_" + str(titel),
                )
                valgt_kamp = bb_kampe[valgt_idx]
                vis_bet_builder_panel(
                    kandidater=bet_builder_kandidater,
                    hjemmehold=valgt_kamp["hjemme"],
                    udehold=valgt_kamp["ude"],
                    kamp_event_id=valgt_kamp["event_id"],
                )


def vis_eksempel_kupon():
    vis_kupon_kort(
        EKSEMPEL_KUPON,
