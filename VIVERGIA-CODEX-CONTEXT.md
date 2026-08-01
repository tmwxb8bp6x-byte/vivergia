# VIVERGIA - Contesto operativo per Codex

Ultimo aggiornamento: 2026-08-01 23:05 CEST.

Questo file riassume il contesto letto da Codex per lavorare su Vivergia senza
reinventare regole, modello o vincoli. Non sostituisce i documenti sorgente: in
caso di conflitto prevalgono `VIVERGIA-REGOLE.md` e i file specifici di progetto.

## Fonti verificate

Cartella principale letta:
- `/Users/lorisflorio/Documents/Vivergia`

Documenti locali letti:
- `VIVERGIA-REGOLE.md`
- `VIVERGIA-ABBONAMENTO-FORMULA-E-BENCHMARK.md`
- `VIVERGIA-CATALOGO-FUNZIONALITA-DIFFERENZIANTI.md`
- `VIVERGIA-INDOGANA-ARCHITETTURA.md`
- `VIVERGIA-DEMO-DOMANDE-INDOGANA-INSUN.md`
- `VIVERGIA-VENDERE-NON-PROFESSIONISTI.md`
- `Email-Avvocato-Rognoni.txt`
- `Email-Studio-Dogane-Domande-Tecniche-API.txt`
- `Email-Ingegnere-Ulivi-Collaborazione.txt`
- `Email-Periti-Firmatari-Prova-Agosto.txt`
- `Vivergia-Brief-Legale-Rognoni.pdf`
- `Vivergia-Domande-Demo-inDogana-Insun.pdf`
- `dichiarazione_annuale.pdf`
- `dichiarazione_semestrale.pdf`
- prototipo `/Users/lorisflorio/Documents/Vivergia/motore-dogane`
- fonti Reonic/optiFlow in
  `fonti-reonic-optiflow-claude/fonti-reonic-optiflow`
- `VIVERGIA-GESTIONALE-SPEC-REONIC-OPTIFLOW.md`
- `VIVERGIA-RUNBOOK-DOGANE-STATO.md`
- `backend/riferimenti-adm/manifest.json`
- `backend/schema/README.md`

Google Drive controllato:
- UI Chrome aperta su `https://drive.google.com/drive/search?q=Vivergia`
- account visibile: `info@tecnicisubito.it`
- risultato: nessun file o cartella corrisponde a `Vivergia`
- Drive sincronizzato locale: `/Users/lorisflorio/Library/CloudStorage/GoogleDrive-blusrl76@gmail.com/Il mio Drive`
- risultato nel Drive sincronizzato: nessuna cartella `Vivergia`; presenti soprattutto `Tecnici Subito`, `BLU_HOST_SOS24`, `FISCAL_AI/iuvano`

## Regole ferme

Vivergia e' una societa software / marketplace. Non e' una societa di
ingegneria, non e' uno studio tecnico, non e' iscritta all'albo e non deve
emettere parcelle professionali.

Non applicare percentuali. Non trattenere denaro sulla pratica, sulla parcella
del professionista o sulla firma. I ricavi ammessi nei documenti sono
servizio/software, canoni, fee fisse, visibilita, strumenti e lavoro
amministrativo.

Quando serve un professionista iscritto all'albo, il professionista deve essere
autore dall'inizio, con potere reale di modifica, validazione a step, firma
digitale propria e RC attiva. Vivergia puo essere strumento/software, non autore
occulto della pratica.

Le pratiche amministrative non riservate ad albo, in particolare Dogane /
officina elettrica e adempimenti simili, sono il beachhead. Qui Vivergia prepara
su delega e puo farsi pagare il servizio. Il cliente resta dichiarante: rivede,
conferma, adotta e invia, oppure Vivergia trasmette su delega se il canale S2S
viene validato legalmente e tecnicamente.

Ogni listino vecchio "a pratica / a firma" vale solo per Regime B
amministrativo. Per Regime A professionale non va usato come ricavo di
Vivergia.

## Modello prodotto

Posizionamento: piattaforma digitale per transizione energetica che parte dal
problema Dogane/FV e si estende verso pratiche FV, professionisti firmatari,
fornitori, partner finanziari e area clienti.

