# Vivergia - Runbook Dogane: stato fasi

Ultimo aggiornamento: 2026-08-01 19:32 CEST.

## FASE 0 - Orientamento e baseline

Stato: completata.

Cosa e' cambiato:

- Riletti `VIVERGIA-SPEC-BUILD-SLICE-DOGANE.md`, `VIVERGIA-REGOLE.md`,
  `VIVERGIA-CODEX-CONTEXT.md`, `INTEGRAZIONE-DOGANA-INSUN-VIVERGIA.md` e
  codice `motore-dogane/`.
- Creata `.venv` locale con Python 3.11.15.
- Installate le dipendenze da `backend/requirements.txt`.
- Aggiunte a `backend/requirements.txt` le dipendenze `weasyprint` e
  `xmlschema`.
- Installate librerie native Homebrew `pango/glib/cairo` per WeasyPrint.
- Aggiunto `motore-dogane/test_calcolo.py` come wrapper del comando storico del
  runbook; la suite sorgente resta in `tests/test_calcolo.py`.
- Backend gia' presente in `backend/`; non ricreato.

Test:

- `.venv/bin/python motore-dogane/test_calcolo.py` -> `11 passed`.
- `.venv/bin/python -m pytest -q tests` -> `17 passed`.
- `.venv/bin/python -c "import weasyprint, xmlschema"` -> ok.
- `.venv/bin/python motore-dogane/main.py` -> genera PDF/XML senza warning
  WeasyPrint.

Validazione XML:

- Non ancora applicabile in Fase 0.
- XML attuale resta schema `bozza-vivergia-0.2`.
- La validazione contro XSD ADM ufficiale parte in Fase 1/3 dopo acquisizione o
  ricostruzione controllata dello schema versionato corrente.

Domande aperte / gap:

- Repository git inizializzato nella cartella Vivergia, senza remote.
- Primo commit baseline creato: `9e494dd` (`baseline software Dogane`).
- Prima del commit sono stati verificati staging e `git ls-files`: PDF,
  pratiche, DB, storage e segreti non risultano tracciati.
- Stack DB attuale: SQLAlchemy. Il runbook cita SQLModel, ma la SPEC accetta
  SQLModel o SQLAlchemy; per ora non migrare senza motivo.

## FASE 1 - Schema ufficiale ADM

Stato: completata.

Cosa e' cambiato:

- Scaricati in cache locale ignorata da git i riferimenti ADM pubblici:
  manuale web service Energia Elettrica, Tracciati Accise, istruzioni annuali
  EE, hub dichiarazioni annuali, ambiente prova web service, pagina annuale
  2025 e riferimenti semestrali 2026.
- Trovato lo ZIP pubblico ADM `Dichiarazione Energia Elettrica 2024 ok xsd.zip`.
- Estratti gli XSD dallo ZIP e copiati in `backend/schema/`.
- Aggiunto `backend/schema/EnergiaElettrica_2021.xsd` mantenendo il nome reale
  versionato, con i tipi collegati:
  `EE_ComplexTypes_2021.xsd`, `EE_SimpleTypes_2021.xsd`,
  `EEGN_SimpleTypes_2021.xsd`.
- Il validatore referenzia lo schema corrente tramite `XSD_CORRENTE`.
- Aggiunto `backend/validators/adm_xml.py` con caricamento e validazione tramite
  `xmlschema`.
- Aggiunti test dedicati in `tests/test_adm_xml_validator.py`.
- Aggiornata `.gitignore` per lasciare fuori cache ADM, PDF, ZIP, HTML, DB,
  storage e output XML generati.
- Documentato il cache manifest in `backend/riferimenti-adm/manifest.json`.

Test:

- `.venv/bin/python motore-dogane/test_calcolo.py` -> `11 passed`.
- `.venv/bin/python -m pytest -q tests` -> `20 passed`.

Validazione XML:

- Lo schema ADM pubblico viene caricato correttamente.
- Un XML minimo con root `EnergiaElettrica` valida contro lo schema pubblico.
- L'XML Vivergia attuale, root `DichiarazioneConsumoEE` e schema
  `bozza-vivergia-0.2`, non valida contro ADM: e' atteso e sara' oggetto della
  Fase 3.
- Decisione applicativa: in Fase 3 validare l'XML annuale contro
  `EnergiaElettrica_2021.xsd`; il semestrale 2026 resta provvisorio ed
  etichettato, senza forzarne la validazione finche' non arriva l'XSD specifico.

Domande aperte / gap:

- Ultimo XSD pubblico trovato: pacchetto 2024 con root
  `EnergiaElettrica_2021.xsd`.
- I riferimenti semestrali 2026 sono pubblici, ma non e' stato trovato un XSD
  pubblico dedicato alla semestrale 2026.
- La pagina ADM dell'ambiente prova indica che la documentazione tecnica per le
  dichiarazioni successive al 2024 e' disponibile da Area Riservata ADM,
  servizio Toolbox.
- Non sono stati trovati JAR/JNLP pubblici del software di compilazione da cui
  estrarre uno schema 2025/2026.
- Serve accesso operatore ADM/Toolbox per verificare l'eventuale schema piu'
  recente e il pacchetto software di compilazione aggiornato.
- Serve recuperare l'XSD semestrale 2026 da Area Riservata ADM o da inDogana.

Commit:

- Chiusura Fase 1: commit `riferimenti e schema ADM`.

## FASE 2 - Modello dati + DB

Stato: completata.

Cosa e' cambiato:

- Confermato SQLAlchemy come ORM: nessuna migrazione a SQLModel.
- Fissata porta dev: `127.0.0.1:8765`.
- Chiusi i server locali precedenti su `8000/8001`.
- Aggiunti `DEV_HOST` e `DEV_PORT` in `backend/config.py`.
- L'endpoint `/health` espone anche host e porta dev.
- Consolidato il seed idempotente in `backend/seed.py`: non cancella dati
  esistenti e aggiunge solo le fixture mancanti.
- Seed Fase 2:
  - 6 fixture sotto soglia: Dossena, Nata/Natalino, Vercelli,
    Zoagli/Cammarata, Teatro, Scali;
  - 1 caso sintetico >20 kW annuale ora classificato `assoggettato`:
    `SINTETICO - Officina assoggettata 45 kW annuale`, `periodo=ANNO`,
    `potenza_kw=45.0`.
- Le fixture sotto soglia usano dati anagrafici oscurati e letture seed
  tecniche provvisorie, per testare il percorso "nessuna accisa" senza
  versionare pratiche o PDF.
- Aggiunto `tests/test_seed_db.py`: verifica che le righe DB costruiscano le
  entita' dominio del motore, che le fixture sotto soglia non generino accisa e
  che il sintetico annuale eserciti accisa e diritto licenza.

Modello DB confermato:

- `Utente`
- `Titolare`
- `Impianto`
- `Contatore`
- `LetturaMese`
- `Dichiarazione`
- `ValidazioneBloccante`
- `AuditEvent`
- Tabelle tecniche gia' presenti: `SessionToken`

Test:

- `.venv/bin/python motore-dogane/test_calcolo.py` -> `11 passed`.
- `.venv/bin/python -m pytest -q tests/test_adm_xml_validator.py tests/test_seed_db.py` -> `4 passed`.
- `.venv/bin/python -m pytest -q tests` -> `21 passed`, `1 warning`
  Starlette/TestClient non bloccante.
- `.venv/bin/python -m compileall -q backend` -> ok.

Validazione XML:

- Nessun cambio di generatore XML in Fase 2.
- Rimane valida la decisione Fase 1: annuale da validare in Fase 3 contro
  `XSD_CORRENTE` (`EnergiaElettrica_2021.xsd`); semestrale 2026 provvisorio.

Domande aperte / gap:

- XSD semestrale 2026 da recuperare da Area Riservata ADM o da inDogana.
- Il caso Teatro resta fixture sotto soglia provvisoria: potenza tecnica da
  confermare con OCR/CAD o nuova documentazione.
- Le letture delle 6 fixture sotto soglia sono seed tecnici, non dichiarazioni
  reali doganali.

Commit:

- Chiusura Fase 2: commit `modello dati e seed`.

## FASE 3 - Motore agganciato dietro API / XML annuale conforme

Stato: completata.

Cosa e' cambiato:

- Ritirato `bozza-vivergia-0.2` per l'XML annuale.
- `motore-dogane/genera.py` ora genera:
  - XML annuale ADM con root `EnergiaElettrica` e namespace dello XSD 2021;
  - XML semestrale 2026 provvisorio ed etichettato;
  - PDF invariato.
- Il backend in `backend/motore_bridge.py` applica la policy:
  - impianto `<=20 kW`: classificazione `sotto_soglia_non_dovuta`, PDF si',
    XML accise no;
  - periodo `ANNO` e impianto `>20 kW`: XML ADM generato e validato contro
    `XSD_CORRENTE` (`EnergiaElettrica_2021.xsd`);
  - periodo `SEM1/SEM2`: XML provvisorio, non validato contro XSD 2021.
- Il caso sintetico 45 kW annuale usa i dati storici del motore:
  produzione/immessa mensile del demo 45 kW, con accisa `187.88` e saldo
  `187.88`; il diritto licenza resta informativo separato.
- Gli identificativi ADM seed sono ben formati ma fittizi; lo snapshot e il
  commento XML li etichettano come placeholder per il caso sintetico.
- Aggiunto `tests/test_phase3_xml.py`.

Mapping XML annuale:

- Ordine elementi da XSD usato ora: `Dich`, `Anno`, `A`, `G` per FV esente;
  `Dich`, `Anno`, `A`, `G`, `M`, `P`, `Q` per assoggettato.
- `A`: produzione totale.
- `G`: energia immessa/ceduta in rete.
- `M`: quota assoggettata per il solo regime `assoggettato`.
- `P`: liquidazione accisa, capitolo `1411`, articolo `01`, aliquota convertita
  in euro/kWh come richiesto da `decimal1_7`.
- `Q`: riepilogo saldo accisa per ambito.

Test:

- `.venv/bin/python motore-dogane/test_calcolo.py` -> `11 passed`.
- `.venv/bin/python -m pytest -q tests/test_phase3_xml.py` -> `3 passed`.
- `.venv/bin/python -m pytest -q tests` -> `24 passed`, `1 warning`
  Starlette/TestClient non bloccante.
- `.venv/bin/python -m compileall -q backend motore-dogane` -> ok.

Validazione XML:

- Caso `SINTETICO - Officina assoggettata 45 kW annuale`:
  - XML annuale generato: si';
  - validazione contro `EnergiaElettrica_2021.xsd`: si';
  - root: `EnergiaElettrica`;
  - ordine elementi validato: `Dich`, `Anno`, `A`, `G`, `M`, `P`, `Q`;
  - regressione: accisa `187.88`, saldo `187.88`.
- Caso semestrale 2026:
  - XML provvisorio generato;
  - validazione XSD 2021 non forzata;
  - regressione: accisa `94.50`, saldo `44.50`.
- Sei fixture sotto soglia:
  - classificate `sotto_soglia_non_dovuta`;
  - accisa `0.00`;
  - nessun XML accise generato.

Domande aperte / gap:

- XSD semestrale 2026 da recuperare da Area Riservata ADM o da inDogana.
- Conferma doganalista su aliquota, diritto licenza ed esenzione FV.
- Identificativi ADM reali, comune/provincia/indirizzo ADM e codice catastale
  vanno sostituiti ai placeholder prima di qualsiasi invio reale.
- Mappatura semantica completa dei righi P/Q da confermare con doganalista o
  documentazione ADM/Toolbox.

Commit:

- Chiusura Fase 3: commit `xml annuale ADM validato`.

