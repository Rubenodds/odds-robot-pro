import re

_ALIAS = {
    "man utd": "manchester united", "man united": "manchester united",
    "man city": "manchester city", "sheff wed": "sheffield wednesday",
    "sheff utd": "sheffield united", "nottm forest": "nottingham forest",
    "wolves": "wolverhampton wanderers", "spurs": "tottenham hotspur",
    "newcastle": "newcastle united", "west ham": "west ham united",
    "brighton": "brighton hove albion", "brighton and hove albion": "brighton hove albion",
    "leicester": "leicester city", "leeds": "leeds united",
    "blackburn": "blackburn rovers", "qpr": "queens park rangers",
    "preston": "preston north end", "west brom": "west bromwich albion",
    "inter": "internazionale", "inter milan": "internazionale",
    "internazionale milano": "internazionale", "ac milan": "milan",
    "juve": "juventus", "roma": "roma", "lazio": "lazio", "napoli": "napoli",
    "atletico": "atletico madrid", "atletico de madrid": "atletico madrid",
    "club atletico de madrid": "atletico madrid", "ath bilbao": "athletic club",
    "athletic bilbao": "athletic club", "real betis balompie": "real betis",
    "betis": "real betis", "celta vigo": "celta de vigo",
    "bayern": "bayern munich", "bayern munchen": "bayern munich",
    "fc bayern munchen": "bayern munich", "dortmund": "borussia dortmund",
    "leverkusen": "bayer leverkusen", "bayer 04 leverkusen": "bayer leverkusen",
    "gladbach": "borussia monchengladbach", "koln": "cologne", "1 fc koln": "cologne",
    "psg": "paris saint germain", "marseille": "olympique marseille",
    "lyon": "olympique lyonnais", "fck": "copenhagen", "fc kobenhavn": "copenhagen",
    "bif": "brondby", "brondby": "brondby", "fcm": "midtjylland",
    "agf": "agf aarhus", "aab": "aalborg", "ob": "odense boldklub",
    "rfc": "randers", "sif": "silkeborg", "vff": "viborg", "fcn": "nordsjaelland",
}

def normaliser_hold(navn):
    txt = str(navn or "").strip().lower()
    for a, b in (("ø", "o"), ("æ", "ae"), ("å", "aa"), ("é", "e"), ("á", "a"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n"), ("ü", "u"), ("ö", "o"), ("ä", "a")):
        txt = txt.replace(a, b)
    txt = re.sub(r"[^a-z0-9\s]", " ", txt)
    txt = re.sub(r"\b(fc|cf|ac|sc|bk|if|fk|sk|cd|ud|rcd|afc|ssc|as|ss|sv|vfb|vfl|fsv|tsg|1)\b", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return _ALIAS.get(txt, txt)

def normaliser_holdnavn(navn):
    return normaliser_hold(navn)

def samme_hold(h1, h2):
    a, b = normaliser_hold(h1), normaliser_hold(h2)
    if not a or not b:
        return False
    return a == b or a in b or b in a