Promessa operativa: l'installatore vende e installa; Vivergia toglie lavoro
operativo, pratiche, gestione dati, scadenze e coordinamento.

Terminologia prodotto fissata da Loris il 2026-07-31: scrivere sempre `AI`, non
`EI` o `EAI`.

Ambito operativo chiarito da Loris il 2026-07-31:
- Per le nuove pratiche da chiedere all'ingegnere, usare come perimetro
  operativo `10-200 kW`.
- I casi gia' ricevuti da circa 6-7 kW restano utili come fixture storiche e
  tecniche, ma non sono il target principale delle prossime richieste.
- La priorita' Vivergia si decide sulla complessita' della pratica, non solo
  sulla potenza. La soglia 6 kW non va usata come gate.
- Il target forte sono pratiche non banali: uffici, capannoni, aziende e casi
  con complessita' documentale, tecnica, amministrativa o di coordinamento.
- Il responsabile tecnico puo' gestire da solo le pratiche semplici; Vivergia
  serve dove ci sono documenti, controlli, API/connettori, scadenze, errori e
  passaggi tra soggetti diversi.
- Classi operative da modellare nel portale: 10-20 kW, 20-100 kW, 100-200 kW,
  piu' livelli di complessita' pratica: semplice, media, complessa, bloccata.
- Dogane entra solo quando scatta l'obbligo; non va confusa con tutte le
  pratiche FV.
- Dove serve firma o responsabilita' professionale, la pratica e' gestita dal
  professionista. Vivergia non firma nulla.
- Vivergia automatizza intake, dati, controlli, fascicolo, collegamenti API,
  task e audit; il professionista esegue/gestisce/firma nei punti riservati.

Beachhead: Dogane/officina elettrica per impianti FV oltre soglia, con
dichiarazioni annuali e semestrali, generazione PDF/XML, area cliente e
scadenziario. Questo e' il primo motore di cassa per i primi mesi.

Fossato dichiarato:
- compilare e inviare, non solo organizzare checklist
- pratiche oltre i limiti dei competitor
- Dogane integrate come rendita ricorrente
- rete firmatari corretta legalmente
- marketplace multi-lato con installatori, firmatari, fornitori e finanza
- AI end-to-end con conferma umana e audit

## Gestionale installatori

Aggiornamento 2026-08-01: il prototipo
`vivergia-gestionale-installatori.html` e' stato esteso per includere i punti
positivi di Reonic e optiFlow.

Da Reonic sono stati incorporati come disegno funzionale: AI coach, voice/chat,
progettazione da satellite/ortofoto/drone, modello tetto, layout moduli,
stringhe/inverter, simulazioni e preventivi a piu' varianti con opportunita'
automatiche.

Da optiFlow sono stati incorporati: PWA/offline, workflow a 7 fasi, campi
obbligatori/custom, pratiche dedicate, checklist di avanzamento, SAL,
calendario/squadre, conversazioni, documenti/rapportini, assistenze, ruoli,
permessi, audit trail, API/webhook e adapter verso inDogana/inSun.

La copia apribile dall'utente e':
`/Users/lorisflorio/Downloads/Vivergia_Gestionale_Installatori.html`.

Concorrenza sintetizzata dai documenti:
- optiFlow: gestionale/workflow, non produce e non invia pratiche
- Reonic: CRM/preventivazione/AI, pratiche native limitate; sopra il piccolo residenziale ricorre a studio esterno
- software di disegno: producono elaborati ma non depositano
- studi pratiche: servizio manuale
- portali DSO/GSE/Dogane: manuali o senza API pubblica diretta

## Monetizzazione corrente

Decisione piu recente nei documenti: pagare il lavoro e l'accesso ricorrente,
mai percentuali.

Installatori:
- gestionale/visibilita base come amo di acquisizione
- pagano pratiche e lavoro amministrativo quando il software lavora per loro
- Dogane e amministrative generano cassa da subito

Professionisti, periti, finanziari, fornitori:
- non vendere il singolo contatto come ricavo principale se e' aggirabile
- logica preferita nei documenti piu recenti: canone ricorrente per accesso al
  flusso di clienti / visibilita / canale