## FASE 4 - Macchina a stati + audit trail

Stato: completata.

Cosa e' cambiato:

- Aggiunta macchina a stati centralizzata in `backend/state_machine.py`.
- Ogni cambio di stato della dichiarazione passa da `state_change()` e valida
  la transizione ammessa.
- Ogni transizione registra in audit `stato_prima` e `stato_dopo`.
- L'intake Dogane non salta piu' direttamente da `BOZZA` a
  `IN_REVISIONE_CLIENTE`: registra `BOZZA -> CALCOLATA` e poi
  `CALCOLATA -> IN_REVISIONE_CLIENTE`.
- Modifica dichiarazione, modifica letture e ricalcolo sono consentiti solo da
  `BOZZA`, `BLOCCATA` o `CALCOLATA`.
- Se si modificano dati o letture da `CALCOLATA` o `BLOCCATA`, gli artefatti
  PDF/XML e lo snapshot vengono azzerati e la dichiarazione torna in `BOZZA`.
- Sul canale `spid_cliente`, l'operatore non puo' caricare ricevuta e segnare
  inviata una dichiarazione `CONFERMATA`: deve farlo il cliente.
- Registrati in `backend/riferimenti-adm/README.md` i punti da validare col
  doganalista: `TipoSogg=L`, `CodAtt=01/02` secondo regime,
  `Cap=1411` / `Art=01`, `CodCat=L219`, diritto licenza in Quadro `Q` solo
  per assoggettato, annuale-vs-semestrale 2026, aliquota e diritto licenza
  placeholder.

Percorso stati verificato:

`BOZZA -> CALCOLATA -> IN_REVISIONE_CLIENTE -> CONFERMATA -> INVIATA -> RICEVUTA_OK`

Audit trail atteso e testato:

- `CALCOLA_GENERA_ARTEFATTI`: `BOZZA -> CALCOLATA`
- `INVIA_AL_CLIENTE`: `CALCOLATA -> IN_REVISIONE_CLIENTE`
- `CONFERMA_CLIENTE`: `IN_REVISIONE_CLIENTE -> CONFERMATA`
- `SEGNA_INVIATA_SPID_CLIENTE`: `CONFERMATA -> INVIATA`
- `REGISTRA_ESITO_ADM`: `INVIATA -> RICEVUTA_OK`

Test:

- `.venv/bin/python motore-dogane/test_calcolo.py` -> `11 passed`.
- `.venv/bin/python -m pytest -q tests/test_state_machine.py` -> `4 passed`,
  `1 warning` Starlette/TestClient non bloccante.
- `.venv/bin/python -m pytest -q tests` -> `28 passed`, `1 warning`
  Starlette/TestClient non bloccante.
- `.venv/bin/python -m compileall -q backend motore-dogane` -> ok.

Validazione XML:

- Nessuna regressione Fase 3: l'annuale 45 kW resta validato contro
  `EnergiaElettrica_2021.xsd`.
- Il semestrale 2026 resta provvisorio e non validato contro XSD 2021.
- I casi sotto soglia restano senza XML accise spurio.

Domande aperte / gap:

- XSD semestrale 2026 da recuperare da Area Riservata ADM o da inDogana.
- Conferma doganalista sui punti tecnici annotati nei riferimenti ADM.
- Trasmissione S2S reale non attivata senza credenziali, delega, firma e
  formato ricevute.

## Correzione fiscale ADM post Fase 4

Stato: completata.

Fonte applicata:

- `VIVERGIA-PARAMETRI-FISCALI-REALI-ADM.md`.
- Cache locale ADM in `backend/riferimenti-adm/`, inclusi riferimenti
  semestrale 2026 e circolare/chiarimenti ADM 20/2026 del 31/07/2026.

Cosa e' cambiato:

- Aggiunti due regimi fiscali: `rinnovabili_uso_esente` e `assoggettato`.
- Aggiunto `regime_fiscale` su `Impianto` e `Dichiarazione`.
- Default API: impianto `tipo=FV` con potenza `>20 kW` ->
  `rinnovabili_uso_esente`.
