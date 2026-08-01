# Vivergia - Runbook Dogane: stato fasi

Ultimo aggiornamento: 2026-08-01 17:40 CEST.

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

- La cartella non e' un repository git: nessun commit eseguito. Prima di
  inizializzare git serve decidere `.gitignore` e perimetro dei file sensibili.
- Stack DB attuale: SQLAlchemy. Il runbook cita SQLModel, ma la SPEC accetta
  SQLModel o SQLAlchemy; per ora non migrare senza motivo.
- Fase 1 richiede download/verifica fonti ADM pubbliche e possibile login
  operatore ADM se lo schema non e' scaricabile pubblicamente.

## Prossima fase

FASE 1 - Schema ufficiale ADM.

Da iniziare solo dopo ok esplicito di Loris.