- la prestazione professionale resta fatturata dal professionista al cliente con
  propria P.IVA

Noleggio operativo / finanza:
- non prendere percentuali sul finanziato
- evitare OAM nella fase iniziale
- monetizzare con canoni/fee fisse o accesso al flusso, da confermare con
  legale

Prezzi citati nei documenti sono da trattare come modello interno, non come
listino definitivo pubblico senza conferma di Loris.

## Stato tecnico

Esiste un prototipo funzionante in:
- `/Users/lorisflorio/Documents/Vivergia/motore-dogane`

File principali:
- `modello.py`: dataclass per titolare, impianto, contatori, energia mensile,
  regime fiscale e validazioni minime
- `calcolo.py`: autoconsumo, regime fiscale, accisa, diritto licenza e quadri
  coerenti per FV esente o assoggettato
- `genera.py`: generazione XML annuale ADM, semestrale provvisorio e PDF leggibile
- `main.py`: demo su impianto 45 kW

Stato reale:
- pipeline dati -> calcolo -> PDF + XML esiste
- mini-app Dogane locale creata il 2026-08-01 in `backend/`: FastAPI, SQLite,
  storage locale, audit trail, stati dichiarazione, login token Bearer,
  intake Dogane pubblico, CRUD titolari/impianti/contatori, upload ricevuta,
  adapter inDogana manuale SPID + stub S2S, area cliente HTML collegata alle
  API.
- credenziali locali iniziali:
  `operatore@vivergia.local` / `demo-operatore`;
  `cliente.demo@vivergia.local` / `demo-cliente`.
- ambiente locale allineato al runbook: `.venv` Python 3.11.15, dipendenze
  Python in `backend/requirements.txt`, librerie native Homebrew
  `pango/glib/cairo` per WeasyPrint.
- test eseguiti il 2026-08-01:
  `.venv/bin/python motore-dogane/test_calcolo.py` -> 12 passed;
  `.venv/bin/python -m pytest -q tests` -> 52 passed;
  fuzzer `10000/10000` ok, 0 falliti;
  property `10000/10000` ok, 0 falliti;
  stress `100000/100000` ok in 208.839 s, 0 falliti, 4 blocchi attesi;
  stress `1000000/1000000` ok in 2431.797 s, 0 falliti, 4 blocchi attesi,
  `anchors_loaded=8`.
- porta dev fissata: `8765`; server locale su
  `http://127.0.0.1:8765/area-clienti.html`;
  documentazione API su `http://127.0.0.1:8765/docs`.
- dichiarazione annuale e semestrale demo sono state generate
- aliquota accisa, diritto licenza ed esenzione autoconsumo sono placeholder o
  da confermare
- Fase 1 ADM completata: riferimenti pubblici scaricati in cache ignorata,
  ultimo XSD pubblico trovato copiato in
  `backend/schema/EnergiaElettrica_2021.xsd`, validatore aggiunto in
  `backend/validators/adm_xml.py` con costante `XSD_CORRENTE`.
- Lo schema pubblico trovato arriva dal pacchetto ADM 2024 e contiene
  `EnergiaElettrica_2021.xsd`; non va spacciato come schema definitivo 2026.
- Fase 2 completata: SQLAlchemy confermato, seed idempotente con 6 fixture
  sotto soglia e 1 caso sintetico annuale >20 kW. Le righe DB sono testate
  nella conversione verso gli oggetti dominio del motore.
- Seed sotto soglia: Dossena 7.44 kW, Nata/Natalino 6.34 kW, Vercelli 6.56 kW,
  Zoagli/Cammarata 7.04 kW, Teatro 6.0 kW provvisorio, Scali 6.3 kW.
- Seed accise: `SINTETICO - Officina assoggettata 45 kW annuale`, anno
  d'imposta `2025`, periodo `ANNO`, potenza `45.0 kW`, codice fittizio
  `TOE45000C`, regressione annuale
  `187.88` accisa e `211.12` saldo.
- Seed FV esente: `FV ESENTE - Officina rinnovabile 45 kW annuale`, periodo
  `ANNO`, anno d'imposta `2025`, potenza `45.0 kW`, codice fittizio
  `TOE45001D`, accisa `0`.
