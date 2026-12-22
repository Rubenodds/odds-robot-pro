Odds Robot Pro – Komplet Systemstatus, Historik & Ønskeliste

Opdateret: 22-12-2026 kl. 21:55 (Dansk tid) | Live: a4fvsw9j8o.streamlit.app | Repo: Rubenodds/odds-robot-pro (main, Python 3.14)

## Ufravigelige Regler

- `app.py` (2885t) er 100 % LÅST og må aldrig ændres.
- Alle hovedmapper og færdige kernefiler (`autopilot_scanner.py`, `manuel_scanner.py`, `billed_ocr.py`, `billed_parser.py`, `gem_data.py`, `regnskab_visning.py`, `kamp_hukommelse.py`, `auto_afgoer.py`, `regnskab_detaljer.py`) er 100 % LÅST og ændres ikke uden direkte ordre (`billed_ocr.py` genlåst 22-12-2026 efter godkendt ændring til `timeout=45` og model-fallback ved `TimeoutError`/`URLError`).
- Alle nye funktioner bygges isoleret som selvstændige moduler i undermapper (`udvidelser/`, `odds_motor/`, `historik/`, `ai_kontrolrum/`).
- Filer holdes overskuelige og modulære (intet fast 3.000-tegns-loft). URL'er i kode bygges med `_P = chr(46)`, så de aldrig afkortes ved copy-paste.
- Brug kun denne `.md`-fil som systemhukommelse (ingen emojis i `.py`-kode uden for strenge). Denne fil er fredet og må aldrig nulstilles eller slettes.
- 100 % matematisk integritet – nul fake/random data. Mappe 3 bruger 50 %-odds-gulv (intet forslag under halvdelen af kampens eget odds). Intet der pauser ved inaktivitet. Ingen Supabase.

## Hvad vi har klaret (43 aktive filer – 100 % kørende)

- **Hovedfil & Tid:** `app.py` (2885t, låst), `tidsstyring/dansk_tid.py`, `kampprogram/hent_kampe.py`.
- **Mappe 1 (Autopilot) — FÆRDIG & LÅST:** `odds_motor/autopilot_scanner.py`, `odds_motor/autopilot_hjaelp.py`, `odds_motor/autopilot_kamp_feed.py`, `odds_motor/byg_kupon.py`, `odds_motor/liga_favoritter.py`.
- **Mappe 2 (Manuel Scanner) — FÆRDIG & LÅST:** `odds_motor/manuel_scanner.py`, `odds_motor/manuel_hjaelp.py`.
- **Mappe 3 (Billed- & Kupon-scanner):** `odds_motor/billed_ocr.py` (genlåst 22-12-2026 med `timeout=45` og fallback på `TimeoutError`/`URLError`), `odds_motor/billed_parser.py` (låst), `odds_motor/multi_balancering.py`, `odds_motor/billed_hjaelp.py` (opdateret 22-12-2026 med 50 %-odds-gulv, 4 skalerede forslag ~100 %, ~82 %, ~66 %, ~52 %, skift-knap, ærlige `mål-odds`-etiketter uden falske `@`-odds, ren matematisk `impl. = 100 / mål-odds` uden `* 1.04`-oppustning samt `analyser_manuel_kupon`).
- **Parallel Kamp- & Dommer-intelligens — 100 % LIVE & HURTIG:** `odds_motor/kamp_intelligens.py`, `odds_motor/kamp_hjaelp.py`, `odds_motor/dommer_intelligens.py`, `odds_motor/sports_regler.py` (ny 22-12-2026: regelprofiler for Fodbold, Håndbold, Basket og Amerikansk fodbold med periodeantal, afregningstype, gyldige markeder og `valider_periode_tal`).
- **Mappe 4 (Cloud-historik, Evig Kamphukommelse & Regnskab) — FÆRDIG & LÅST:** `historik/gem_data.py`, `historik/kamp_hukommelse.py`, `historik/auto_afgoer.py`, `historik/regnskab_detaljer.py`, `historik/regnskab_visning.py`, `historik/clv_tjek.py` (ny 22-12-2026: CLV i %, kalibreringsbånd med eksplicit `n`, automatisk kupon-udpakning via `pak_kuponer_ud` og lukket `st.expander`-visning uden ny fane).
- **Mappe 5 & Udvidelser:** `udvidelser/mobil_app.py`, `udvidelser/system_tjek.py`, `udvidelser/holdnavne_oversaetter.py`, `udvidelser/historik_statistik.py`, `udvidelser/special_markeder.py`, `udvidelser/special_api.py`, `udvidelser/marked_motor.py`, `udvidelser/autopilot_bro.py`, `udvidelser/trup_og_form.py`, `udvidelser/halvleg_h2h_visning.py` (opdateret 22-12-2026 med sikker `_tal()`, `n` + `n_ht`, cachet ESPN `summary`-fallback `_hent_pause_maal_fra_summary` for maks. 5 kampe med `ttl=86400`, synlig `1H O0,5` / `2H O1,5` og `_vis_h2h_blok`), `udvidelser/dybde_begrundelse.py`, `udvidelser/historik_opbygger.py` (14 dages ægte start-historik i topligaer), `udvidelser/bookmaker_link.py` (passiv no-op kompatibilitets-stub for låst `gem_data.py`), `udvidelser/kupon_kort.py` (ny 22-12-2026: 2-linjers ombrydning med `textwrap.wrap`, 50 %-gulv-tjek, SVG-eksport og `EKSEMPEL_KUPON`), `udvidelser/bruger_adskillelse.py` (ny 22-12-2026: SHA-256 profil-id og atomisk JSON-lagring i `historik/brugere/` uden Supabase).

## Hvad vi arbejder på & Fremtidige isolerede udvidelser

- **Udviklingsstrategi (22-12-2026):** Test fodbolden live først fra telefonen og saml rigtige spil med `taget_odds` og `lukke_odds`. Når projektet senere åbnes på PC, kobles en hurtig 1-sekunds PWA-forside (gratis Cloudflare Pages, ingen pause ved inaktivitet) ovenpå de færdige Python-moduler.
- **1. Live-test på fodbold (IGANGVÆRENDE):** Brug `a4fvsw9j8o.streamlit.app` og evaluer løbende via `historik/clv_tjek.py` (CLV i % og kalibreringsbånd med eksplicit `n`).
- **2. Flere sportsgrene (`odds_motor/sports_regler.py` → `odds_motor/kamp_intelligens.py`):** Udvid med regelprofiler for `dart` og `tennis`, og kobl på parallel-sporet, når første ekstra sportsgren har ægte historiske data i repoet.
- **3. Oprydning af gammel UI-tekst (kun ved direkte ordre):** En låst historik-overskrift nævner stadig `Supabase` i live-appen, selv om projektet kører uden Supabase; rør den ikke uden direkte ordre.
- **4. Hurtig PWA-forside på PC (senere):** Separat frontend-lag på Cloudflare Pages mod de eksisterende Python-moduler.
- **Arkiveret / Fravalgt (18-12-2026):** Aktiv bookmaker-genvej (`udvidelser/bookmaker_link.py`) er fravalgt, da bookmakere blokerer automatisk overførsel af kuponkurv, og erstattet af en passiv no-op stub, da låste `gem_data.py` importerer `vis_bookmaker_henvisning`.
