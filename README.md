# Vivergia

Stato aggiornato: 2026-08-01 18:06 CEST.

## Dogane mini-app reale

Percorso:

```bash
cd /Users/lorisflorio/Documents/Vivergia
.venv/bin/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Link locali:

- Area cliente: `http://127.0.0.1:8000/area-clienti.html`
- Intake Dogane: `http://127.0.0.1:8000/beachhead-dogane.html`
- API docs: `http://127.0.0.1:8000/docs`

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
- Adapter inDogana S2S pronto come interfaccia, ma non attivato.
- Fase 1 ADM: riferimenti pubblici scaricati in cache locale ignorata da git,
  XSD pubblico ADM 2024 copiato in `backend/schema/`, validatore XML aggiunto.

Verifica:

```bash
.venv/bin/python motore-dogane/test_calcolo.py
.venv/bin/python -m pytest -q tests
```

Ultimo esito: motore `11 passed`; suite completa `20 passed`.

Ambiente locale:

- Python: `.venv` con Python `3.11.15`.
- Dipendenze Python installate da `backend/requirements.txt`.
- Dipendenze native PDF: `pango/glib/cairo` installate con Homebrew per
  WeasyPrint.

## ADM / XSD

- Schema tracciato nel repo: `backend/schema/EnergiaElettrica.xsd`.
- Fonte pubblica verificata: ZIP ADM 2024 con `EnergiaElettrica_2021.xsd`.
- I riferimenti semestrali 2026 sono pubblici, ma senza XSD pubblico trovato.
- ADM indica che la documentazione tecnica successiva al 2024 e' in Area
  Riservata/Toolbox: serve accesso operatore per confermare lo schema piu'
  recente.
- L'XML generato oggi da Vivergia resta `bozza-vivergia-0.2`; la conversione a
  XML ADM valido e' lavoro della Fase 3.

## Blocchi esterni non inventabili

- Documentazione API inDogana, sandbox e autenticazione.
- Conferma schema ADM piu' recente via Area Riservata/Toolbox.
- Firma XAdES-BES, delega, formato ricevute, webhook/polling.
- Conferma doganalista su aliquota, diritto licenza ed esenzione FV.
- 1-2 dichiarazioni reali di officine `>20 kW` per taratura.

## Nota git

Repository git inizializzato nella cartella Vivergia, senza remote. Primo commit
baseline: `9e494dd` (`baseline software Dogane`). Prima del commit sono stati
verificati staging e file tracciati: PDF, pratiche, DB, storage e segreti non
risultano versionati.
