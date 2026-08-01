# Vivergia - Runbook Dogane: stato fasi

Ultimo aggiornamento: 2026-08-01 18:06 CEST.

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
  ricostruzione controllata di `EnergiaElettrica.xsd`.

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
- Aggiunto `backend/schema/EnergiaElettrica.xsd` come copia canonica di
  `EnergiaElettrica_2021.xsd`, con i tipi collegati:
  `EE_ComplexTypes_2021.xsd`, `EE_SimpleTypes_2021.xsd`,
  `EEGN_SimpleTypes_2021.xsd`.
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

Commit:

- Chiusura Fase 1: commit `riferimenti e schema ADM`.

## Prossima fase

FASE 2 - Modello dati + DB.

Da iniziare solo dopo ok esplicito di Loris.
