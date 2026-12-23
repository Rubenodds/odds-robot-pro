Odds Robot Pro – Komplet Systemstatus, Historik & Ønskeliste

Opdateret: 23-12-2026 kl. 11:05 (Dansk tid) | Live: a4fvsw9j8o.streamlit.app | Repo: Rubenodds/odds-robot-pro (main, Python 3.14)

## Ufravigelige Regler

- `app.py` (2885t) er 100 % LÅST og må aldrig ændres.
- Alle hovedmapper og færdige kernefiler (`autopilot_scanner.py`, `manuel_scanner.py`, `billed_ocr.py`, `billed_parser.py`, `gem_data.py`, `regnskab_visning.py`, `kamp_hukommelse.py`, `auto_afgoer.py`, `regnskab_detaljer.py`) er 100 % LÅST og ændres ikke uden direkte ordre (`billed_ocr.py` genlåst 22-12-2026 efter godkendt ændring til `timeout=45` og model-fallback ved `TimeoutError`/`URLError`; `gem_data.py` verificeret og genlåst 23-12-2026 med GitHub-synkroniseret brugeradskillelse via `?bruger=<kode>` i `historik/brugere/kuponer_<hash>.json` og 0-stillet start uden profil).
- Alle nye funktioner bygges isoleret som selvstændige moduler i undermapper (`udvidelser/`, `odds_motor/`, `historik/`, `ai_kontrolrum/`).
- Filer holdes overskuelige og modulære (intet fast tegn-/ordloft; erstatter 11-11-2026-loftet). URL'er i kode bygges med `_P = chr(46)`, så de aldrig afkortes ved copy-paste.
- Bookmaker-agnostik: ingen hardkodede bookmakernavne i parserne; alt udtrækkes via mønstre.
- Brug kun denne `.md`-fil som systemhukommelse (ingen emojis i `.py`-kode uden for strenge). Denne fil er fredet og må aldrig nulstilles eller slettes.
- 100 % matematisk integritet – nul fake/random data. Mappe 3 bruger 50 %-odds-gulv (intet forslag under halvdelen af kampens eget odds). Intet der pauser ved inaktivitet. Ingen Supabase (erstatter 11-11-2026-kravet om Supabase Cloud).
- Økonomi, 0-stilling & aktiv godkendelse: Standardindsats på `100 kr.` hvis intet beløb findes på kuponen. Årsregnskab år for år + permanent TOTAL-SUM. Offentlig visning starter 0-stillet (`0,00 kr.`), og scannede billeder/forslag gemmes først ved aktivt tryk på `Spillet`.
- Visuel skala (1–5): Stjerner = spilværdi (value), flammer = risiko, medaljer = guld/sølv/bronze for højeste odds, nål = fastgjorte fokus-ligaer.
- Bredde & import: Agnostisk dækning af alle 24 favoritligaer (inkl. Superliga, Betinia LIGA, CampoBet 2. Division, Betano Pokalen samt globale rækker), specialmarkeder (mål/resultat, hjørnespark, spillerskud/skud på mål, tacklinger, målmandsredninger, kort, målscorere), opsamling af offsides/målspark/opstillinger (inkl. sæson 25/26) samt bagudkompatibel import fra `CSV`, `Excel` og ældre `SQLite`.

## Hvad vi har klaret (43 aktive filer – 100 % kørende)

