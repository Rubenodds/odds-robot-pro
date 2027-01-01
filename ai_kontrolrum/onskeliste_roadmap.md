# Odds Robot Pro - Ønskeliste og Roadmap

Opdateret: 01-01-2027 kl. 19:36 (dansk tid)
Repo: Rubenodds/odds-robot-pro
Live: a4fvsw9j8o.streamlit.app

## Låste regler og arkitektur
1. app.py (2885t) og kernefiler (autopilot_scanner, manuel_scanner, billed_ocr, billed_parser, gem_data, regnskab_visning, kamp_hukommelse, auto_afgoer, regnskab_detaljer) er 100% LÅST.
2. Alt nyt bygges isoleret i udvidelser/, odds_motor/, historik/ eller ai_kontrolrum/.
3. Hold filer overskuelige og modulære. Byg URL'er med _P = chr(46). Ingen emojis uden for strenge.
4. Nul fake/random data. Mappe 3 bruger 50%-odds-gulv (aldrig under halvdelen af kampens eget odds). Intet der pauser ved inaktivitet. Ingen Supabase.
5. Udfordr idéer proaktivt, ryd døde funktioner, opdater ai_kontrolrum/onskeliste_roadmap.md (fuld flettet fil) med dansk tid, og giv frisk startnøgle ved ændringer.

## Leveret og aktivt
- billed_hjaelp.py: Urørt (bekræftet fejlfri ift. Leeds United-lækagen). 50%-odds-gulv + 4 skalerede valg + skift-knap.
- udvidelser/halvleg_h2h_visning.py: Henter 1H O0,5, 2H O1,5, PPG hjemme/ude og H2H på reelle kampe og fylder pausetal op via summary op til 5 kampe (n_ht < _MAKS_SUMMARY).
- udvidelser/kupon_kort.py: Opdateret 01-01-2027 kl. 18:40 med bagudkompatibel kobling til vis_bet_builder_panel() under kupon-opbygningen (kræver event_id, hjemme, ude og bet_builder_kandidater).
- udvidelser/bruger_adskillelse.py: Ligger i udvidelser/.
- udvidelser/bookmaker_filter.py: Vælger højeste reelle odds blandt dansk-licenserede spiludbydere som selve forslaget, mens alle indlæste bookmakere indgår i median, nr. 2 og n.
- udvidelser/samlet_forslag_pipeline.py: Opdateret 26-12-2026 kl. 16:02 med direkte kilde-filtrering via valg_matcher_kamp() fra udvidelser/hold_event_laas.py før rangscore-beregning, så forkerte hold (fx Leeds United 1.0/1.5 på andre League One-kampe) kasseres ved kilden.
- udvidelser/hold_event_laas.py: Strammet 26-12-2026 kl. 15:12 med fuld ordlighed på holdnavn (ingen delsekvens-smuthuller), krav om matchende event_id som standard (krev_event_id=True) og rent ASCII-variabelnavn (_NEUTRAL_MOENSTER). Koblet direkte ind i udvidelser/samlet_forslag_pipeline.py kl. 16:02.
- udvidelser/bet_builder_forslag.py: Opdateret 01-01-2027 kl. 18:48 så spiller_scorer (player_goals, player_goal_scorer_anytime) og skud_paa_maal (player_shots_on_target) er adskilt fra assist_og_maal_assist og skud_i_alt, låst på event_id med korrelationsjustering og frit valgt maal_odds.
- udvidelser/bet_builder_visning.py: Opdateret 01-01-2027 kl. 18:48 med separate valgmuligheder for Spiller scorer og Skud paa maal (begge valgt som standard) under kupon-opbygningen via udvidelser/kupon_kort.py.
- historik/saeson_maalform.py: Opdateret 01-01-2027 kl. 19:31 som rent sæson-arkiv (75% igangværende sæson / 25% sidste sæson) fra historik/saeson_kampdata.jsonl: holdets scorede og indkasserede mål, separat hjemme- og udeform samt spillerens mål, skud på mål, afleveringer, målmandsredninger, tacklinger, frispark begået, frispark fået og kort (samlet + gule/røde) pr. 90 min (min. 45 min/kamp, None ved manglende data).
- odds_motor/spiller_kort_matchup.py: Opdateret 01-01-2027 kl. 19:36 i odds_motor/ (adskilt fra historik/) til enkeltstående spillerkort-dueller: tager nu også afleveringer, redninger, mål, skud på mål og frispark fået pr. 90 min med i udtræk og forklaring, mens prioritet_score holdes fokuseret på kort, frispark begået, tacklinger og direkte zone-duel.
- udvidelser/dommer_opslag.py: Klar som isoleret udkast (26-12-2026 kl. 13:55) med holdnavns-normalisering, officials-parser og ærlig fallback "Ikke fundet i datakilde", ikke koblet ind endnu.
- historik/forslag_skyggelog.py: Komplet skyggelog med separat spiller- og retningsmatch (over/under) på player_* og totals, sikker JSONL-læsning og auto-afgørelse af bekræftede kampe.
- udvidelser/skyggelog_statistik.py: Opdateret 26-12-2026 kl. 13:43 så skyggeloggen lærer i det skjulte uden at vise enkeltforslag og kun opgør ramt/ikke ramt/afventer (samt fordeling pr. marked), adskilt fra faktisk kr.-regnskab læst read-only fra historik/gemte_kuponer.json.
- udvidelser/mobil_app.py: Viser vis_skyggelog_statistik() åbent for alle på Fane 5 (bag VIS_SKYGGELOG_STATISTIK = True), mens delings- og admin-knapper stadig kræver ?admin=1.
- odds_motor/dynamisk_kupon_stop.py: Klar som isoleret udkast (26-12-2026 kl. 13:52), ikke koblet ind endnu efter ønske.
- historik/koer_daglig_skyggelog.py + .github/workflows/skyggelog_auto.yml: Automatisk kørsel kl. 07:15, 15:15 og 22:15 UTC via ODDS_API_KEY (odds + scores med daysFrom=3 på 7 fodboldligaer) og commit af historik/skyggelog_forslag.jsonl tilbage til GitHub uden Supabase og uden inaktivitetspause.

