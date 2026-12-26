# Odds Robot Pro - Onskeliste og Roadmap

Opdateret: 26-12-2026 kl. 11:59 (dansk tid)
Repo: Rubenodds/odds-robot-pro
Live: a4fvsw9j8o.streamlit.app
Status: Aktivt repo inkl. bookmaker_filter.py, samlet_forslag_pipeline.py, halvleg_h2h_visning.py, kupon_kort.py, bruger_adskillelse.py, historik/forslag_skyggelog.py, historik/koer_daglig_skyggelog.py og .github/workflows/skyggelog_auto.yml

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
- udvidelser/samlet_forslag_pipeline.py: Samler markedsspredning, reel spillerform (60% nyere form + 40% Poisson paa saesonsnit) og konkret forklaring paa, hvorfor oddset er sat for hoejt.
- historik/forslag_skyggelog.py: Komplet skyggelog med separat spiller- og retningsmatch (over/under) paa player_* og totals, bevarer al historik i JSONL og auto-afgoer bekraeftede kampe.
- historik/koer_daglig_skyggelog.py + .github/workflows/skyggelog_auto.yml: Automatisk koersel kl. 07:15, 15:15 og 22:15 UTC der henter odds/resultater og committer historik/skyggelog_forslag.jsonl tilbage til GitHub uden Supabase og uden inaktivitetspause.
- Strategi laast: byg logik i Python fra tlf., hurtig PWA-forside paa PC senere.

## Prioriteret roadmap

1. Flere sportsgrene (NAESTE)
   - Udvidelse via periode-adapter i odds_motor/ og historik/ uden aendringer i laaste kernefiler.
2. Hurtig PWA-forside paa PC (senere spor)
   - Tynd frontend oven paa de isolerede Python-moduler.

## Oprydning og kontrol

- Ret import i udvidelser/samlet_forslag_pipeline.py til udvidelser.bookmaker_filter, saa den matcher filnavnet udvidelser/bookmaker_filter.py.
- Flyttet udvidelser/bruger_adskillelse.py til Leveret og aktivt efter tjek af udvidelser/.
- Verificer at alle URL'er bygges med _P = chr(46), og at ingen emojis staar uden for strenge.