- **Hovedfil & Tid:** `app.py` (2885t, låst), `tidsstyring/dansk_tid.py`, `kampprogram/hent_kampe.py`.
- **Mappe 1 (Autopilot) — FÆRDIG & LÅST:** `odds_motor/autopilot_scanner.py`, `odds_motor/autopilot_hjaelp.py`, `odds_motor/autopilot_kamp_feed.py`, `odds_motor/byg_kupon.py`, `odds_motor/liga_favoritter.py`.
- **Mappe 2 (Manuel Scanner) — FÆRDIG & LÅST:** `odds_motor/manuel_scanner.py`, `odds_motor/manuel_hjaelp.py`.
- **Mappe 3 (Billed- & Kupon-scanner):** `odds_motor/billed_ocr.py` (genlåst 22-12-2026 med `timeout=45` og fallback på `TimeoutError`/`URLError`), `odds_motor/billed_parser.py` (låst), `odds_motor/multi_balancering.py`, `odds_motor/billed_hjaelp.py` (opdateret 22-12-2026 med 50 %-odds-gulv, 4 skalerede forslag ~100 %, ~82 %, ~66 %, ~52 %, skift-knap, ærlige `mål-odds`-etiketter uden falske `@`-odds, ren matematisk `impl. = 100 / mål-odds` uden `* 1.04`-oppustning samt `analyser_manuel_kupon`).
- **Parallel Kamp- & Dommer-intelligens — 100 % LIVE & HURTIG:** `odds_motor/kamp_intelligens.py`, `odds_motor/kamp_hjaelp.py`, `odds_motor/dommer_intelligens.py`, `odds_motor/sports_regler.py` (ny 22-12-2026: regelprofiler for Fodbold, Håndbold, Basket og Amerikansk fodbold med periodeantal, afregningstype, gyldige markeder og `valider_periode_tal`).
- **Mappe 4 (Cloud-historik, Evig Kamphukommelse & Regnskab) — FÆRDIG & LÅST:** `historik/gem_data.py` (verificeret og genlåst 23-12-2026: GitHub-synkroniseret brugeradskillelse via `?bruger=<kode>` i `historik/brugere/kuponer_<hash>.json`, 0-stillet start uden profil, fælles kamperfaring urørt), `historik/kamp_hukommelse.py`, `historik/auto_afgoer.py`, `historik/regnskab_detaljer.py`, `historik/regnskab_visning.py`, `historik/clv_tjek.py` (ny 22-12-2026: CLV i %, kalibreringsbånd med eksplicit `n`, automatisk kupon-udpakning via `pak_kuponer_ud` og lukket `st.expander`-visning uden ny fane).
- **Mappe 5 & Udvidelser:** `udvidelser/mobil_app.py`, `udvidelser/system_tjek.py`, `udvidelser/holdnavne_oversaetter.py`, `udvidelser/historik_statistik.py`, `udvidelser/special_markeder.py`, `udvidelser/special_api.py`, `udvidelser/marked_motor.py`, `udvidelser/autopilot_bro.py`, `udvidelser/trup_og_form.py`, `udvidelser/halvleg_h2h_visning.py` (opdateret 22-12-2026 med sikker `_tal()`, `n` + `n_ht`, cachet ESPN `summary`-fallback `_hent_pause_maal_fra_summary` for maks. 5 kampe med `ttl=86400`, synlig `1H O0,5` / `2H O1,5` og `_vis_h2h_blok`), `udvidelser/dybde_begrundelse.py`, `udvidelser/historik_opbygger.py` (14 dages ægte start-historik i topligaer), `udvidelser/bookmaker_link.py` (passiv no-op kompatibilitets-stub for låst `gem_data.py`), `udvidelser/kupon_kort.py` (ny 22-12-2026: 2-linjers ombrydning med `textwrap.wrap`, 50 %-gulv-tjek, SVG-eksport og `EKSEMPEL_KUPON`), `udvidelser/bruger_adskillelse.py` (ny 22-12-2026: enkel profil-id/`?bruger=`-model med SHA-256 profil-id og JSON-backup download + dubletfri import, uden Secrets-PIN og uden Supabase).

## Hvad vi arbejder på & Fremtidige isolerede udvidelser

- **Udviklingsstrategi (23-12-2026):** Test fodbolden live først fra telefonen med `?bruger=<din_kode>` og saml rigtige spil med `taget_odds` og `lukke_odds`. Når projektet senere åbnes på PC, kobles en hurtig 1-sekunds PWA-forside (gratis Cloudflare Pages, ingen pause ved inaktivitet) ovenpå de færdige Python-moduler.
- **1. Live-test på fodbold (IGANGVÆRENDE):** Brug `a4fvsw9j8o.streamlit.app/?bruger=<din_kode>`, bekræft at `historik/brugere/kuponer_<hash>.json` oprettes på GitHub ved tryk på `Spillet`, og evaluer løbende via `historik/clv_tjek.py` (CLV i % og kalibreringsbånd med eksplicit `n`).
- **2. Flere sportsgrene (`odds_motor/sports_regler.py` → `odds_motor/kamp_intelligens.py`) — PÅ VENT:** Udvid med regelprofiler for `dart` og `tennis`, og kobl på parallel-sporet efter fodbold-testen, når første ekstra sportsgren har ægte historiske data i repoet.
- **3. Bagudkompatibel import (`CSV` / `Excel` / `SQLite`) & udvidet kampstatistik (offsides, målspark):** Bygges som isoleret modul i `historik/` ved behov efter fodbold-testen.
- **4. Oprydning af gammel UI-tekst (kun ved direkte ordre):** En låst historik-overskrift nævner stadig `Supabase` i live-appen, selv om projektet kører uden Supabase; rør den ikke uden direkte ordre.
- **5. Hurtig PWA-forside på PC (senere):** Separat frontend-lag på Cloudflare Pages mod de eksisterende Python-moduler.
- **Arkiveret / Fravalgt (18-12-2026):** Aktiv bookmaker-genvej (`udvidelser/bookmaker_link.py`) er fravalgt, da bookmakere blokerer automatisk overførsel af kuponkurv, og erstattet af en passiv no-op stub, da låste `gem_data.py` importerer `vis_bookmaker_henvisning`.