- La dichiarazione congela il regime fiscale al momento della creazione.
- FV rinnovabili uso esente:
  - accisa `0`;
  - diritto licenza non inserito come dovuto;
  - autoconsumo calcolato per differenza `prodotta - ceduta`;
  - XML annuale validato con soli quadri `A/G`;
  - niente quadro `L`, niente `M/P` con imposta.
- Assoggettato:
  - percorso mantenuto;
  - logica accisa attuale preservata con aliquota parametrica `12.50 EUR/MWh`;
  - XML annuale con `A/G/M/P/Q`;
  - regressione `187.88/187.88` con diritto licenza separato.
- Sotto soglia `<=20 kW`: resta `sotto_soglia_non_dovuta`, senza XML accise.
- Codice ditta seed adeguato al formato reale `AAE12345C`: `TOE45000C` per
  assoggettato e `TOE45001D` per FV esente.
- Semestrale 2026 resta provvisorio, senza XSD pubblico dedicato.
- Area cliente e intake aggiornati per parlare di compliance/adempimento, non
  di imposta da pagare nel caso FV esente.

Test:

- `.venv/bin/python motore-dogane/test_calcolo.py` -> `12 passed`.
- `.venv/bin/python -m pytest -q tests` -> `30 passed`, `1 warning`
  Starlette/TestClient non bloccante.
- `.venv/bin/python -m compileall -q backend motore-dogane` -> ok.

XML FV esente di esempio:

- `storage/esempi/fv-esente-45kw-annuale-adm-2021.xml`.
- Validazione contro `EnergiaElettrica_2021.xsd`: si'.
- Quadri presenti: `A/G`.
- Accisa: `0.00`.

Domande aperte / gap:

- Diritto licenza `23.24 EUR`: resta `DA_VERIFICARE` e non e' dovuto nel caso
  FV finche' non confermato.
- Mapping puntuale `CodCat`, codici attivita' su casi misti/non standard e
  riepiloghi da validare col doganalista.
- XSD semestrale 2026 da Area Riservata ADM o inDogana.

## FASE 5 - Area cliente + flusso SPID pulito

Stato: completata.

Cosa e' cambiato:

- `area-clienti.html` usa solo API reali: login `/auth/login`, dashboard
  `/clienti/{id}/dashboard`, calcolo, invio al cliente, conferma, upload
  ricevuta ed esito.
- Separazione UI dei ruoli:
  - operatore: prepara esplicitamente (`BOZZA/BLOCCATA/CALCOLATA` ->
    `CALCOLATA` -> `IN_REVISIONE_CLIENTE`);
  - cliente: apre solo pratiche in revisione/confermate/inviate, conferma,
    carica ricevuta SPID/PUDM e registra esito ADM.
- Messaggio FV aggiornato secondo §8 di
  `VIVERGIA-PARAMETRI-FISCALI-REALI-ADM.md`: accisa dovuta `0 EUR`, ma
  enfasi su `ADEMPIMENTO OBBLIGATORIO`, scadenza e dichiarazione gestita nei
  termini.
- Dal 2026 la UI evidenzia la scadenza semestrale:
  `SEM1 -> 30/09/2026`, `SEM2 -> 31/03/anno successivo`.
- Aggiunti selettori stabili `data-testid` per smoke test UI.
- Aggiunti test ruolo/flusso cliente e contratto statico UI.

Percorso verificato:

`operatore prepara -> cliente conferma -> cliente carica ricevuta SPID/PUDM -> cliente registra esito -> RICEVUTA_OK`

Test:

- `.venv/bin/python motore-dogane/test_calcolo.py` -> `12 passed`.
- `.venv/bin/python -m pytest -q tests` -> `34 passed`, `1 warning`
  Starlette/TestClient non bloccante.
- `.venv/bin/python -m compileall -q backend motore-dogane` -> ok.
- `node --check` sullo script estratto da `area-clienti.html` -> ok.

