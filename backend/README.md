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
  - default: `spid_cliente`, nessuna trasmissione automatica;
  - `s2s`: stub `NotImplementedError` finche' non arrivano API/sandbox/XSD/firma.

## Regola legale

Vivergia prepara su delega. Il cliente resta il dichiarante, rivede, conferma e
invia con il proprio SPID/PUDM. Vivergia non firma nulla e non gestisce lo SPID
del cliente.

## Setup

```bash
cd /Users/lorisflorio/Documents/Vivergia
/opt/homebrew/bin/python3.11 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Per PDF WeasyPrint su macOS sono presenti anche le librerie native Homebrew
`pango/glib/cairo`. Se il Mac e' nuovo, installarle con:

```bash
/opt/homebrew/bin/brew install pango
```

Apri:

- `http://127.0.0.1:8000/area-clienti.html`
- `http://127.0.0.1:8000/beachhead-dogane.html`
- `http://127.0.0.1:8000/docs`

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

- 11 test motore/calcolo.
- Auth obbligatoria sugli endpoint protetti.
- Login token Bearer.
- Intake Dogane end-to-end con PDF/XML scaricabili.
- Upload ricevuta PUDM/ADM con avanzamento a `INVIATA`.
- CRUD titolare operatore.
- Flusso completo SPID cliente:
  `BOZZA -> CALCOLATA -> IN_REVISIONE_CLIENTE -> CONFERMATA -> INVIATA -> RICEVUTA_OK`.
- Blocco dati incoerenti: `immessa > prodotta` non genera PDF/XML.
- Sotto soglia: impianto `<=20 kW` gestito senza accisa.

Ultima verifica:

- `.venv/bin/python motore-dogane/test_calcolo.py` -> `11 passed`
- `.venv/bin/python -m pytest -q tests` -> `17 passed`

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

Valori attuali, non definitivi:

- `ALIQUOTA_ACCISA_EUR_MWH = 12.50`
- `DIRITTO_LICENZA_ANNUO_EUR = 23.24`
- `ESENZIONE_AUTOCONSUMO_KWH = 0.0`

Non usare questi valori come go-live senza conferma del doganalista.

## Dati mancanti

- Documentazione API inDogana.
- Sandbox e autenticazione inDogana.
- XSD ADM ufficiale `EnergiaElettrica.xsd`.
- Firma XAdES-BES e gestione delega.
- Ricevute: formato, webhook o polling.
- Conferma doganalista su aliquota, diritto licenza, esenzione autoconsumo FV.
- 1-2 dichiarazioni reali >20 kW per taratura.

## Nota git

La cartella `/Users/lorisflorio/Documents/Vivergia` non risulta attualmente un
repository git. Per questo non sono stati creati commit automatici: inizializzare
un repo qui includerebbe molti PDF e documenti potenzialmente sensibili. Prima
di creare il repo conviene decidere `.gitignore` e perimetro dei file versionati.