- Fase 3 completata: l'XML annuale >20 kW usa root ADM `EnergiaElettrica`;
  per FV esente produce `Dich`, `Anno`, `A`, `G`, mentre il percorso
  assoggettato produce `Dich`, `Anno`, `A`, `G`, `M`, `P`, `Q`. L'annuale
  valida contro `EnergiaElettrica_2021.xsd`.
- `bozza-vivergia-0.2` e' ritirato per l'annuale.
- Sotto soglia `<=20 kW`: classificazione `sotto_soglia_non_dovuta`, PDF si',
  XML accise no.
- Semestrale 2026: XML provvisorio etichettato su modello officine
  `semestrale_2026_*`, non validato contro XSD 2021/2026; regressione
  assoggettata `94.50` accisa e `44.50` saldo; FV esente semestrale genera
  quadri mensili `A/G`, autoconsumo per differenza e accisa `0`.
- Fase 4 completata: macchina a stati in `backend/state_machine.py`, audit
  `stato_prima/stato_dopo`, percorso
  `BOZZA -> CALCOLATA -> IN_REVISIONE_CLIENTE -> CONFERMATA -> INVIATA -> RICEVUTA_OK`
  coperto da test, guardie contro salti di stato, ricalcoli/modifiche dopo
  revisione e invio SPID segnabile solo dal cliente.
- Correzione fiscale ADM completata da `VIVERGIA-PARAMETRI-FISCALI-REALI-ADM.md`:
  regimi `rinnovabili_uso_esente` e `assoggettato`; FV >20 kW default esente,
  accisa `0`, diritto licenza non inserito come dovuto, XML annuale con soli
  quadri `A/G`; assoggettato mantenuto con regressione `187.88/211.12`.
- Seed aggiornati: `SINTETICO - Officina assoggettata 45 kW annuale`
  (`TOE45000C`) e `FV ESENTE - Officina rinnovabile 45 kW annuale`
  (`TOE45001D`).
- XML FV esente di esempio generato e validato:
  `storage/esempi/fv-esente-45kw-annuale-adm-2021.xml`.
- invio SPID manuale implementato come conferma + caricamento ricevuta; invio
  S2S reale non implementato: resta da definire con inDogana/doganalista.
- Fase 5 completata: `area-clienti.html` e' agganciata all'API reale, usa ruoli
  `operatore`/`cliente`, presenta adempimento obbligatorio e scadenza, consente
  operatore prepara -> cliente conferma -> cliente carica ricevuta SPID/PUDM ->
  cliente registra esito ADM. UI smoke: percorso fino a conferma completato in
  Chrome; file upload visuale bloccato dal permesso Chrome extension "Allow
  access to file URLs", quindi ricevuta/esito verificati via API e stato finale
  `RICEVUTA_OK` verificato di nuovo in UI.
- Fase 6 completata: `backend/adapters/indogana.py` espone
  `InDoganaAdapter`, `InvioManualeSPID` e `AdmWebServiceS2S`; il manuale
  genera ZIP PDF/XML/istruzioni e non trasmette; `s2s` resta stub protetto
  `NotImplementedError`; endpoint `/dichiarazioni/{id}/pacchetto-spid` e
  UI cliente scaricano il pacchetto.
- Scadenzario 2026 corretto: scadenze e regola regime centralizzate in
  `motore-dogane/parametri_fiscali.py`; annuale solo fino al 2025, dal 2026
  solo `SEM1`/`SEM2`. `GET /clienti/{id}/scadenzario` e dashboard cliente
  espongono prossima scadenza + lista senza annuali 2026+.
- Ingestione casi officina reali preparata: `backend/officina_fixtures.py`
  definisce fixture multi-fascia `20-50`, `50-100`, `100-200`, `200-500 kW`
  con BT/MT, cabina/trasformatore, accumulo, POD, riferimento quadri/unifilare,
  placeholder `DA COMPLETARE` per letture reali e anagrafica accise. Il motore
  usa letture sintetiche coerenti con produzione annua finche' non arrivano i
  reali da Claude/ingegnere.
