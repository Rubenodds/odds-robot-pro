# Odds Robot Pro - Onskeliste og Roadmap

Opdateret: 26-12-2026 kl. 13:17 (dansk tid)
Repo: Rubenodds/odds-robot-pro
Live: a4fvsw9j8o.streamlit.app
Status: Fodbold-test koerer live (1880 udfald hentet, 4 forslag logget i historik/skyggelog_forslag.jsonl) inkl. bookmaker_filter.py, samlet_forslag_pipeline.py, halvleg_h2h_visning.py, kupon_kort.py, bruger_adskillelse.py, udvidelser/skyggelog_statistik.py, udvidelser/mobil_app.py (offentlig hitrate-statistik + admin-laaste vaerktoejer), historik/forslag_skyggelog.py, historik/koer_daglig_skyggelog.py og .github/workflows/skyggelog_auto.yml

## Laaste regler og arkitektur

1. app.py (2885t) og kernefiler (autopilot_scanner, manuel_scanner, billed_ocr, billed_parser, gem_data, regnskab_visning, kamp_hukommelse, auto_afgoer, regnskab_detaljer) er 100% LAAST.
2. Alt nyt bygges isoleret i udvidelser/, odds_motor/, historik/ eller ai_kontrolrum/.
3. Hold filer overskuelige og modulaere. Byg URL'er med _P = chr(46). Ingen emojis uden for strenge.
4. Nul fake/random data. Mappe 3 bruger 50%-odds-gulv (aldrig under halvdelen af kampens eget odds). Intet der pauser ved inaktivitet. Ingen Supabase.
5. Udfordr ideer proaktivt, ryd doede funktioner, opdater ai_kontrolrum/onskeliste_roadmap.md (fuld flettet fil) med dansk tid, og giv frisk startnoegle ved aendringer.

## Leveret og aktivt

- billed_hjaelp.py: 50%-odds-gulv + 4 skalerede valg + skift-knap.
- udvidelser/halvleg_h2h_visning.py: Henter 1H O0,5, 2H O1,5, PPG hjemme/ude og H2H paa reelle kampe og fylder pausetal op via summary op til 5 kampe (n_ht < _MAKS_SUMMARY).
- udvidelser/kupon_kort.py: Afsluttet og aktivt.
- udvidelser/bruger_adskillelse.py: Ligger i udvidelser/.
- udvidelser/bookmaker_filter.py: Vaelger hoejeste reelle odds blandt dansk-licenserede spiludbydere som selve forslaget, mens alle indlaeste bookmakere indgaar i median, nr. 2 og n.
- udvidelser/samlet_forslag_pipeline.py: Importerer udvidelser.bookmaker_filter, samler markedsspredning, reel spillerform (60% nyere form + 40% Poisson paa saesonsnit) og konkret forklaring paa, hvorfor oddset er sat for hoejt.
- historik/forslag_skyggelog.py: Komplet skyggelog med separat spiller- og retningsmatch (over/under) paa player_* og totals, sikker JSONL-laesning og auto-afgoerelse af bekraeftede kampe.
- udvidelser/skyggelog_statistik.py: Viser "X af Y forslag gaaet hjem" (1 enhed pr. spil), netto-enheder og ROI for alle forslag, spillede og ikke spillet samt fordeling pr. markedskategori.
- udvidelser/mobil_app.py: Viser vis_skyggelog_statistik() aabent for alle paa Fane 5 (bag VIS_SKYGGELOG_STATISTIK = True), mens delings- og admin-knapper stadig kraever ?admin=1.
- historik/koer_daglig_skyggelog.py + .github/workflows/skyggelog_auto.yml: Automatisk koersel kl. 07:15, 15:15 og 22:15 UTC via ODDS_API_KEY (odds + scores med daysFrom=3 paa 7 fodboldligaer) og commit af historik/skyggelog_forslag.jsonl tilbage til GitHub uden Supabase og uden inaktivitetspause.
- Strategi laast: byg logik i Python fra tlf., hurtig PWA-forside paa PC senere.

## Prioriteret roadmap

1. Live-test paa fodbold via skyggelog og statistikvisning (NAESTE)
   - Evaluer de foerste loggede forslag og hitrate/ROI paa alle forslag vs. spillede vs. ikke spillet, efterhaanden som kampene afgoeres.
2. Flere sportsgrene (afventer resultat af fodbold-test)
   - Udvidelse via periode-adapter i odds_motor/ og historik/ uden aendringer i laaste kernefiler.
3. Hurtig PWA-forside paa PC (senere spor)
   - Tynd frontend oven paa de isolerede Python-moduler.

## Oprydning og kontrol

- Aabnet vis_skyggelog_statistik() for alle brugere paa Fane 5, mens RAM-cache og delingsblok forbliver bag ?admin=1.
- Verificer at alle URL'er bygges med _P = chr(46), og at ingen emojis staar uden for strenge.
