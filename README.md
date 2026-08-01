# Vivergia

Stato aggiornato: 2026-08-01 23:35 CEST.

## Dogane mini-app reale

Percorso:

```bash
cd /Users/lorisflorio/Documents/Vivergia
.venv/bin/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
```

Link locali:

- Area cliente: `http://127.0.0.1:8765/area-clienti.html`
- Intake Dogane: `http://127.0.0.1:8765/beachhead-dogane.html`
- API docs: `http://127.0.0.1:8765/docs`

Credenziali iniziali locali:

- Operatore: `operatore@vivergia.local` / `demo-operatore`
- Cliente: `cliente.demo@vivergia.local` / `demo-cliente`

Implementato:

- FastAPI + SQLite + storage locale.
- Login con token Bearer e password hash Argon2.
- Intake Dogane che crea cliente, titolare, impianto, dichiarazione, letture,
  calcolo, PDF/XML e audit.
- CRUD per titolari, impianti e contatori.
- Flusso cliente: revisione, conferma umana, invio SPID/PUDM registrato,
  ricevuta caricata, esito ADM.
- Adapter trasmissione: manuale SPID/PUDM default con pacchetto ZIP
  PDF+XML+istruzioni; S2S ADM/inDogana predisposto come stub protetto, non
  attivato.
- Fase 1 ADM: riferimenti pubblici scaricati in cache locale ignorata da git,
  XSD pubblico ADM 2024 copiato in `backend/schema/`, validatore XML aggiunto.
- Fase 2 DB/seed: SQLAlchemy confermato, porta dev `8765`, seed idempotente con
  6 fixture sotto soglia + 1 caso sintetico annuale >20 kW.
- Fase 3 XML: annuale >20 kW generato come `EnergiaElettrica` e validato
  contro `EnergiaElettrica_2021.xsd`; semestrale 2026 provvisorio; sotto soglia
  senza XML accise.
- Fase 4 stati/audit: transizioni dichiarazione centralizzate con guardie,
  audit `stato_prima/stato_dopo` su ogni cambio di stato, blocco modifiche dopo
  invio al cliente, cliente obbligatorio per invio SPID.
- Correzione fiscale ADM: due regimi `rinnovabili_uso_esente` e
  `assoggettato`; default FV `>20 kW` esente con accisa `0`, diritto licenza
  non inserito come dovuto; percorso assoggettato mantenuto.
- Fase 5 area cliente: UI agganciata all'API reale, operatore prepara e invia
  al cliente, cliente conferma, invia con proprio SPID/PUDM, carica ricevuta e
  registra esito ADM. Testati accessi per ruolo e flusso cliente fino a
  `RICEVUTA_OK`.
- Fase 6 adapter: `InDoganaAdapter` con `InvioManualeSPID` e
  `AdmWebServiceS2S`; selezione via `CANALE_INVIO` (`spid_cliente`/`manuale`
  -> manuale, `s2s` -> stub); endpoint `/dichiarazioni/{id}/pacchetto-spid`
  per scaricare il pacchetto cliente.
- Semestrale 2026 buildabile: XML provvisorio secondo il modello officine
  `semestrale_2026_*`, frontespizio anno/semestre, quadri mensili `A/G`,
  autoconsumo FV per differenza, accisa `0` per `rinnovabili_uso_esente`;
  nessuna validazione XSD finche' non arriva lo schema 2026.
- Scadenzario: annuale solo fino all'anno d'imposta 2025; dal 2026 solo
  semestrale. `SEM1` scade al `30/09` dell'anno e `SEM2` al `31/03`
  dell'anno successivo, da riferimenti ADM locali; esposto via API e nell'area
  cliente come prossima scadenza + lista.
- Ingestione casi officina reali predisposta: `backend/officina_fixtures.py`
  definisce il formato multi-fascia `20-50`, `50-100`, `100-200`,
  `200-500 kW`, BT/MT, cabina/trasformatore, accumulo, quadri/unifilare e
  placeholder `DA COMPLETARE` per letture reali/anagrafica accise. Finche' non
  arrivano i dati reali genera letture sintetiche coerenti con produzione annua.
- Generatore + stress test larga scala: `backend/stress_cases.py` crea casi
  deterministici da 5 a 600 kWp, include casi limite, quota assoggettati,
  periodi `ANNO`/`SEM1`/`SEM2`, valida XML annuale contro XSD 2021 e marca il
  semestrale come provvisorio. Run del 2026-08-01: `1000000/1000000` ok, `0`
  falliti, `4` blocchi attesi, `anchors_loaded=8`. Fuzzer e property-based
  verdi a `10000/10000`.
