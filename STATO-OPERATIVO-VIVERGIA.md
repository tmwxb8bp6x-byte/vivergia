# Stato operativo Vivergia

Ultimo aggiornamento: 2026-08-01 19:32 CEST.

## Decisioni ferme

- Vivergia e' software / marketplace / orchestration layer, non societa' di
  ingegneria.
- Vivergia non firma nulla.
- Dove serve responsabilita' professionale, la pratica e' gestita e firmata dal
  professionista.
- Vivergia automatizza intake, estrazione dati, controlli, fascicolo,
  collegamenti API/connettori, task, audit e scadenze.
- inDogana va trattata come integrazione API iperautomatizzata.
- inSun va collegato via API se disponibile; se l'API non basta, serve un
  connettore/RPA dedicato.
- Le nuove pratiche richieste all'ingegnere devono coprire il perimetro
  mancante `10-200 kW`.
- I casi gia' ricevuti da circa 6-7 kW restano fixture tecniche e storiche; non
  serve chiederne altri adesso.
- Terminologia fissata da Loris il 2026-07-31: scrivere sempre `AI`, non `EI`
  o `EAI`.

## Materiale gia' acquisito

- Portale AI-first unificato:
  - `vivergia-ai-portal.html`
- Slice Dogane mini-app reale:
  - backend FastAPI in `backend/`
  - README operativo: `backend/README.md`
  - DB dev SQLite: `vivergia_dogane.sqlite3`
  - storage locale PDF/XML/ricevute: `storage/`
  - login reale con token Bearer e password hash Argon2
  - intake Dogane pubblico: crea cliente, pratica, calcolo, PDF/XML e sessione
    cliente
  - CRUD reale per titolari, impianti e contatori
  - upload ricevuta PUDM/ADM con passaggio a `INVIATA`
  - venv locale Python 3.11.15 in `.venv`
  - dipendenze native Homebrew `pango/glib/cairo` installate per WeasyPrint
  - porta dev fissata: `8765`
  - area cliente servita dal backend: `http://127.0.0.1:8765/area-clienti.html`
  - intake cliente: `http://127.0.0.1:8765/beachhead-dogane.html`
  - API docs: `http://127.0.0.1:8765/docs`
  - test eseguiti:
    `.venv/bin/python motore-dogane/test_calcolo.py` -> 12 passed;
    `.venv/bin/python -m pytest -q tests` -> 38 passed.
  - limite intenzionale: invio inDogana S2S e' solo adapter/stub finche' non
    arrivano documentazione, sandbox, XSD ADM, delega, firma e ricevute.
  - credenziali locali iniziali:
    `operatore@vivergia.local` / `demo-operatore`;
    `cliente.demo@vivergia.local` / `demo-cliente`.
  - Fase 1 ADM completata: riferimenti pubblici scaricati in cache locale
    ignorata da git, XSD pubblico ADM 2024 copiato come
    `backend/schema/EnergiaElettrica_2021.xsd`, validatore XML aggiunto con
    costante `XSD_CORRENTE`; lo schema successivo al 2024 e l'XSD semestrale
    2026 richiedono accesso Area Riservata ADM/Toolbox o inDogana.
  - repo git inizializzato senza remote; primo commit baseline:
    `9e494dd` (`baseline software Dogane`).
  - Fase 2 completata: SQLAlchemy confermato, seed idempotente con 6 fixture
    sotto soglia + 1 caso sintetico annuale >20 kW; conversione DB -> motore
    coperta da test.
  - Fase 3 completata: annuale >20 kW genera XML ADM `EnergiaElettrica`
    validato contro `EnergiaElettrica_2021.xsd`; sotto soglia non genera XML
    accise; semestrale 2026 resta provvisorio non validato; regressioni
    `187.88/187.88` e `94.50/44.50` coperte da test.
  - Fase 4 completata: macchina a stati centralizzata con audit
    `stato_prima/stato_dopo`, percorso SPID completo testato fino a
    `RICEVUTA_OK`, guardie contro modifiche/ricalcoli dopo revisione e cliente
    obbligatorio per segnare l'invio SPID.
  - Correzione fiscale ADM completata: due regimi
    `rinnovabili_uso_esente` e `assoggettato`; FV >20 kW default esente con
    accisa `0` e soli quadri `A/G`; assoggettato mantenuto con regressione
    `187.88/187.88` e diritto licenza separato; sotto soglia `<=20 kW` resta
    non dovuta.
  - Fase 5 completata: `area-clienti.html` usa API reali, separa operatore e
    cliente, mostra adempimento obbligatorio e scadenza semestrale, blocca la
    modifica dopo revisione, consente al cliente conferma -> upload ricevuta
    SPID/PUDM -> esito ADM fino a `RICEVUTA_OK`.
  - Fase 6 completata: adapter `InDoganaAdapter` con `InvioManualeSPID`
    default e `AdmWebServiceS2S` stub; canale via `CANALE_INVIO`; pacchetto
    ZIP manuale PDF/XML/istruzioni disponibile da endpoint e UI; S2S reale
    non trasmette nulla e resta `NotImplementedError`.
  - Gestionale installatori AI-first:
  - `vivergia-gestionale-installatori.html` ora impostato come home loggata
    pulita per l'installatore: priorita', pratiche, dettaglio pratica,
    documenti mancanti, AI vocale, sopralluogo offline, foto/allegati, misure,
    drone/link video, progettazione AI stile Reonic, offerte a varianti,
    opportunita' cliente, workflow optiFlow completo, pratiche, SAL, calendario,
    ruoli, documenti, conversazioni, assistenze, API/audit e assistente AI
    laterale.
  - copia apribile in Download: `/Users/lorisflorio/Downloads/Vivergia_Gestionale_Installatori.html`
  - copia con nome breve in Download:
    `/Users/lorisflorio/Downloads/VIVERGIA-APRI-QUI.html`
  - comando apribile da Finder:
    `/Users/lorisflorio/Downloads/APRI-VIVERGIA.command`
  - collegamento rapido in Download:
    `/Users/lorisflorio/Downloads/Apri_Vivergia_Gestionale_Installatori.webloc`
  - promemoria link:
    `/Users/lorisflorio/Downloads/LINK-VIVERGIA-GESTIONALE.txt`
