# Vivergia Dogane - mini-app reale

Slice operativo: intake dati -> calcolo motore Dogane -> PDF/XML -> area cliente
-> conferma -> invio manuale SPID/PUDM -> ricevuta -> audit.

## Stato

Funzionante in locale:

- Backend FastAPI.
- SQLite dev.
- Storage locale in `storage/`.
- Motore esistente riusato da `motore-dogane/`.
- Login reale con token Bearer e password hash Argon2.
- Header di sviluppo `X-User-*` disabilitati di default; usarli solo con
  `ALLOW_DEV_AUTH_HEADERS=true`.
- Intake Dogane pubblico: crea cliente, titolare, impianto, dichiarazione,
  letture aggregate, PDF/XML e sessione cliente.
- CRUD completo per titolari, impianti e contatori.
- Parametri fiscali unici in `motore-dogane/parametri_fiscali.py`.
- Stati dichiarazione: `BOZZA`, `CALCOLATA`, `IN_REVISIONE_CLIENTE`,
  `CONFERMATA`, `INVIATA`, `RICEVUTA_OK`, `RICEVUTA_SCARTO`, `BLOCCATA`,
  `ANNULLATA`.
- Audit trail su calcolo, invio al cliente, conferma, invio e ricevuta.
- Adapter inDogana sostituibile:
  - default: `spid_cliente`/`manuale`, nessuna trasmissione automatica;
  - `InvioManualeSPID`: produce ZIP con PDF, XML e istruzioni PUDM/SPID;
  - `AdmS2SAdapter`: cablaggio HTTP(S) verso l'ambiente Web Service ADM prova,
    XSD `EnergiaElettrica_2021.xsd`, certificato client/credenziali da env e
    transport mock; resta `pronto-per-credenziali` e disattivato di default.
    Path WSDL/servizio, firma XAdES-BES, delega e tracciato ricevute restano
    requisiti espliciti da documentazione ADM riservata.
- Riferimenti ADM Fase 1:
  - cache locale ignorata in `backend/riferimenti-adm/`;
  - XSD pubblico copiato in `backend/schema/`;
  - validatore `backend/validators/adm_xml.py` basato su `xmlschema`.
- Fase 2 DB/seed:
  - SQLAlchemy confermato;
  - porta dev fissata a `127.0.0.1:8765`;
  - seed idempotente con 6 fixture sotto soglia e 1 caso sintetico annuale
    >20 kW.
- Fase 3 XML:
  - annuale >20 kW generato come root ADM `EnergiaElettrica`;
  - validazione annuale contro `XSD_CORRENTE`;
  - sotto soglia classificato `sotto_soglia_non_dovuta`, senza XML accise;
  - semestrale 2026 provvisorio e non validato contro XSD 2021.
- Fase 4 stati/audit:
  - macchina a stati centralizzata in `backend/state_machine.py`;
  - ogni cambio stato passa da `state_change()` e scrive `stato_prima` /
    `stato_dopo`;
  - modifiche, letture e ricalcolo sono bloccati dopo l'invio al cliente;
  - sul canale `spid_cliente` solo il cliente puo' segnare l'invio/caricare la
    ricevuta partendo da `CONFERMATA`.
- Correzione fiscale ADM:
  - impianto e dichiarazione hanno `regime_fiscale`;
  - regimi ammessi: `rinnovabili_uso_esente`, `assoggettato`;
  - default `tipo=FV` e potenza `>20 kW`: `rinnovabili_uso_esente`;
  - FV esente: accisa `0`, diritto licenza non inserito come dovuto, XML
    annuale con soli quadri `A/G`;
  - assoggettato: percorso mantenuto con regressione numerica invariata.

## Regola legale

Vivergia prepara su delega. Il cliente resta il dichiarante, rivede, conferma e
invia con il proprio SPID/PUDM. Vivergia non firma nulla e non gestisce lo SPID
del cliente.

## Setup