- Generatore + stress test preparato in `backend/stress_cases.py`: seed
  deterministico, potenze 5-600 kWp, fasce sotto soglia/20-50/50-100/100-200/
  200-500/>500, BT/MT, mono/trifase, cabina/trasformatore, accumulo, quota
  assoggettati, periodi `ANNO`/`SEM1`/`SEM2`, casi limite intenzionali
  `BLOCCATA`. Le ancore reali Claude si agganciano da
  `backend/fixtures/officina_ancore_reali.json`, ignorato da git; al run attuale
  `anchors_loaded=0` perche' non sono ancora state consegnate.
- Staging/demo predisposto: `Dockerfile`, `.dockerignore`, `render.yaml`,
  `.env.staging.example`; `VIVERGIA_SEED_MODE=demo` esclude le fixture reali/
  derivate da PDF e carica solo dati sintetici. Deploy esterno bloccato finche'
  non esistono repo GitHub privato + credenziali Render/Railway.

Materiali consolidati aggiunti il 2026-07-31:
- `INTEGRAZIONE-DOGANA-INSUN-VIVERGIA.md`: brief tecnico unico per collegare
  Dogana/inDogana e inSun a Vivergia con adapter sostituibili, stati pratica,
  dati mancanti e proof-of-concept.
- `schemi-tecnici-ingegnere/INVENTARIO-SCHEMI-TECNICI-INSUN.md`: inventario
  degli 11 PDF validi del caso Segrate generati da inSun.
- `fonti-reonic-optiflow-claude/INVENTARIO-REONIC-OPTIFLOW-CLAUDE.md`:
  inventario del codice demo, fonti Reonic/optiFlow e artifact Claude.
- `fonti-reonic-optiflow-claude/`: copia organizzata dei prototipi HTML, fonti
  Reonic/optiFlow e artifact Claude.
- `schemi-tecnici-ingegnere/demo-projects-inSun-full-output-docs/`: output PDF
  tecnici inSun del caso Segrate. La cartella `__MACOSX` contiene solo metadati
  Apple e va ignorata.
- `schemi-tecnici-ingegnere/pdf-da-whatsapp-reali/`: copia stabile dei pacchetti
  Dossena, Nata/Natalino, Vercelli, Zoagli, Teatro e Scali recuperati dai
  Download dopo i placeholder WhatsApp.
- Schede dataset create per i pacchetti recuperati: `README-DOSSENA.md`,
  `README-NATA.md`, `README-VERCELLI.md`, `README-ZOAGLI.md`,
  `README-TEATRO.md`, `README-SCALI.md`.
- `STATO-OPERATIVO-VIVERGIA.md`: checkpoint breve per ripartire quando arrivano
  le nuove pratiche dall'ingegnere.
- `vivergia-gestionale-installatori.html`: bozza grafica del gestionale
  installatori AI-first, ripulita come home loggata di lavoro quotidiano:
  priorita', pratiche, dettaglio pratica, documenti mancanti, AI vocale,
  sopralluogo offline, foto/allegati, misure, drone/link video e assistente AI
  laterale. La prova API resta sintetica nei controlli, non dominante.
- `vivergia-gestionale-installatori-lab-api.html`: versione precedente piu'
  densa, conservata come laboratorio demo/API e prova del 9.
- `/Users/lorisflorio/Downloads/Vivergia_Gestionale_Installatori.html`: copia
  apribile direttamente dal Finder.

Stato richiesta nuove pratiche:
- Email inviata da Loris all'ingegnere il 2026-07-31.
- Attesa stimata: un paio di giorni.
- Non chiedere altri casi piccoli 6-7 kW: sono gia' presenti come fixture.
- Prossimi file attesi: pratiche mancanti nel perimetro `10-200 kW`, inclusi
  casi puliti, casi con accumulo, casi Dogane/inDogana, casi sporchi e almeno un
  end-to-end chiuso.

## Esito controllo Dogana / inDogana

Il motore Dogane locale esiste e la logica e' divisa correttamente in modello,
calcolo e generazione. Stato verificato:
- `dichiarazione_esempio.xml` presente e leggibile.
- l'ambiente `.venv` contiene WeasyPrint e le dipendenze native macOS sono
  installate.
- l'annuale >20 kW genera PDF e XML ADM validato contro
  `EnergiaElettrica_2021.xsd`.
