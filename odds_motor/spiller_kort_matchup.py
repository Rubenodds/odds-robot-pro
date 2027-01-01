import re
import unicodedata

_P = chr(46)

_DIREKTE_MOD_POSITION = {
    "RB": ("LW", "LM", "LWB"),
    "RWB": ("LW", "LM", "LB"),
    "LB": ("RW", "RM", "RWB"),
    "LWB": ("RW", "RM", "RB"),
    "CB": ("ST", "CF"),
    "ST": ("CB",),
    "CF": ("CB",),
    "DM": ("AM", "CM"),
    "AM": ("DM", "CM"),
    "CM": ("CM", "DM", "AM"),
    "LW": ("RB", "RWB"),
    "LM": ("RB", "RWB"),
    "RW": ("LB", "LWB"),
    "RM": ("LB", "LWB"),
}


def _normaliser(tekst):
    raa = str(tekst or "").lower()
    raa = raa.replace("&", " and ")
    raa = raa.replace("æ", "ae").replace("ø", "o").replace("å", "aa")
    raa = unicodedata.normalize("NFKD", raa).encode("ascii", "ignore").decode("ascii")
    raa = re.sub(r"[^a-z0-9\s]", " ", raa)
    return " ".join(raa.split())


def _til_tal(vaerdi):
    if vaerdi in (None, ""):
        return None
    if isinstance(vaerdi, str):
        vaerdi = vaerdi.replace(",", _P).strip()
    try:
        return float(vaerdi)
    except (TypeError, ValueError):
        return None


def _norm_pos(pos):
    return str(pos or "").strip().upper()


def _komma(tal, dec=2):
    return str(round(float(tal), dec)).replace(_P, ",")


