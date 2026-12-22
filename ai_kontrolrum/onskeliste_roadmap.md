markdown
# Odds Robot Pro – Komplet Systemstatus, Historik & Ønskeliste

📅 Opdateret: 22-12-2026 kl. 16:42 (Dansk tid) | Live: a4fvsw9j8o.streamlit.app | Repo: Rubenodds/odds-robot-pro

## Ufravigelige Regler
* `app.py` (2885t) er 100 % LÅST og må aldrig ændres.
* Alle hovedmapper og færdige kernefiler (`autopilot_scanner.py`, `manuel_scanner.py`, `billed_ocr.py`, `billed_parser.py`, `gem_data.py`, `regnskab_visning.py`, `kamp_hukommelse.py`, `auto_afgoer.py`, `regnskab_detaljer.py`) er 100 % LÅST og ændres ikke uden direkte ordre.
* Alle nye funktioner bygges isoleret som selvstændige moduler i undermapper (`udvidelser/`, `odds_motor/`, `historik/`, `ai_kontrolrum/`).
* Filer holdes overskuelige og modulære (intet fast 3.000-tegns-loft). URL'er i kode bygges med `_P = chr(46)`, så de aldrig afkortes ved copy-paste.
* Brug kun denne `.md`-fil som systemhukommelse (ingen emojis i `.py`-kode uden for strenge). Denne fil er fredet og må aldrig nulstilles eller slettes.
* 100 % matematisk integritet – nul fake/random data. Mappe 3 bruger 50 %-odds-gulv (intet forslag under halvdelen af kampens eget odds). Intet der pauser ved inaktivitet. Ingen Supabase.

## Hvad vi har klaret (39 aktive filer – 100 % kørende)
* **Hovedfil & Tid:** `app.py` (2885t, låst), `tidsstyring/dansk_tid.py`, `kampprogram/hent_kampe.py`.
* **Mappe 1 (Autopilot) — FÆRDIG & LÅST:** `odds_motor/autopilot_scanner.py`, `odds_motor/autopilot_hjaelp.py`, `odds_motor/autopilot_kamp_feed.py`, `odds_motor/byg_kupon.py`, `odds_motor/liga_favoritter.py`.
* **Mappe 2 (Manuel Scanner) — FÆRDIG & LÅST:** `odds_motor/manuel_scanner.py`, `odds_motor/manuel_hjaelp.py`.
* **Mappe 3 (Billed- & Kupon-scanner):** `odds_motor/billed_ocr.py` (låst), `odds_motor/billed_parser.py` (låst), `odds_motor/multi_balancering.py`, `odds_motor/billed_hjaelp.py` (opdateret 22-12-2026 med 50 %-odds-gulv, 4 skalerede forslag pr. kamp ~100 %, ~82 %, ~66 %, ~52 % samt skift-knap).
* **Parallel Kamp- & Dommer-intelligens — 100 % LIVE & HURTIG:** `odds_motor/kamp_intelligens.py`, `odds_motor/kamp_hjaelp.py`, `odds_motor/dommer_intelligens.py`.
* **Mappe 4 (Cloud-historik, Evig Kamphukommelse & Regnskab) — FÆRDIG & LÅST:** `historik/gem_data.py`, `historik/kamp_hukommelse.py`, `historik/auto_afgoer.py`, `historik/regnskab_detaljer.py`, `historik/regnskab_visning.py`.
* **Mappe 5 & Udvidelser:** `udvidelser/mobil_app.py`, `udvidelser/system_tjek.py`, `udvidelser/holdnavne_oversaetter.py`, `udvidelser/historik_statistik.py`, `udvidelser/special_markeder.py`, `udvidelser/special_api.py`, `udvidelser/marked_motor.py`, `udvidelser/autopilot_bro.py`, `udvidelser/trup_og_form.py`, `udvidelser/halvleg_h2h_visning.py`, `udvidelser/dybde_begrundelse.py`, `udvidelser/historik_opbygger.py` (14 dages ægte start-historik i topligaer), `udvidelser/bookmaker_link.py` (passiv no-op kompatibilitets-stub for låst `gem_data.py`).

## Hvad vi arbejder på & Fremtidige isolerede udvidelser
* **Udviklingsstrategi (22-12-2026):** Byg og finpuds hele logikken i Python fra telefonen nu uden dobbelt frontend-vedligeholdelse. Når projektet senere åbnes på PC, kobles en hurtig 1-sekunds PWA-forside (gratis Cloudflare Pages, ingen pause ved inaktivitet) ovenpå de færdige Python-moduler.
* **Halvlegstendenser (1H vs. 2H + H2H):** `udvidelser/halvleg_h2h_visning.py` er kodet; næste finpudsning er synlig visning via ikke-låste hjælpefiler samt evt. historisk API-opslag for halvlegstal.
* **Brugeradskillelse ved deling (`udvidelser/bruger_adskillelse.py`):** Adskilt kupon-historik og regnskab pr. bruger ved deling af app-linket.
* **Nye sportsgrene (Basket, Håndbold & Amerikansk fodbold):** Udvide det hurtige parallel-spor i `kamp_intelligens.py` til flere sportsgrene.
* **Visuel Kupon-kvittering (`udvidelser/kupon_kort.py`):** Bookmaker-lignende visning af spillet kupon direkte i appen, klar til deling som billede.
* **Arkiveret / Fravalgt (18-12-2026):** Aktiv bookmaker-genvej (`udvidelser/bookmaker_link.py`) er fravalgt, da bookmakere blokerer automatisk overførsel af kuponkurv, og erstattet af en passiv no-op stub, da låste `gem_data.py` importerer `vis_bookmaker_henvisning`.