- il semestrale 2026 resta provvisorio finche' non arriva lo schema dedicato.

Dal transcript inDogana del 2026-07-28 emerge che:
- inDogana puo ricevere basi dati strutturate;
- esistono web service dedicati, SOAP/WSDL;
- l'automazione e' forte sull'import dati e sulla predisposizione della
  dichiarazione;
- resta probabile un controllo operatore prima dell'invio;
- la firma digitale qualificata e' un nodo tecnico/economico;
- non risulta ammessa la rivendita del software a terzi, mentre va chiarito il
  modello centro servizi/conto terzi;
- i volumi dichiarati 200-560/mese sono considerati gestibili e richiedono
  automazione.

Ipotesi prudente Dogana: costruire Vivergia come preparazione dati, PDF/XML,
fascicolo, area cliente e audit; invio S2S solo dopo conferma scritta su API,
delega, certificati, firma, ricevute e responsabilita.

Aggiornamento Loris 2026-07-31: trattare inDogana come integrazione via API
iperautomatizzata. Loris riferisce che il responsabile ha confermato collegamento
API e forte automazione; inDogana e' attiva dal 2001. Restano da raccogliere
endpoint, formato dati, credenziali/sandbox, deleghe, ricevute, errori e limiti
operativi, ma il prodotto deve nascere API-first verso inDogana.

## Esito controllo inSun

Pacchetto tecnico valido trovato:
- `schemi-tecnici-ingegnere/demo-projects-inSun-full-output-docs`
- sorgente ZIP: `/Users/lorisflorio/Downloads/demo-projects-inSun-full-output-docs.zip`

Contiene 11 PDF validi:
- 8 tavole grafiche/layout/unifilari senza testo estraibile;
- `simulazione 2.pdf`, `Bom 3.pdf`, `distinta strutture 3.pdf` con testo
  estraibile.

Caso Segrate estratto:
- 119.11 kWp DC, 110.00 kW AC;
- 277 moduli Jinko Solar `JKM430N-54HL4-V`;
- inverter ZCS Azzurro `3PH 110KTL-LV`;
- produzione annua stimata 136.237 MWh;
- output: layout, elettrici, statici, unifilare, simulazione, BOM e distinta
  strutture.

Ipotesi prudente inSun: usare questi output come fixture di test e fascicolo
per professionista; costruire Vivergia API-first ma prevedere connettore/RPA se
inSun non espone endpoint sufficiente.

Aggiornamento Loris 2026-07-31: i progetti e le attivita' tecniche sono eseguiti
in inSun da professionisti, ma orchestrati e presentati con scritta Vivergia. Se
inSun non espone API adeguata, va previsto un programma/connettore/RPA dedicato
che si colleghi a inSun e importi gli output nel fascicolo Vivergia.

## Esito controllo WhatsApp

I sei percorsi WhatsApp ricevuti risultano `Apple binary property list`, non PDF
reali. Sono stati recuperati i nomi originari e poi i PDF/documenti reali dai
Download in:

- `schemi-tecnici-ingegnere/pdf-da-whatsapp-reali`

Mapping dei placeholder recuperati:

- `All_Prog_FV_Dossena_1.pdf` - successivamente recuperato come PDF reale nel
  pacchetto Dossena, insieme a `All_Prog_FV_Dossena_2.pdf`,
  `All_Prog_FV_Dossena_3.pdf`, `All_Prog_FV_Dossena_4.pdf` e
  `Relazione_tecnica_FV_00_edited.pdf`.
- `DETTAGLIO_CABLAGGIO_STRINGHE_MODULI-Layout1.pdf` - recuperato nel pacchetto
  Nata/Natalino.
- `progetto_vercelli_esempio_3/AUTOTEST.pdf` - recuperato nel pacchetto
  Vercelli.
- `Progetto_Zoagli_esempio_4/All_Prog_FV_Schema_unifilare_Zoagli_00.pdf` -
  recuperato nel pacchetto Zoagli.
- `CMUFDM22_schema_di_collegamento_ABB_evidenziato.pdf` - recuperato nel
  pacchetto Teatro.
- `Progetto_Scali_esempio_6/AUTOTEST.pdf` - recuperato nel pacchetto Scali.