## Prioriteret roadmap
1. Live-test på fodbold med skjult modellæring, sæson-arkiv og separat kupon-regnskab [VALGT NÆSTE]
   - Følg ramt vs. ikke ramt på stille forslag pr. markedskategori, fyld historik/saeson_kampdata.jsonl med reelle kamp- og spillerrækker (inkl. modstander, position, afleveringer, redninger, tacklinger, frispark begået/fået og kort) til historik/saeson_maalform.py og odds_motor/spiller_kort_matchup.py, og hold kr.-regnskabet på historik/gemte_kuponer.json.
2. Bet Builder / samme-kamps-kuponer efter valgt ca.-odds [ADSKILTE MARKEDSVALG 01-01-2027 kl. 18:48]
   - Flettet ind i vis_kupon_kort() under kupon-opbygningen (ikke på Fane 5) med separate valg for Spiller scorer, Assist / mål eller assist, Skud på mål, Skud i alt, Forseelser begået og imod, Kort samt BTTS / over-under mål.
3. Dynamisk kampantal op til Maks. kampe [RETTELSE PÅ ØNSKELISTEN - SENERE]
   - Stop kuponopbygning så snart brugerens valgte min_odds er nået inden for maks_odds (uanset om det rammer lige over min_odds eller lidt højere med færre kampe), og brug maks_kampe som øvre loft frem for fyldmål. Udkast ligger klar i odds_motor/dynamisk_kupon_stop.py, men kobles først på senere.
4. Dommeropslag og ærlig fallback-tekst [RETTELSE PÅ ØNSKELISTEN - SENERE]
   - Kobl udvidelser/dommer_opslag.py på visningen så holdnavne med &/støjord (fx Brighton & Hove Albion) og officials-lister fanger allerede udpegede dommere, og erstat "Dommer: Ikke udpeget endnu" med "Ikke fundet i datakilde", når opslaget er tomt.
5. Flere sportsgrene (afventer resultat af fodbold-test)
   - Udvidelse via periode-adapter i odds_motor/ og historik/ uden ændringer i låste kernefiler.
6. Hurtig PWA-forside på PC (senere spor)
   - Tynd frontend oven på de isolerede Python-moduler.
# Odds Robot Pro - Onskeliste og Roadmap

- Opdateret (dansk tid): 01-01-2027 kl. 19:54 CET
- Startnoegle: ORP-20270101-1954-AFVIGELSE-DK-V6
- Repo: Rubenodds/odds-robot-pro (branch: main)
- Live: a4fvsw9j8o.streamlit.app

## Faste arkitektur-regler
1. app.py (2885t) og 9 kernefiler er 100% LAAST.
2. Alt nyt isoleres i udvidelser/, odds_motor/, historik/ eller ai_kontrolrum/.
3. Modulaer opbygning, URL-bygning med _P = chr(46), ingen emojis uden for strenge.
4. Nul fake/random data, 50%-odds-gulv i Mappe 3, ingen inaktivitetspause, ingen Supabase.
5. Proaktiv udfordring, oprydning og fuld flettet roadmap med dansk tid og frisk startnoegle ved aendringer.

