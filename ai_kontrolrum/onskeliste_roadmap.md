# Odds Robot Pro – Komplet Systemstatus, Historik & Ønskeliste
📅 Opdateret: 05-12-2026 kl. 20:36 (Dansk tid) | Live: a4fvsw9j8o.streamlit.app | Repo: Rubenodds/odds-robot-pro

## Ufravigelige Regler
1. `app.py` (2885t) er 100 % LÅST og må aldrig ændres.
2. Låste moduler (`autopilot_scanner.py`, `manuel_scanner.py`, `gem_data.py`, `regnskab_visning.py`) ændres ikke uden direkte ordre.
3. Alle nye funktioner bygges isoleret i undermapper (`udvidelser/`, `odds_motor/`, `historik/`, `ai_kontrolrum/`).
4. Mobil- & Safari-sikkerhed: Kodeblokke holdes skarpt under ca. 3.000 tegn og splittes i små hjælpefiler ved behov. URL'er i kode bygges med `_P = chr(46)`, så de aldrig afkortes ved copy-paste.
5. Brug kun denne `.md`-fil som systemhukommelse (ingen emojis i `.py`-kode uden for strenge).

## Hvad vi har lavet (31 aktive filer – 100 % kørende)
* **Hovedfil & Tid:** `app.py` (2885t, låst), `tidsstyring/dansk_tid.py` (`hent_dansk_nu`, `formater_dansk_tid`, `konverter_til_dansk`, `vaelg_tidsramme`), `kampprogram/hent_kampe.py`.
* **Mappe 1 (Autopilot) — FÆRDIG & LÅST:** `odds_motor/autopilot_scanner.py`, `odds_motor/autopilot_hjaelp.py`, `odds_motor/autopilot_kamp_feed.py`, `odds_motor/byg_kupon.py`, `odds_motor/liga_favoritter.py` (hent 5 dage frem inkl. venskabskampe, 24 favoritligaer, tidsrammer 3T–12T + frit felt, smart rotation ved gentagne klik, anti-dublet, markeds-realisme, top 3 bookmakere, stjerner ⭐ 1–5 & flammer 🔥 1–5, gemmer ved 🚀 SPILLET).
* **Mappe 2 (Manuel Scanner) — FÆRDIG & LÅST:** `odds_motor/manuel_scanner.py`, `odds_motor/manuel_hjaelp.py` (liga-flueben 📌, søgbar klub-menu med anti-dobbeltvalg, Kun Resultatspil, interaktivt 🎯 mål-odds, taktiske 💡 Hvorfor?-begrundelser, Guld/Sølv/Bronze og gemmer ved 🚀 SPILLET).
* **Mappe 3 (Billed- & Kupon-scanner) — FÆRDIG & LÅST:** `odds_motor/billed_ocr.py`, `odds_motor/billed_hjaelp.py`, `odds_motor/billed_parser.py`, `odds_motor/multi_balancering.py` (kampblok-OCR på tværs af bookmakere, mørk kuponstamme, Open-Meteo stadionvejr, ✅ Godt / ⚠️ Skidt pr. kamp, multivalg, live Før/Nu-kuponanalyse og gemmer ved 🚀 SPILLET).
* **Parallel Kamp- & Dommer-intelligens — 100 % LIVE & HURTIG:**
  * `odds_motor/kamp_intelligens.py` + `odds_motor/kamp_hjaelp.py` (parallel hentning via `ThreadPoolExecutor` af form, Open-Meteo + wttr.in vejr, skader og indendørs-filtrering).
  * `odds_motor/dommer_intelligens.py` (koblet på Football-Data.org API med `FOOTBALL_DATA_KEY`, 2-timers cache, henter dommernavne før kickoff på top-12 ligaer).
* **Mappe 4 (Cloud-historik & Regnskab) — FÆRDIG & LÅST:** `historik/gem_data.py`, `historik/regnskab_visning.py` (permanent GitHub Cloud-lagring i `historik/gemte_kuponer.json` via GitHub-token i Secrets så alt overlever Reboot, 0-sek RAM-cache, dato-mapper, samlet TOTAL SUM, Hitrate, ROI, 3 statusfaner, 1-kliks afgørelse ✅/❌/⏳ og 🗑️ Slet-knap).
* **Mappe 5 & Udvidelser:**
  * `udvidelser/holdnavne_oversaetter.py` (`normaliser_hold`, `normaliser_holdnavn`, `samme_hold` – synkroniseret med Football-Data.org).
  * `udvidelser/historik_statistik.py` (`hent_dommer_profil` med kortsnit og stil, `hent_h2h_profil`, `hent_hold_profil` samt `hent_halvlegs_tendens` klar til aktivering).
  * `udvidelser/special_markeder.py`, `udvidelser/special_api.py`, `udvidelser/marked_motor.py` (isoleret specialmarkeds-scanner til skud, målscorere, kort, tacklinger m.m.).
  * `udvidelser/autopilot_bro.py`, `udvidelser/mobil_app.py` (iPhone PWA / Hjemmeskærm + RAM-rydning), `udvidelser/system_tjek.py`.

## Hvad der er næst (Prioriteret Kø & Nye Ønsker)
1. **Skjule Beta Systemtjek i mobil-app (kode klar):** Opdatere `udvidelser/system_tjek.py`, så panelet er 100 % skjult i mobil-appen (`standalone`) og for almindelige brugere, men synligt for dig på web via `/?admin=1`.
2. **Aktivere Halvlegstendenser (1. halvleg vs. 2. halvleg + H2H):** Koble `hent_halvlegs_tendens` fra `udvidelser/historik_statistik.py` synligt ind i kampanalysen.
3. **Nye sportsgrene (Basket, Håndbold & Amerikansk fodbold):** Udvide det hurtige parallel-spor i `kamp_intelligens.py` til flere sportsgrene.
4. **Brugeradskillelse ved deling (`udvidelser/bruger_adskillelse.py`):** Gøre det muligt at dele app-linket med andre, så hver bruger får sin egen adskilte kupon-historik og regnskab.
5. **Bookmaker-genvej (`udvidelser/bookmaker_link.py`):** Valg af foretrukken bookmaker (f.eks. Bet365) med 1-klik direkte link + auto-kopiering af kamp og spil til udklipsholderen.
6. **Visuel Kupon-kvittering (`udvidelser/kupon_kort.py`):** Flot bookmaker-lignende visning af spillet kupon direkte i appen, klar til deling som billede.
