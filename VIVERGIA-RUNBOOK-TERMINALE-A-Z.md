# VIVERGIA — Runbook A-Z per il terminale (slice Dogane)
_Come costruire, nell'ordine giusto e con qualità. Questo runbook dà la sequenza e i controlli; per modello dati, API e stati segui `VIVERGIA-SPEC-BUILD-SLICE-DOGANE.md`. Regole legali: `VIVERGIA-REGOLE.md`._

## Principi di lavoro (validi per ogni fase)
- Lavora a **piccoli commit**, una fase per volta. Non passare alla fase successiva se i test della fase corrente non sono verdi.
- **Nessun parametro fiscale hardcoded**: unica fonte `parametri_fiscali.py`, regimi `rinnovabili_uso_esente` / `assoggettato`, diritto licenza `DA_VERIFICARE`.
- **Ogni cambio di stato** scrive un AuditEvent. Nessun invio senza conferma umana.
- **Onestà tecnica**: se un dato non è verificabile (es. un file ADM è in area riservata), documenta il gap nel README, non inventarlo.
- A fine di ogni fase produci: cosa è cambiato, esito dei test, esito validazione XML, domande aperte. Poi **fermati** e aspetta l'ok prima della fase dopo.

## FASE 0 — Orientamento e baseline
1. Leggi: `VIVERGIA-SPEC-BUILD-SLICE-DOGANE.md`, `VIVERGIA-REGOLE.md`, `VIVERGIA-CODEX-CONTEXT.md`, `INTEGRAZIONE-DOGANA-INSUN-VIVERGIA.md`, e il codice in `motore-dogane/`.
2. Esegui i test del motore: `python3 motore-dogane/test_calcolo.py` → devono essere verdi. Stato corrente dopo correzione fiscale: **12/12 verdi**. Questa è la baseline: non rompere questi numeri.
3. Scaffold: crea `backend/` accanto a `motore-dogane/`, venv Python 3.11, dipendenze (`fastapi`, `uvicorn`, `sqlmodel`, `weasyprint`, `xmlschema`, `pytest`, `argon2-cffi`/`passlib`). Commit "scaffold backend".