- Specifica gestionale Reonic + optiFlow:
  - `VIVERGIA-GESTIONALE-SPEC-REONIC-OPTIFLOW.md`
- Bozza precedente piu' densa salvata come laboratorio demo/API:
  - `vivergia-gestionale-installatori-lab-api.html`
- Contesto operativo:
  - `VIVERGIA-CODEX-CONTEXT.md`
- Inventario tecnico FV/inSun:
  - `schemi-tecnici-ingegnere/INVENTARIO-SCHEMI-TECNICI-INSUN.md`
- Pacchetti reali copiati in:
  - `schemi-tecnici-ingegnere/pdf-da-whatsapp-reali`
- Casi gia' indicizzati:
  - Segrate inSun: 119.11 kWp DC / 110 kW AC.
  - Dossena: 7.44 kWp.
  - Nata/Natalino: 6.34 kWp.
  - Vercelli: 6.56 kWp DC / 6 kW AC.
  - Zoagli/Cammarata: 7.04 kWp / 6 kW inverter.
  - Teatro: potenza da estrarre con OCR/CAD.
  - Scali: 6.3 kWp DC / 6 kW AC, con divergenza reale schema vs regolamento.

## Email inviata

Loris ha inviato l'email all'ingegnere il 2026-07-31. Attesa stimata: un paio di
giorni per ricevere le pratiche mancanti.

## Pratiche attese dall'ingegnere

Richiesta essenziale, senza sovraccaricare la collaborazione:

1. `10-20 kW` pulita.
2. `10-20 kW` con accumulo.
3. `20-50 kW` con Dogane/inDogana.
4. `20-50 kW` con errore, integrazione, rigetto o correzione.
5. `50-100 kW` pulita.
6. `50-100 kW` complessa, con piu' stringhe/quadri/protezioni o accumulo.
7. `100-200 kW` completa.
8. Una pratica end-to-end gia' chiusa, dal primo documento alla ricevuta finale.

## Cosa serve dentro ogni pratica

Se disponibile:

- relazione tecnica;
- schema unifilare;
- layout pannelli;
- dettaglio stringhe/cablaggio;
- DWG/DXF;
- autotest;
- regolamento di esercizio;
- modello unico / DRF;
- GSE / Gaudi;
- Dogane / inDogana;
- ricevute finali;
- richieste integrazione, errori o note operative;
- datasheet moduli, inverter, accumulo.

I dati sensibili possono essere oscurati. Lasciare visibili potenze, date,
modelli tecnici, stati pratica, esiti e passaggi.

## Punto in cui ripartire

Quando arrivano i file:

1. copiarli in `schemi-tecnici-ingegnere/pdf-da-whatsapp-reali`;
2. verificare tipo file, pagine e hash;
3. estrarre dati tecnici con `pypdf` e OCR/visione dove serve;
4. creare README per ogni nuova pratica;
5. aggiornare `INVENTARIO-SCHEMI-TECNICI-INSUN.md`;
6. aggiornare `VIVERGIA-CODEX-CONTEXT.md`;
7. aggiornare `vivergia-ai-portal.html` con i nuovi casi e le nuove divergenze.
8. aggiornare `vivergia-gestionale-installatori.html` con i casi reali validati
   e con gli esiti effettivi dei test API inDogana/inSun.

Per la slice Dogane, il prossimo passo tecnico e' FASE 4, macchina a stati +
audit trail, solo dopo ok esplicito.
