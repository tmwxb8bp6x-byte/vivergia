# Vivergia - Runbook Dogane: stato fasi

Ultimo aggiornamento: 2026-08-01 18:28 CEST.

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
  - 1 caso sintetico >20 kW annuale: `SINTETICO - Officina FV 45 kW annuale`,
    `periodo=ANNO`, `potenza_kw=45.0`.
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

## Prossima fase

FASE 3 - Motore agganciato dietro API / XML annuale conforme.

Da iniziare solo dopo ok esplicito di Loris.