## FASE 1 — Schema ufficiale ADM (l'aggancio ai dati veri)
Obiettivo: sostituire l'XML "bozza" con lo **schema vero ADM**. Questi documenti sono pubblici; scaricali dal Mac (il browser/terminale li raggiunge) in `backend/riferimenti-adm/`:
- Manuale web service Energia Elettrica: https://www.adm.gov.it/portale/documents/20182/5415324/Manuale+operativo+Energia+Elettrica.pdf/0bf9f7a3-82f4-42e2-811c-cf4657915737
- Tracciati Accise (scambio elettronico dati): https://telematico.adm.gov.it/manuali/TracciatiAccise.pdf
- Istruzioni compilazione dichiarazione annuale EE: https://www.adm.gov.it/portale/documents/20182/89004147/EE-ISTRUZIONI-2022.pdf/14e4d540-cf44-1088-bf15-9257239ebc41
- Hub dichiarazioni annuali energie (prendi l'**anno più recente** + il **software di compilazione**, che contiene lo schema): https://www.adm.gov.it/portale/en/dichiarazioni-annuali-energie
- Ambiente di prova (sandbox) del web service: https://www.adm.gov.it/portale/en/dogane/operatore/servizi-online/servizio-telematico-doganale-e.d.i./web-service/webservice-ambienteprova

Passi:
1. Scarica i file. Se qualcuno è in **area riservata operatore**, non forzare: annota nel README "serve login operatore ADM" e segnalalo.
2. Estrai lo schema XSD dal pacchetto software ADM; mantieni il nome versionato reale. Decisione corrente: `backend/schema/EnergiaElettrica_2021.xsd`, referenziato dal codice tramite `XSD_CORRENTE`. Se lo XSD piu' recente non e' nel pacchetto pubblico, documenta cosa manca senza inventarlo.
3. Verifica: **semestrale attiva dal 2026** e licenza officina. Se non trovi XSD pubblico specifico per la semestrale 2026, trattala come provvisoria ed etichettata finche' non arriva lo schema da Area Riservata ADM o da inDogana.
4. Aggiungi un validatore XML (`xmlschema`) da usare nei test della Fase 3.
Commit "riferimenti e schema ADM".

## FASE 2 — Modello dati + DB
1. Implementa le entità della SPEC §5 con SQLAlchemy (decisione: non migrare a SQLModel). SQLite in dev. `create_all` + seed.
2. Seed: carica come fixture le **6 pratiche reali residenziali** (`schemi-tecnici-ingegnere/pdf-da-whatsapp-reali/`) per il percorso "sotto soglia / niente accisa", **più** un caso **>20 kW sintetico chiaramente etichettato** (serve a esercitare il calcolo accise finché non arriva una dichiarazione reale — vedi Calibrazione).
3. Test: le entità si costruiscono dalle righe DB e alimentano gli oggetti dominio del motore.
Commit "modello dati + seed".

## Correzione fiscale ADM applicata prima della Fase 5
Da `VIVERGIA-PARAMETRI-FISCALI-REALI-ADM.md`: FV >20 kW default `rinnovabili_uso_esente`, accisa `0`, diritto licenza separato e non nella liquidazione/saldo, XML annuale con soli quadri A/G e autoconsumo per differenza prodotta-ceduta. Il percorso `assoggettato` resta separato e mantiene la regressione del caso sintetico 45 kW: accisa `187.88`, saldo `187.88`.

Aggiornamento seed: 6 fixture reali sotto soglia, 1 caso sintetico 45 kW `assoggettato` (`TOE45000C`), 1 caso FV 45 kW `rinnovabili_uso_esente` (`TOE45001D`). Il semestrale 2026 resta predisposto e provvisorio finche' non arriva l'XSD ufficiale.

## FASE 3 — Motore agganciato dietro API
1. `parametri_fiscali.py` (unica fonte, placeholder etichettati).
2. `POST /dichiarazioni/{id}/calcola`: costruisci l'oggetto `Dichiarazione` del motore → `calcola(params)` → salva `risultato_snapshot` → genera PDF + XML annuale conforme allo schema corrente → valida l'XML annuale contro `XSD_CORRENTE` (`EnergiaElettrica_2021.xsd`). Il semestrale 2026 resta provvisorio ed etichettato finche' non arriva l'XSD specifico.
3. Test di qualità (bloccanti):
   - i casi noti restano identici via API: annuale **accisa €187,88 / saldo €187,88**; semestrale 2026 **€94,50 / saldo €44,50**;
   - l'XML annuale generato **valida** contro `EnergiaElettrica_2021.xsd`;
   - caso ≤20 kW → **nessuna accisa dovuta**, gestito senza errori;
   - caso FV >20 kW `rinnovabili_uso_esente` → **accisa 0**, quadri A/G, XML annuale valido contro `EnergiaElettrica_2021.xsd`;
   - caso 45 kW `assoggettato` → regressione **187.88 / 187.88** con diritto licenza separato.
Commit "motore agganciato + XML conforme".

## FASE 4 — Macchina a stati + audit trail
1. Implementa stati e transizioni (SPEC §6) con guardie; ogni transizione scrive un AuditEvent.
2. Test:
   - percorso felice `BOZZA → CALCOLATA → IN_REVISIONE_CLIENTE → CONFERMATA → INVIATA → RICEVUTA_OK` con audit completo;
   - percorso bloccato: dati incoerenti (es. immessa>prodotta) → **BLOCCATA**, non calcola.
Commit "stati + audit".

## FASE 5 — Area cliente + flusso legale pulito
1. Auth con ruoli `cliente`/`operatore` (password con hashing; Vivergia non gestisce mai lo SPID del cliente).
2. Aggancia `area-clienti.html` all'API (sostituisci i dati finti con fetch reali). Mostra saldo a debito/credito e la nota "parametri provvisori".
3. Flusso: prepara → **il cliente conferma** → **il cliente invia con il proprio SPID** sul PUDM → carica la ricevuta → esito.
4. Test: accesso per ruolo; end-to-end via API; smoke test UI (opzionale, Playwright/Chromium headless).
Commit "area cliente + flusso SPID".

## FASE 6 — Adapter di trasmissione (predisposto, non acceso)
1. `InDoganaAdapter` (Protocol) con due implementazioni:
   - `InvioManualeSPID` (default ORA): prepara il pacchetto PDF+XML+istruzioni per l'invio del cliente;
   - `AdmWebServiceS2S` (stub): punta al **web service STD ADM** descritto nel manuale; solleva `NotImplementedError` finché non ci sono credenziali, certificato, firma **XAdES-BES**, gestione delega e ricevuta.
2. Selezione via config `CANALE_INVIO`.
3. Test: l'adapter manuale produce il pacchetto; lo stub S2S resta protetto.
Commit "adapter trasmissione".

## FASE 7 — Sandbox ADM (solo quando ci sono le credenziali)
Non prima di avere accesso all'ambiente di prova. Poi: autenticazione con certificato, firma XAdES-BES dell'XML, invio S2S al sandbox, lettura ricevuta/esito. Prima di allora l'adapter S2S resta stub.

## Calibrazione (importante)
Le 6 fixture sono tutte ≤ 7 kW → **sotto soglia Dogane**: ottime per il percorso "niente accisa" e per i test di blocco/divergenza, ma **non** esercitano il calcolo accise reale. Finché non arriva una **dichiarazione reale di officina >20 kW**, usa il caso sintetico etichettato. Quando arriva quella reale: rendila la fixture primaria del percorso accise e **ri-verifica i numeri con i parametri confermati dal doganalista**.

## Guardrail (cosa NON fare)
- Non inventare l'XSD: usa `EnergiaElettrica_2021.xsd` tramite `XSD_CORRENTE` per l'annuale; il semestrale 2026 resta provvisorio finche' non arriva l'XSD specifico.
- Non implementare la trasmissione S2S reale senza credenziali sandbox.
- Vivergia non firma e non fattura mai nulla.
- Nessuna percentuale.
- Niente parametri fiscali hardcoded.
- Non costruire il gestionale installatore (fase successiva del progetto).

## Definizione di "fatto" per lo slice
App che parte (`uvicorn`), area cliente agganciata, una dichiarazione percorre tutti gli stati fino a RICEVUTA_OK con audit completo, PDF + XML generati, XML annuale valido contro `EnergiaElettrica_2021.xsd`, semestrale 2026 provvisorio etichettato, i 3 test numerici verdi, README aggiornato con stato reale, placeholder e gap. A quel punto lo slice Dogane è una base operativa reale, pronta ad accendere la trasmissione S2S appena arrivano le credenziali.