```bash
cd /Users/lorisflorio/Documents/Vivergia
/opt/homebrew/bin/python3.11 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
```

Per PDF WeasyPrint su macOS sono presenti anche le librerie native Homebrew
`pango/glib/cairo`. Se il Mac e' nuovo, installarle con:

```bash
/opt/homebrew/bin/brew install pango
```

Apri:

- `http://127.0.0.1:8765/area-clienti.html`
- `http://127.0.0.1:8765/beachhead-dogane.html`
- `http://127.0.0.1:8765/docs`

Credenziali locali iniziali:

- Operatore: `operatore@vivergia.local` / `demo-operatore`
- Cliente: `cliente.demo@vivergia.local` / `demo-cliente`

## Test

```bash
cd /Users/lorisflorio/Documents/Vivergia
.venv/bin/python motore-dogane/test_calcolo.py
.venv/bin/python -m pytest -q tests
```

Copertura attuale:

- 12 test motore/calcolo.
- Auth obbligatoria sugli endpoint protetti.
- Login token Bearer.
- Intake Dogane end-to-end con PDF/XML scaricabili.
- Upload ricevuta PUDM/ADM con avanzamento a `INVIATA`.
- CRUD titolare operatore.
- Flusso completo SPID cliente:
  `BOZZA -> CALCOLATA -> IN_REVISIONE_CLIENTE -> CONFERMATA -> INVIATA -> RICEVUTA_OK`.
- Blocco dati incoerenti: `immessa > prodotta` non genera PDF/XML.
- Sotto soglia: impianto `<=20 kW` gestito senza accisa.
- Validatore ADM: carica `XSD_CORRENTE`, oggi
  `EnergiaElettrica_2021.xsd`, valida un XML minimo ADM e conferma che l'XML
  bozza Vivergia non e' ancora conforme ADM.
- Seed DB Fase 2: righe SQLAlchemy -> oggetti dominio del motore; 6 fixture
  sotto soglia senza accisa e 1 sintetico annuale >20 kW con accisa/diritto.
- Fase 3 XML: regressione annuale `187.88/187.88`, regressione semestrale
  `94.50/44.50`, XML annuale validato, sotto soglia senza XML.
- Fase 4 stati/audit: percorso SPID completo con audit ordinato, blocco
  `immessa > prodotta`, riapertura `BLOCCATA -> BOZZA`, guardie contro salti di
  stato e modifiche dopo revisione.
- Correzione fiscale: FV `45 kW` `rinnovabili_uso_esente` con accisa `0` e XML
  annuale `A/G`; assoggettato `45 kW` con regressione `187.88/187.88`.
- Fase 5 area cliente: contratto UI reale su `area-clienti.html`, messaggio
  prodotto centrato su adempimento obbligatorio/scadenza, accesso per ruolo,
  conferma cliente, upload ricevuta SPID/PUDM e registrazione esito ADM.
- Fase 6 adapter trasmissione: pacchetto SPID manuale testato, factory canale
  `CANALE_INVIO`, endpoint `/dichiarazioni/{id}/pacchetto-spid`, stub S2S
  protetto che non avanza lo stato.
- Semestrale 2026 buildabile: XML provvisorio su modello officine
  `semestrale_2026_*`, quadri mensili `A/G`, FV esente con accisa `0`, niente
  XSD 2026 forzato.
- Scadenzario: API e dashboard cliente espongono prossima scadenza e lista per
  titolare; annuale solo fino all'anno d'imposta 2025, dal 2026 solo
  `SEM1`/`SEM2`; `SEM1` `30/09`, `SEM2` `31/03` anno successivo.
- Fixture officine multi-fascia: `backend/officina_fixtures.py` copre
  `20-50`, `50-100`, `100-200`, `200-500 kW`, BT/MT, cabina/trasformatore,
  accumulo e campi non pubblici `DA COMPLETARE`. Le letture sintetiche sono
  fallback temporaneo da produzione annua.