Non restano placeholder WhatsApp da recuperare tra i sei file iniziali.

Cartelle acquisite:
- `schemi-tecnici-ingegnere/pdf-da-whatsapp-reali/progetto_Dossena_esempio_1`
- `schemi-tecnici-ingegnere/pdf-da-whatsapp-reali/progetto_Nata_Esempio_2`
- `schemi-tecnici-ingegnere/pdf-da-whatsapp-reali/progetto_vercelli_esempio_3`
- `schemi-tecnici-ingegnere/pdf-da-whatsapp-reali/Progetto_Zoagli_esempio_4`
- `schemi-tecnici-ingegnere/pdf-da-whatsapp-reali/Progetto_Teatro_esemipo_5`
- `schemi-tecnici-ingegnere/pdf-da-whatsapp-reali/Progetto_Scali_esempio_6`

Caso Dossena estratto:
- impianto FV 7.44 kWp / 7440 Wp;
- cliente/cantiere: Dossena Giovanna, Via Gameragna 45, Celle Ligure (SV);
- relazione tecnica del 16 luglio 2010, 33 pagine, testo estraibile;
- 4 allegati `All_Prog_FV_Dossena_1..4.pdf`, 8 pagine grafiche totali, testo
  estraibile 0;
- 26 moduli da 270 Wp e 6 moduli da 70 Wp;
- 1 inverter da 3300 Wp e 2 inverter da 3000 Wp;
- caso utile per fixture residenziale sotto soglia Dogane e per confronto tra
  relazione testuale e tavole grafiche.

Caso Nata/Natalino estratto:
- impianto FV 6.34 kWp / 6340 Wp;
- relazione tecnica 2014 e schema unifilare leggibili;
- 22 moduli Brandoni da 250 Wp + 12 moduli Beghelli da 70 Wp integrati su
  persiane;
- 5 inverter Beghelli e 5 sottocampi/stringhe;
- caso utile per fixture residenziale storico, multi-inverter e sotto soglia
  Dogane.

Caso Vercelli estratto:
- schema unifilare con POD IT001E10432648;
- 6560 Wp lato moduli, 16 moduli da 410 Wp;
- inverter indicato `SUN2000 6KTL-L1`;
- autotest con verifica automatica riuscita;
- DWG AutoCAD presente;
- regolamento presente ma richiede OCR/lettura manuale.

Caso Zoagli/Cammarata estratto:
- impianto `FV_Cammarata`, POD IT001E11302647;
- potenza di picco 7.04 kW, inverter 6 kW, rete BT 400 Vac trifase;
- due stringhe da 3520 Wp, 16 moduli da 440 Wp;
- accumulo SAJ indicato nello schema e capacita' nominale 10.24 kWh nel modello
  unico;
- include modello unico, connessione/GSE, dichiarazione M2/non accise e foto
  `Autotest OK`.

Caso Teatro estratto:
- fascicolo Teatro Stabile di Genova, Piazza Borgo Pila 42, Genova;
- planimetria e schema unifilare quasi interamente grafici;
- allegato ABB CM-UFD.M22 per quadro di interfaccia CEI 0-21;
- potenza, POD, moduli e inverter richiedono OCR/lettura CAD.

Caso Scali estratto:
- POD IT001E43562687, CENSIMP IM_2730122;
- regolamento 2025: impianto FV 6 kW, accumulo Huawei LUNA2000 5 kW / 10 kWh,
  inverter Huawei SUN2000-6KTL-L1;
- schema immagine: 6300 Wp lato moduli, moduli V-TAC, inverter `SUN-6K`,
  accumulo 2 x 5 kWh;
- autotest con verifica automatica riuscita;
- divergenza reale da usare come fixture: schema e regolamento/autotest non
  concordano su marca/modello inverter e accumulo.

## Prototipi front-end locali

HTML locali rilevati:
- `area-clienti.html`: area cliente Dogane con archivio dichiarazioni e flusso
  conferma/invio simulato