# Odds Robot Pro - Onskeliste og Roadmap

Opdateret: 23-12-2026 kl. 12:59 (dansk tid)
Repo: Rubenodds/odds-robot-pro (main, Python 3.14)
Live: a4fvsw9j8o (Streamlit Cloud)

## Arkitektur- og sikkerhedsregler (uroerlige)
1. Laaste filer (100 % urorte): app.py (2885t), autopilot_scanner.py, manuel_scanner.py, billed_ocr.py (timeout=45 og fallback), billed_parser.py, gem_data.py (GitHub-synkroniseret brugeradskillelse via ?bruger=<kode> i historik/brugere/kuponer_<hash>.json og 0-stillet start uden profil), regnskab_visning.py, kamp_hukommelse.py, auto_afgoer.py, regnskab_detaljer.py.
2. Alt nyt bygges isoleret i udvidelser/, odds_motor/, historik/ eller ai_kontrolrum/. Bookmaker-agnostisk parsing.
3. Modulaere, korte filer (nemme at kopiere fra telefon). URL'er med _P = chr(46). Ingen emojis i .py-kode uden for strenge. Visuel skala: stjerner=value, flammer=risiko, medaljer=hoejeste odds, naal=fokus-liga.
4. Nul fake/random data. Mappe 3 har 50 %-odds-gulv. Standardindsats 100 kr., 0-stillet start (0,00 kr.), gem kun ved aktivt tryk paa Spillet. Intet der pauser ved inaktivitet. Ingen Supabase. Kun ai_kontrolrum/onskeliste_roadmap.md som fredet systemhukommelse.
5. Udfordr ideer proaktivt, ryd doede funktioner, hold denne fil fuldt flettet med dansk tid, og udsted frisk startnoegle ved aendringer.

## Aktuel status (45 aktive filer paa main, Python 3.14)
- odds_motor/reel_vaerdi.py: Marginfri fair odds (beregn_fair_odds_gruppe), reel EV + spring_nr2_pct (beregn_reel_vaerdi), 50 %-odds-gulv og kvart-Kelly indsatsstyring (anbefal_indsats: 100 kr. standard ved n < 30, 25-200 kr. spaend ved n >= 30).
- udvidelser/odds_afvigelse.py: Afvigelsesscanner (analyser_marked_afvigelse, scan_odds_afvigelser, vis_afvigelse_boks) koblet paa odds_motor/reel_vaerdi.py med min. 3 udbydere, +15 % over median og filter-bevidst session-cache.
- udvidelser/halvleg_h2h_visning.py: Summary-fallback, maks. 5 kampe, ttl=86400.
- udvidelser/bruger_adskillelse.py: JSON-backup download + dubletfri import.
- historik/clv_tjek.py (med pak_kuponer_ud), odds_motor/sports_regler.py, udvidelser/kupon_kort.py og aerlige maal-odds i odds_motor/billed_hjaelp.py.
- udvidelser/bookmaker_link.py: Beholdt som passiv no-op stub under fodbold-testen.

## Prioriteret roadmap

### 1. NAEESTE: Live-test paa fodbold med ?bruger=<din_kode>
- Maal: Saml mindst 30 rigtige afgjorte fodboldspil (100 kr. standardindsats, gem kun ved aktivt tryk paa Spillet) og evaluer dem i historik/clv_tjek.py.
- Kontrolpunkt: Foerst ved n >= 30 maa anbefal_indsats skrue op eller ned mellem 25 kr. og 200 kr.
- Oprydning efter test: Vurder om udvidelser/bookmaker_link.py skal slettes eller kobles paa PWA-forsiden.

### 2. Nye sportsgrene (dart, tennis m.fl.)
- Status: Sat paa vent til efter fodbold-testen er evalueret.

### 3. CSV/Excel/SQLite-import samt offsides/maalspark
- Status: Afventer resultater fra live-testen.

### 4. 1-sekunds Cloudflare Pages PWA-forside paa PC
- Status: Senere fase oven paa de isolerede Python-moduler.