def analyser_spiller_kort_duel(
    raekker,
    spillernavn,
    position,
    modstanderhold,
    modspiller=None,
    modspiller_position=None,
    min_minutter=45,
):
    spiller_norm = _normaliser(spillernavn)
    mod_norm = _normaliser(modstanderhold)
    pos = _norm_pos(position)
    mod_pos = _norm_pos(modspiller_position)
    if not spiller_norm:
        return None

    egne = []
    mod_kampe = []
    modspiller_poster = []
    modspiller_norm = _normaliser(modspiller) if modspiller else ""

    for post in raekker or ():
        if not isinstance(post, dict):
            continue
        minutter = _til_tal(post.get("minutter", post.get("minutes")))
        if minutter is None or minutter < float(min_minutter):
            continue

        navn = _normaliser(post.get("spiller") or post.get("player"))
        mod = _normaliser(post.get("modstander") or post.get("opponent"))
        kort = _til_tal(post.get("kort", post.get("cards")))
        if kort is None:
            gule = _til_tal(post.get("gule_kort", post.get("yellow_cards")))
            roede = _til_tal(post.get("roede_kort", post.get("red_cards")))
            if gule is not None or roede is not None:
                kort = (gule or 0.0) + (roede or 0.0)
        frispark_beg = _til_tal(
            post.get("frispark_begaaet", post.get("fouls_committed"))
        )
        frispark_faaet = _til_tal(
            post.get("frispark_faaet", post.get("fouls_suffered", post.get("fouls_drawn")))
        )
        tacklinger = _til_tal(post.get("tacklinger", post.get("tackles")))
        afleveringer = _til_tal(post.get("afleveringer", post.get("passes")))
        redninger = _til_tal(post.get("redninger", post.get("saves")))
        maal = _til_tal(post.get("maal", post.get("goals")))
        sot = _til_tal(post.get("skud_paa_maal", post.get("shots_on_target")))

        if navn == spiller_norm:
            raekke = {
                "minutter": minutter,
                "kort": kort,
                "frispark_begaaet": frispark_beg,
                "frispark_faaet": frispark_faaet,
                "tacklinger": tacklinger,
                "afleveringer": afleveringer,
                "redninger": redninger,
                "maal": maal,
                "skud_paa_maal": sot,
                "modstander": mod,
                "position": _norm_pos(post.get("position") or pos),
            }
            egne.append(raekke)
            if mod_norm and mod == mod_norm:
                mod_kampe.append(raekke)

        if modspiller_norm and navn == modspiller_norm and frispark_faaet is not None:
            modspiller_poster.append(
                {"minutter": minutter, "frispark_faaet": frispark_faaet}
            )

    def _pr90(liste, felt):
        gyldige = [r for r in liste if r[felt] is not None and r["minutter"] > 0]
        if not gyldige:
            return None
        tot_min = sum(r["minutter"] for r in gyldige)
        if tot_min <= 0:
            return None
        return round((sum(r[felt] for r in gyldige) / tot_min) * 90.0, 2)

    kort_90 = _pr90(egne, "kort")
    frispark_90 = _pr90(egne, "frispark_begaaet")
    frispark_faaet_90 = _pr90(egne, "frispark_faaet")
    tackling_90 = _pr90(egne, "tacklinger")
    afleveringer_90 = _pr90(egne, "afleveringer")
    redninger_90 = _pr90(egne, "redninger")
    maal_90 = _pr90(egne, "maal")
    sot_90 = _pr90(egne, "skud_paa_maal")
    kort_mod_hold_90 = _pr90(mod_kampe, "kort")
    modspiller_faaet_90 = _pr90(modspiller_poster, "frispark_faaet")

    forventede_mod_pos = _DIREKTE_MOD_POSITION.get(pos, ())
    direkte_zone_duel = bool(mod_pos and mod_pos in forventede_mod_pos)

    grunde = []
    if kort_90 is not None:
        grunde.append(
            "Spillerens eget kortsnit: "
            + _komma(kort_90)
            + " kort pr"
            + _P
            + " 90 min over "
            + str(len(egne))
            + " kampe."
        )
    if frispark_90 is not None:
        grunde.append(
            "Frispark begaaet: " + _komma(frispark_90) + " pr" + _P + " 90 min."
        )
    if frispark_faaet_90 is not None:
        grunde.append(
            "Frispark faaet: " + _komma(frispark_faaet_90) + " pr" + _P + " 90 min."
        )
    if tackling_90 is not None:
        grunde.append(
            "Tacklinger: " + _komma(tackling_90) + " pr" + _P + " 90 min."
        )
    if afleveringer_90 is not None:
        grunde.append(
            "Afleveringer: " + _komma(afleveringer_90) + " pr" + _P + " 90 min."
        )
    if redninger_90 is not None:
        grunde.append(
            "Redninger: " + _komma(redninger_90) + " pr" + _P + " 90 min."
        )
    if maal_90 is not None:
        grunde.append(
            "Maal: " + _komma(maal_90) + " pr" + _P + " 90 min."
        )
    if sot_90 is not None:
        grunde.append(
            "Skud paa maal: " + _komma(sot_90) + " pr" + _P + " 90 min."
        )
    if kort_mod_hold_90 is not None:
        grunde.append(
            "Tidligere mod "
            + str(modstanderhold)
            + ": "
            + _komma(kort_mod_hold_90)
            + " kort pr"
            + _P
            + " 90 min ("
            + str(len(mod_kampe))
            + " kampe)."
        )
    if modspiller and modspiller_faaet_90 is not None:
        zone_txt = " (direkte zone-duel)" if direkte_zone_duel else ""
        grunde.append(
            "Overfor "
            + str(modspiller)
            + (" (" + mod_pos + ")" if mod_pos else "")
            + zone_txt
            + ": modspilleren faar "
            + _komma(modspiller_faaet_90)
            + " frispark pr"
            + _P
            + " 90 min."
        )

    prioritet_score = 0.0
    if kort_90 is not None:
        prioritet_score += kort_90 * 40.0
    if frispark_90 is not None:
        prioritet_score += frispark_90 * 8.0
    if tackling_90 is not None:
        prioritet_score += tackling_90 * 3.0
    if modspiller_faaet_90 is not None:
        prioritet_score += modspiller_faaet_90 * (10.0 if direkte_zone_duel else 5.0)
    if kort_mod_hold_90 is not None:
        prioritet_score += kort_mod_hold_90 * 15.0

    return {
        "spiller": str(spillernavn).strip(),
        "position": pos,
        "modstanderhold": str(modstanderhold).strip(),
        "modspiller": str(modspiller).strip() if modspiller else None,
        "modspiller_position": mod_pos or None,
        "direkte_zone_duel": direkte_zone_duel,
        "kampe_spiller": len(egne),
        "kampe_mod_hold": len(mod_kampe),
        "kort_pr_90": kort_90,
        "kort_mod_hold_pr_90": kort_mod_hold_90,
        "frispark_begaaet_pr_90": frispark_90,
        "frispark_faaet_pr_90": frispark_faaet_90,
        "tacklinger_pr_90": tackling_90,
        "afleveringer_pr_90": afleveringer_90,
        "redninger_pr_90": redninger_90,
        "maal_pr_90": maal_90,
        "skud_paa_maal_pr_90": sot_90,
        "modspiller_frispark_faaet_pr_90": modspiller_faaet_90,
        "prioritet_score": round(prioritet_score, 2) if grunde else None,
        "hvorfor": grunde,
    }


def ranger_spiller_kort_dueller(raekker, duel_kandidater, min_minutter=45):
    resultater = []
    for k in duel_kandidater or ():
        if not isinstance(k, dict):
            continue
        analyse = analyser_spiller_kort_duel(
            raekker=raekker,
            spillernavn=k.get("spiller"),
            position=k.get("position"),
            modstanderhold=k.get("modstanderhold"),
            modspiller=k.get("modspiller"),
            modspiller_position=k.get("modspiller_position"),
            min_minutter=min_minutter,
        )
        if analyse is not None and analyse["prioritet_score"] is not None:
            resultater.append(analyse)
    resultater.sort(key=lambda r: r["prioritet_score"], reverse=True)
    return resultater