- `beachhead-dogane.html`: wizard Dogane
- `gestionale.html`: gestionale FV ispirato a optiFlow/Reonic con AI
- `gestionale-ai.html`: demo zero-typing/AI
- `portale-fv.html`: pratica FV A-Z + ecosistema
- `catalogo-funzionalita.html`: catalogo 100 funzioni
- `modello-lavoro.html`: due logiche, installatori vs professionisti
- `contatto-trattativa.html`: gestione contatto/trattativa e anti-aggiramento

Usare questi file come materiale di contesto o prototipo, non come fonte legale
definitiva.

## Domande aperte critiche

Legale:
- mandato/delega per Dogane
- responsabilita cliente dichiarante vs responsabilita civile Vivergia
- condizioni d'uso e conferma cliente
- confine software/professione/timbrificio/art. 348 c.p.
- compenso professionista e fatturazione diretta
- marketplace, mediazione, OAM, energia/ARERA, DSA, privacy/GDPR
- eventuale separazione societaria o STP

inDogana:
- API REST/SOAP/SDK o solo interfaccia
- flusso server-to-server
- sandbox e documentazione
- input XML ADM o formato proprietario
- autenticazione, firma XAdES, certificati, deleghe
- ricevute via webhook/callback o polling
- copertura annuale, semestrale 2026, licenza officina
- prezzo per 150-200 codici ditta

Insun:
- generazione via API o connettore/RPA senza lavoro manuale ripetitivo
- modulo disegni separabile
- output PDF/DWG depositabile
- BT/MT, CEI 0-21/0-16, accumulo, PdC, colonnine
- prezzo a volume, white-label, vincoli/esclusive

## Dati mancanti

Non risultano letti o confermati:
- schema tecnico ADM successivo al 2024 tramite Area Riservata/Toolbox
- XSD semestrale 2026 da Area Riservata ADM o da inDogana
- diritto licenza, mapping codici/quadri e dettagli operativi del semestrale
  2026
- parere scritto dell'Avv. Rognoni
- risposte tecniche definitive di inDogana
- risposte tecniche definitive di Insun
- specifiche endpoint/API inDogana e modalita' di autenticazione/sandbox
- specifiche API inSun o requisiti per connettore/RPA se API diretta manca
- OCR/lettura CAD delle tavole grafiche senza testo estraibile nei pacchetti
  Vivergia acquisiti
- fonte master da confermare per casi con divergenze, in particolare Scali
- pratiche reali dei periti per i 5 cancelli di validazione
- modello contrattuale definitivo per installatori, clienti, professionisti,
  fornitori e finanza
- listino pubblico definitivo approvato da Loris
- cartella Vivergia su Google Drive: non trovata nell'account Chrome e non
  presente nel Drive sincronizzato locale controllato

## Ipotesi prudente provvisoria

Fino a nuove conferme:
- lavorare prima sul modulo Dogane come MVP
- trattare calcoli fiscali come parametrici e non definitivi
- non promettere invio automatico reale finche inDogana/API/delega non sono
  confermate
- non posizionare Vivergia come studio tecnico o societa di ingegneria
- costruire ogni flusso professionale con autore professionista, audit trail,
  potere di modifica, validazioni e firma propria
- presentare prezzi e ricavi come ipotesi/modello interno se non approvati
  esplicitamente da Loris

## Come deve comportarsi Codex su Vivergia

Quando produce codice:
- leggere prima questo file, `VIVERGIA-REGOLE.md` e il file specifico del modulo
- mantenere codice modulare, testabile e con dati fiscali parametrici
- separare calcolo, generazione artefatti, area cliente, audit trail e invio
- non hardcodare aliquote o norme non confermate come definitive

Quando produce dashboard o modelli:
- includere input modificabili, scenari conservativo/base/upside, stress test,
  break-even, spese, fee, utile netto e dati mancanti

Quando produce landing, pitch o PDF investor:
- tono premium ma sobrio
- niente promesse di rendimento garantito
- distinguere ricavi lordi, NOI/utile netto e cassa
- usare scarcity controllata, proof of funds, unit allocation e phase pricing
  solo quando applicabili e confermati

Quando produce materiali legali/commerciali:
- rispettare le 7 regole ferme
- dichiarare le ipotesi
- non sostituirsi al legale
- segnalare sempre i punti da confermare con Rognoni, doganalista, inDogana o
  Insun.
