# Odds Robot Pro - Ønskeliste og Roadmap

Opdateret: 27-12-2026 kl. 18:18 (dansk tid)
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
- udvidelser/kupon_kort.py: Afsluttet og aktivt.
- udvidelser/bruger_adskillelse.py: Ligger i udvidelser/.
- udvidelser/bookmaker_filter.py: Vælger højeste reelle odds blandt dansk-licenserede spiludbydere som selve forslaget, mens alle indlæste bookmakere indgår i median, nr. 2 og n.
- udvidelser/samlet_forslag_pipeline.py: Opdateret 26-12-2026 kl. 16:02 med direkte kilde-filtrering via valg_matcher_kamp() fra udvidelser/hold_event_laas.py før rangscore-beregning, så forkerte hold (fx Leeds United 1.0/1.5 på andre League One-kampe) kasseres ved kilden.
- udvidelser/hold_event_laas.py: Strammet 26-12-2026 kl. 15:12 med fuld ordlighed på holdnavn (ingen delsekvens-smuthuller), krav om matchende event_id som standard (krev_event_id=True) og rent ASCII-variabelnavn (_NEUTRAL_MOENSTER). Koblet direkte ind i udvidelser/samlet_forslag_pipeline.py kl. 16:02.
- udvidelser/bet_builder_forslag.py: Opdateret 27-12-2026 kl. 18:18 som isoleret udkast til samme-kamps Bet Builder-kuponer ud fra brugerens valgte maal_odds (ingen fast lås på 40), med event_id-lås, korrelationsjustering og ærlig melding hvis de reelle markeder ikke når mål-oddset.
- udvidelser/dommer_opslag.py: Klar som isoleret udkast (26-12-2026 kl. 13:55) med holdnavns-normalisering, officials-parser og ærlig fallback "Ikke fundet i datakilde", ikke koblet ind endnu.
- historik/forslag_skyggelog.py: Komplet skyggelog med separat spiller- og retningsmatch (over/under) på player_* og totals, sikker JSONL-læsning og auto-afgørelse af bekræftede kampe.
- udvidelser/skyggelog_statistik.py: Opdateret 26-12-2026 kl. 13:43 så skyggeloggen lærer i det skjulte uden at vise enkeltforslag og kun opgør ramt/ikke ramt/afventer (samt fordeling pr. marked), adskilt fra faktisk kr.-regnskab læst read-only fra historik/gemte_kuponer.json.
- udvidelser/mobil_app.py: Viser vis_skyggelog_statistik() åbent for alle på Fane 5 (bag VIS_SKYGGELOG_STATISTIK = True), mens delings- og admin-knapper stadig kræver ?admin=1.
- odds_motor/dynamisk_kupon_stop.py: Klar som isoleret udkast (26-12-2026 kl. 13:52), ikke koblet ind endnu efter ønske.
- historik/koer_daglig_skyggelog.py + .github/workflows/skyggelog_auto.yml: Automatisk kørsel kl. 07:15, 15:15 og 22:15 UTC via ODDS_API_KEY (odds + scores med daysFrom=3 på 7 fodboldligaer) og commit af historik/skyggelog_forslag.jsonl tilbage til GitHub uden Supabase og uden inaktivitetspause.

## Prioriteret roadmap
1. Live-test på fodbold med skjult modellæring og separat kupon-regnskab [VALGT NÆSTE]
   - Følg ramt vs. ikke ramt på stille forslag pr. markedskategori, mens kr.-regnskabet udelukkende opgøres på spillede kuponer i historik/gemte_kuponer.json.
2. Bet Builder / samme-kamps-kuponer efter valgt ca.-odds [UDKAST KLAR 27-12-2026 kl. 18:18 - PÅ ØNSKELISTEN]
   - Brugeren vælger frit et ca. mål-odds (maal_odds), hvorefter udvidelser/bet_builder_forslag.py sammensætter færrest mulige stærke ben fra samme event_id med korrelationsjustering og separat flag for Sub-garanti, kun på markeder med reelle live-odds.
3. Dynamisk kampantal op til Maks. kampe [RETTELSE PÅ ØNSKELISTEN - SENERE]
   - Stop kuponopbygning så snart brugerens valgte min_odds er nået inden for maks_odds (uanset om det rammer lige over min_odds eller lidt højere med færre kampe), og brug maks_kampe som øvre loft frem for fyldmål. Udkast ligger klar i odds_motor/dynamisk_kupon_stop.py, men kobles først på senere.
4. Dommeropslag og ærlig fallback-tekst [RETTELSE PÅ ØNSKELISTEN - SENERE]
   - Kobl udvidelser/dommer_opslag.py på visningen så holdnavne med &/støjord (fx Brighton & Hove Albion) og officials-lister fanger allerede udpegede dommere, og erstat "Dommer: Ikke udpeget endnu" med "Ikke fundet i datakilde", når opslaget er tomt.
5. Flere sportsgrene (afventer resultat af fodbold-test)
   - Udvidelse via periode-adapter i odds_motor/ og historik/ uden ændringer i låste kernefiler.
6. Hurtig PWA-forside på PC (senere spor)
   - Tynd frontend oven på de isolerede Python-moduler.