- Staging/demo predisposto solo sintetico: `Dockerfile`, `.dockerignore`,
  `render.yaml`, `.env.staging.example` e seed mode `VIVERGIA_SEED_MODE=demo`.
  Il deploy esterno richiede ancora repo GitHub privato e credenziali
  Render/Railway.

Verifica:

```bash
.venv/bin/python motore-dogane/test_calcolo.py
.venv/bin/python -m pytest -q tests
caffeinate -i .venv/bin/python -m backend.stress_cases --cases 1000000 --seed 20260801
```

Ultimo esito: motore `12 passed`; suite completa `52 passed`; stress
`1000000/1000000` ok.

Seed locale:

- Fixture sotto soglia: Dossena, Nata/Natalino, Vercelli, Zoagli/Cammarata,
  Teatro, Scali.
- Caso sintetico accise: `SINTETICO - Officina assoggettata 45 kW annuale`,
  `anno_imposta=2025`, `periodo=ANNO`, `potenza_kw=45.0`, codice fittizio
  `TOE45000C`.
- Caso FV esente: `FV ESENTE - Officina rinnovabile 45 kW annuale`,
  `anno_imposta=2025`, `periodo=ANNO`, `potenza_kw=45.0`, accisa `0`.
- Casi officina FV multi-fascia: quattro fixture sintetiche real-ready
  (`20-50`, `50-100`, `100-200`, `200-500 kW`) con regime
  `rinnovabili_uso_esente`; annuale 2025 validabile contro XSD 2021 e
  semestrale 2026 provvisorio.
- I dati anagrafici sono oscurati; le letture delle fixture sotto soglia sono
  seed tecnici provvisori, non dichiarazioni doganali reali.

Ambiente locale:

- Python: `.venv` con Python `3.11.15`.
- Dipendenze Python installate da `backend/requirements.txt`.
- Dipendenze native PDF: `pango/glib/cairo` installate con Homebrew per
  WeasyPrint.

## ADM / XSD

- Schema tracciato nel repo: `backend/schema/EnergiaElettrica_2021.xsd`.
- Costante applicativa corrente: `XSD_CORRENTE` in
  `backend/validators/adm_xml.py`.
- Fonte pubblica verificata: ZIP ADM 2024 con `EnergiaElettrica_2021.xsd`.
- L'XML annuale viene validato contro `EnergiaElettrica_2021.xsd`.
- Il semestrale 2026 e' generato come XML provvisorio modellato sui riferimenti
  `semestrale_2026_*`: non viene validato finche' non arriva lo schema corretto.
- I riferimenti semestrali 2026 sono pubblici, ma senza XSD pubblico trovato.
- ADM indica che la documentazione tecnica successiva al 2024 e' in Area
  Riservata/Toolbox: serve accesso operatore per confermare lo schema piu'
  recente.
- `bozza-vivergia-0.2` e' ritirato per l'annuale. Resta solo il tracciato
  provvisorio semestrale 2026, etichettato.
- XML annuale FV esente di esempio generato e validato:
  `storage/esempi/fv-esente-45kw-annuale-adm-2021.xml` con soli quadri `A/G`.
- XML semestrale FV esente di esempio generato:
  `storage/esempi/dichiarazione-semestrale-2026-fv-esente-provvisoria.xml`
  con quadri `A/G`, autoconsumo mensile per differenza e accisa `0`.

## Blocchi esterni non inventabili

- Documentazione API inDogana, sandbox e autenticazione.
- Conferma schema ADM piu' recente via Area Riservata/Toolbox.
- XSD semestrale 2026 da Area Riservata ADM o da inDogana.
- Firma XAdES-BES, delega, formato ricevute, webhook/polling.
- Conferma doganalista su diritto licenza, codici/mapping e dettaglio
  semestrale 2026; l'esenzione FV e' applicata dal riferimento ADM locale.
- 1-2 dichiarazioni reali di officine `>20 kW` per taratura.

## Nota git

Repository git inizializzato nella cartella Vivergia, senza remote. Primo commit
baseline: `9e494dd` (`baseline software Dogane`). Prima del commit sono stati
verificati staging e file tracciati: PDF, pratiche, DB, storage e segreti non
risultano versionati.