- Stress test larga scala: `backend/stress_cases.py` genera casi deterministici
  da 5 a 600 kWp con periodi `ANNO`/`SEM1`/`SEM2`, FV esente, quota
  assoggettati, casi limite, fuzzer avversariale e property runner. Il file
  reale delle ancore Claude e' `backend/fixtures/officina_ancore_reali.json` ed
  e' ignorato da git.
- Staging/demo: `VIVERGIA_SEED_MODE=demo` carica solo dati sintetici
  (caso assoggettato + officine FV demo), escludendo le fixture sotto soglia
  derivate dai PDF reali. Docker/Render config preparati.

Ultima verifica:

- `.venv/bin/python motore-dogane/test_calcolo.py` -> `12 passed`
- `.venv/bin/python -m pytest -q tests` -> `52 passed`
- `.venv/bin/python -m backend.stress_cases --mode fuzzer --cases 10000 --seed 20260801`
  -> `10000/10000` ok, `0` falliti
- `.venv/bin/python -m backend.stress_cases --mode property --cases 10000 --seed 20260801`
  -> `10000/10000` ok, `0` falliti
- `caffeinate -i .venv/bin/python -m backend.stress_cases --cases 1000000 --seed 20260801`
  -> `1000000/1000000` ok, `0` falliti, `4` blocchi attesi,
  `anchors_loaded=8`

## Modello dati

Tabelle principali:

- `utenti`: cliente/operatore, password hash e collegamento opzionale al
  titolare.
- `titolari`: intestatario/licenza officina, codice ditta ADM, sede e contatti.
- `impianti`: POD, potenza, ubicazione, regime tecnico, `regime_fiscale` e
  flag officina elettrica.
- `contatori`: M1/M2/generale o contatori tecnici collegati all'impianto.
- `dichiarazioni`: anno, periodo `ANNO|SEM1|SEM2`, `regime_fiscale`, stato,
  canale invio, snapshot calcolo e riferimenti PDF/XML/ricevuta.
- `letture_mese`: prodotta/immessa per mese; autoconsumo derivato dal motore.
- `validazioni_bloccanti`: dati mancanti o incoerenti.
- `audit_events`: log append-only delle azioni con effetto.
- `session_tokens`: token applicativi locali.

## Seed Fase 2

Creato in `backend/seed.py`, idempotente e senza cancellazioni.

Fixture sotto soglia:

- Dossena: 7.44 kW.
- Nata/Natalino: 6.34 kW.
- Vercelli: 6.56 kW.
- Zoagli/Cammarata: 7.04 kW.
- Teatro: 6.0 kW provvisorio, da confermare con OCR/CAD.
- Scali: 6.3 kW, con divergenza tecnica da conservare come fixture.

Caso accise sintetico assoggettato:

- `SINTETICO - Officina assoggettata 45 kW annuale`
- `anno_imposta=2025`
- `periodo=ANNO`
- `potenza_kw=45.0`
- `codice_ditta_adm=TOE45000C`
- `officina_elettrica=True`
- `regime_fiscale=assoggettato`

Caso FV esente:

- `FV ESENTE - Officina rinnovabile 45 kW annuale`
- `anno_imposta=2025`
- `periodo=ANNO`
- `potenza_kw=45.0`
- `codice_ditta_adm=TOE45001D`
- `officina_elettrica=True`
- `regime_fiscale=rinnovabili_uso_esente`

Casi officina FV multi-fascia:

- `20-50 kW`: demo scuola comunale BT, 32.4 kWp DC / 30 kW AC.
- `50-100 kW`: demo palestra pubblica BT, 86.4 kWp DC / 80 kW AC, accumulo.
- `100-200 kW`: demo magazzino multiutility MT, 162 kWp DC / 150 kW AC,
  cabina 250 kVA.
- `200-500 kW`: demo depuratore consortile MT, 378 kWp DC / 350 kW AC,
  cabina 630 kVA, accumulo.

Tutti hanno anagrafica accise e letture reali marcate `DA COMPLETARE` nel
formato fixture; per far girare il motore usano identificativi sintetici e
letture sintetiche da produzione annua.