Smoke UI:

- Server locale avviato su `127.0.0.1:8765`.
- Pratica di prova browser: `dichiarazione_id=11`, `SEM1 2026`, FV esente.
- Chrome UI verificata:
  - login operatore;
  - click `Prepara e invia al cliente`;
  - passaggio a `IN_REVISIONE_CLIENTE`;
  - login cliente;
  - messaggio visibile `ADEMPIMENTO OBBLIGATORIO`;
  - scadenza visibile `SCADENZA 30/09/2026`;
  - accisa visibile `0 EUR`;
  - conferma cliente.
- Limite tecnico dello smoke visuale: Chrome ha bloccato il file upload del
  test perche' l'estensione non ha `Allow access to file URLs`; l'upload
  ricevuta e l'esito sono stati quindi verificati via API, poi la UI e' stata
  ricaricata e ha mostrato `RICEVUTA_OK`, protocollo `ADM-BROWSER-001` e
  nessuna pratica pendente.

Domande aperte / gap:

- Per smoke UI completamente automatico con upload file: abilitare in Chrome
  `Allow access to file URLs` sull'estensione ChatGPT oppure installare un
  runner Playwright/Selenium locale nel progetto.
- Nessuna trasmissione S2S reale: resta Fase 6/7 con credenziali e documenti
  inDogana/ADM.

## FASE 6 - Adapter trasmissione predisposto, non acceso

Stato: completata.

Cosa e' cambiato:

- `backend/adapters/indogana.py` espone l'interfaccia `InDoganaAdapter`.
- Implementazione default `InvioManualeSPID`:
  - non trasmette;
  - genera un pacchetto ZIP con PDF, XML, `ISTRUZIONI_INVIO_SPID_PUDM.txt` e
    `manifest.json`;
  - ritorna esito `DA_INVIARE_CLIENTE` con `trasmesso=False`.
- Implementazione `AdmWebServiceS2S`:
  - resta stub;
  - `trasmetti()` e `prepara_pacchetto()` sollevano `NotImplementedError`;
  - messaggio esplicito: mancano endpoint, autenticazione, credenziali,
    certificato, firma XAdES-BES, delega e ricevute.
- `adapter_for_channel()` seleziona:
  - `spid_cliente`/`manuale` -> `InvioManualeSPID`;
  - `s2s` -> `AdmWebServiceS2S`.
- `CANALE_INVIO` in config normalizza `manuale` su `spid_cliente`; default
  locale invariato: `spid_cliente`.
- Nuovo endpoint API:
  `POST /dichiarazioni/{id}/pacchetto-spid`, disponibile solo dopo
  `IN_REVISIONE_CLIENTE` e solo sul canale manuale cliente.
- `area-clienti.html` mostra il download `Pacchetto SPID` accanto a PDF/XML.

Percorso verificato:

- Manuale: pratica in revisione -> pacchetto ZIP generato -> audit
  `PREPARA_PACCHETTO_SPID` -> nessun cambio stato.
- S2S: pratica `CONFERMATA` con canale `s2s` -> `/trasmetti` risponde `501`
  -> stato resta `CONFERMATA` -> nessuna trasmissione reale.

Test:

- `.venv/bin/python -m pytest -q tests/test_adapter_trasmissione.py` ->
  `4 passed`.
- `.venv/bin/python motore-dogane/test_calcolo.py` -> `12 passed`.
- `.venv/bin/python -m pytest -q tests` -> `38 passed`, `1 warning`
  Starlette/TestClient non bloccante.
- `.venv/bin/python -m compileall -q backend motore-dogane` -> ok.
- `node --check` sullo script estratto da `area-clienti.html` -> ok.

Domande aperte / gap:

- Fase 7 richiede credenziali sandbox, certificato, endpoint, autenticazione,
  firma XAdES-BES, delega, formato ricevute/webhook o polling e XSD/struttura
  ADM/inDogana confermata. Prima di allora il canale S2S non invia nulla.