## Aktuel status (01-01-2027 kl. 19:54 CET)
- Live fodbold-test koerer uden inaktivitetspause; 287 Odds API-kreditter tilbage efter foerste scan (213 brugt).
- historik/saeson_maalform.py koerer som rent saeson-arkiv uden syntetiske fallback-tal.
- odds_motor/spiller_kort_matchup.py udvidet med afleveringer, redninger, maal, skud paa maal og frispark faaet pr. 90 min med kort-fokuseret prioritet_score.
- odds_motor/kredit_vogter.py bruger dansk licens-whitelist via bookmakers= (1 region-aekvivalent op til 10 bookmakers), pinnacle som benchmark, dynamisk TTL efter kickoff-tid og eksplicit VogterSvar-status.
- odds_motor/afvigelse.py (erstatter forslaget fejlodds_forklarer.py) bevarer nye spillere (0 ekstra API-kreditter) og forklarer praecist hvilken dansk-licenseret bookmaker der har top-oddset mod median, nr. 2 og pinnacle.

## Naeste opgaver og oenskeliste
- [ ] Overskriv odds_motor/afvigelse.py og ai_kontrolrum/onskeliste_roadmap.md paa main (hvis afvigelse.py ikke er laast).
- [ ] Afstem DANSKE_LICENS_BOOKMAKERS mod de konkrete danske konti brugeren spiller hos.
- [ ] Kobl Fane 1, Fane 2 og kuponscanner gennem samme KreditVogter-instans for 0-kredit genbrug.
- [ ] Filtrer /v4/sports/{sport}/events (0 kreditter) paa kampstart-vindue foer kald til spillermarkeder.
- [ ] Adskil maalmands-rangering fra markspillere, saa redninger_pr_90 kun vaegtes paa maalmandsposition.
# Odds Robot Pro - Onskeliste og Roadmap

- Opdateret (dansk tid): 01-01-2027 kl. 20:39 CET
- Startnoegle: ORP-20270101-2039-BYGKUPON-KOMPLET-V10
- Repo: Rubenodds/odds-robot-pro (branch: main)
- Live: a4fvsw9j8o.streamlit.app

## Faste arkitektur-regler
1. app.py (2885t) og 9 kernefiler er 100% LAAST.
2. Alt nyt isoleres i udvidelser/, odds_motor/, historik/ eller ai_kontrolrum/.
3. Modulaer opbygning, URL-bygning med _P = chr(46), ingen emojis uden for strenge.
4. Nul fake/random/skalerede data, 50%-odds-gulv i Mappe 3, ingen inaktivitetspause, ingen Supabase.
5. Proaktiv udfordring, oprydning og fuld flettet roadmap med dansk tid og frisk startnoegle ved aendringer.

## Aktuel status (01-01-2027 kl. 20:39 CET)
- Live fodbold-test koerer uden inaktivitetspause; 287 Odds API-kreditter tilbage efter foerste scan (213 brugt).
- historik/saeson_maalform.py koerer som rent saeson-arkiv uden syntetiske fallback-tal.
- odds_motor/spiller_kort_matchup.py udvidet med afleveringer, redninger, maal, skud paa maal og frispark faaet pr. 90 min med kort-fokuseret prioritet_score.
- odds_motor/kredit_vogter.py bruger dansk licens-whitelist via bookmakers= (1 region-aekvivalent op til 10 bookmakers), pinnacle som benchmark, dynamisk TTL efter kickoff-tid og eksplicit VogterSvar-status.
- odds_motor/afvigelse.py genskabt med eksakte imports fra odds_motor.reel_vaerdi samt analyser_marked_afvigelse, scan_odds_afvigelser og vis_afvigelse_boks med dansk licens-stempel.
- odds_motor/byg_kupon.py erstatter skalerede maal-odds og dublet-forslag med vurder_spillet_byg_vaeddemal() og vis_byg_kupon_vurdering() under 50%-odds-gulvet i Mappe 3.

## Naeste opgaver og oenskeliste
- [ ] Overskriv odds_motor/byg_kupon.py og ai_kontrolrum/onskeliste_roadmap.md paa main og tjek at eksisterende imports i Mappe 3 matcher.
- [ ] Afstem _DANSKE_LICENS_NOEGLER og DANSKE_LICENS_BOOKMAKERS mod de konkrete danske konti brugeren spiller hos.
- [ ] Kobl Fane 1, Fane 2 og kuponscanner gennem samme KreditVogter-instans for 0-kredit genbrug.
- [ ] Filtrer /v4/sports/{sport}/events (0 kreditter) paa kampstart-vindue foer kald til spillermarkeder.
- [ ] Adskil maalmands-rangering fra markspillere, saa redninger_pr_90 kun vaegtes paa maalmandsposition.