I dati anagrafici sono oscurati. Le letture delle sei fixture sotto soglia sono
letture seed tecniche provvisorie, non dichiarazioni reali.

## Schema ADM

File tracciati:

- `backend/schema/EnergiaElettrica_2021.xsd`
- `backend/schema/EE_ComplexTypes_2021.xsd`
- `backend/schema/EE_SimpleTypes_2021.xsd`
- `backend/schema/EEGN_SimpleTypes_2021.xsd`

Costante applicativa:

- `backend/validators/adm_xml.py::XSD_CORRENTE`

Fonte pubblica verificata: ZIP ADM `Dichiarazione Energia Elettrica 2024 ok
xsd.zip`, che contiene `EnergiaElettrica_2021.xsd`.

Limite attuale: ADM pubblica i riferimenti semestrali 2026, ma la pagina
ambiente prova indica che la documentazione tecnica successiva al 2024 e'
disponibile in Area Riservata/Toolbox. Finche' non arriva quell'accesso, questo
schema serve per costruire il validatore e l'integrazione annuale, non come
conferma definitiva del tracciato semestrale 2026.

Regola Fase 3: validare l'XML annuale contro `EnergiaElettrica_2021.xsd`.
Il semestrale 2026 resta provvisorio ed etichettato finche' non arriva l'XSD
specifico da Area Riservata ADM o da inDogana, ma ora segue la struttura del
modello officine 2026: frontespizio anno/semestre, `A` produzione mensile,
`G` energia ceduta mensile, autoconsumo FV per differenza e riepilogo regime.

Mapping annuale implementato:

- root: `EnergiaElettrica`, namespace ADM.
- FV `rinnovabili_uso_esente`: ordine `Dich`, `Anno`, `A`, `G`.
- Assoggettato: ordine `Dich`, `Anno`, `A`, `G`, `M`, `P`, `Q`.
- `Dich`: `CodDitta`, `TipoSogg=L`, `CodAtt=01` per FV esente e `CodAtt=02`
  per assoggettato; comune/provincia/indirizzo ADM placeholder validi per i
  seed.
- `A`: produzione totale.
- `G`: energia immessa/ceduta in rete.
- `M`: consumi assoggettati, solo per percorso `assoggettato`.
- `P`: liquidazione accisa con capitolo `1411`, articolo `01`, aliquota
  convertita in euro/kWh per il tipo `decimal1_7`, solo per `assoggettato`.
- `Q`: riepilogo saldo accisa per ambito, solo per `assoggettato`.

Nota: gli identificativi ADM del caso sintetico sono ben formati ma fittizi,
etichettati nello snapshot e in commento XML. Non usarli in invio reale.

Punti da validare col doganalista prima dell'uso reale: `TipoSogg=L`, `CodAtt`
per i casi misti/non standard, `Cap=1411` / `Art=01`, `CodCat=L219`,
collocazione del diritto di licenza nei riepiloghi, regime semestrale 2026,
aliquota assoggettato e diritto licenza `DA VERIFICARE`.

XML FV esente di esempio:

- `storage/esempi/fv-esente-45kw-annuale-adm-2021.xml`
- validazione contro `EnergiaElettrica_2021.xsd`: ok
- quadri presenti: `A/G`

## Macchina a stati

Percorso ordinario:

`BOZZA -> CALCOLATA -> IN_REVISIONE_CLIENTE -> CONFERMATA -> INVIATA -> RICEVUTA_OK`

Percorsi trasversali:

- `BOZZA/CALCOLATA -> BLOCCATA` se i dati non passano la validazione.
- `BLOCCATA -> BOZZA` quando tutte le validazioni bloccanti sono risolte.
- `INVIATA -> RICEVUTA_SCARTO` se la ricevuta ADM segnala scarto.
- `ANNULLATA` e' terminale.

Guardie applicative:

- `calcola` solo da `BOZZA`, `BLOCCATA` o `CALCOLATA`.
- `letture` e modifica dichiarazione solo da `BOZZA`, `BLOCCATA` o
  `CALCOLATA`.
- `conferma` solo dal cliente e solo da `IN_REVISIONE_CLIENTE`.
- `segna-inviata` solo dal cliente, solo canale `spid_cliente`, solo da
  `CONFERMATA`.
- `esito` solo da `INVIATA`.

## Endpoint principali

- `GET /health`
- `GET /parametri-fiscali`
- `POST /auth/login`
- `POST /auth/logout`
- `POST /auth/users`
- `POST /intake/dogane`
- `GET/POST/PUT/DELETE /titolari`
- `GET/POST/PUT/DELETE /impianti`
- `GET/POST/PUT/DELETE /contatori`
- `GET /dichiarazioni`
- `POST /dichiarazioni`
- `PUT /dichiarazioni/{id}`
- `POST /dichiarazioni/{id}/annulla`
- `POST /dichiarazioni/{id}/letture`
- `POST /dichiarazioni/{id}/calcola`
- `POST /validazioni/{id}/risolvi`
- `POST /dichiarazioni/{id}/invia-al-cliente`
- `POST /dichiarazioni/{id}/conferma`
- `POST /dichiarazioni/{id}/segna-inviata`
- `POST /dichiarazioni/{id}/ricevuta`
- `POST /dichiarazioni/{id}/pacchetto-spid`
- `POST /dichiarazioni/{id}/trasmetti`
- `POST /dichiarazioni/{id}/esito`
- `GET /dichiarazioni/{id}`
- `GET /dichiarazioni/{id}/pdf`
- `GET /dichiarazioni/{id}/xml`
- `GET /dichiarazioni/{id}/ricevuta`
- `GET /dichiarazioni/{id}/audit`
- `GET /clienti/{id}/dashboard`
- `GET /clienti/{id}/scadenzario`

## Parametri placeholder

Unica fonte:

`motore-dogane/parametri_fiscali.py`

Valori/regimi attuali:

- `ALIQUOTA_ACCISA_EUR_MWH = 12.50`
- `DIRITTO_LICENZA_ANNUO_EUR = 23.24` con stato separato `DA VERIFICARE`;
  non entra nella liquidazione ne' nel saldo della dichiarazione.
- `ESENZIONE_AUTOCONSUMO_KWH = 0.0`
- `REGIME_FISCALE_RINNOVABILI_USO_ESENTE = rinnovabili_uso_esente`
- `REGIME_FISCALE_ASSOGGETTATO = assoggettato`

Non inserire il diritto licenza come dovuto nel caso FV finche' non e'
confermato dal doganalista.

## Dati mancanti

- Documentazione API inDogana.
- Sandbox e autenticazione inDogana.
- Conferma dello schema ADM piu' recente via Area Riservata/Toolbox.
- XSD semestrale 2026 da Area Riservata ADM o inDogana.
- Firma XAdES-BES e gestione delega.
- Ricevute: formato, webhook o polling.
- Conferma doganalista su diritto licenza, mapping codici/quadri e dettaglio
  semestrale 2026.
- 1-2 dichiarazioni reali >20 kW per taratura.

## Nota git

Repository git inizializzato nella cartella Vivergia, senza remote. Primo commit
baseline: `9e494dd`. PDF, pratiche, DB, cache ADM, storage locale e segreti
restano fuori dal versionamento.
## Audit e retention

Gli eventi di audit sono append-only e concatenati tramite `hash_prev` e
`hash_self`; `verify_audit_chain(session)` rileva manomissioni e rotture della
catena. Gli eventi di consenso e legali si conservano per la durata del
rapporto e per i successivi termini di prescrizione applicabili. Non esiste
uno scheduler di cancellazione. `purge_audit_before(session, data)` opera in
modalita di conteggio (`dry_run=True`) per impostazione predefinita e cancella
solo su richiesta esplicita.
