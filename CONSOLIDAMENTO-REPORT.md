# Consolidamento portale Vivergia

Data verifica: 2026-08-06.

## Suite

```text
182 passed, 2 warnings in 66.74s
```

I due warning sono deprecazioni di `httpx`/Starlette e Pillow. Nessun test resta appeso. I test edilizi Fase 2 passano singolarmente e la suite completa arriva al 100%.

## Runtime

- `backend.app:app` avviato con Uvicorn su `127.0.0.1:8877`.
- `GET /portal/login`: 200.
- Dopo login operatore: `GET /portal/dogane`, `/portal/ape`, `/portal/edilizia`, `/portal/fv`, `/portal/pnrr`: tutti 200.
- POST dei cinque wizard: APE, Edilizia, FV e PNRR 200; Dogane 303 verso il dettaglio e dettaglio 200.
- Ogni output controllato contiene watermark `BOZZA DA VALIDARE` e label `Preparato da AI`.
- Docker non è installato sul Mac: `docker-compose up` non è stato eseguito. Il file `docker-compose.yml` richiede Postgres 16.

## Smoke funzionale

- Copilot: risposta 200 con citazione dal ruleset Torino.
- OCR foto: Tesseract 5.5.3 + Poppler 26.08.0 + lingua `ita`; estratti POD e potenza.
- Provenienza OCR: `OCR_LOCALE_DA_VERIFICARE`; i campi non vengono considerati definitivi.
- Bologna: `TS_NA` con indice proposto `5.01 mc/mq` produce `SUPERA_LIMITE`; la fonte numerica resta `VER_DA_CONFERMARE_PUG_VAR2`.
- Nessun browser headless disponibile; verifica eseguita via HTTP autenticato, nessuno screenshot PNG prodotto.

## Paletti

- M1: rispettato nei percorsi verificati; dati mancanti o limiti non consolidati restano `VER`.
- M3: rispettato; watermark, supervisione e firma/invio umano sono mantenuti. S2S inDogana resta stub.
- M7: rispettato nel portale; motori, OCR, regole e provider AI restano server-side.
- AI Act: output Copilot e wizard espongono `Preparato da AI · DA VALIDARE`.

## Stub e gap

- Provider AI reale: stub deterministico, con innesto astratto.
- Trasmissione S2S inDogana: non attiva, mancano credenziali e specifiche operative.
- Postgres/Docker: configurati ma non verificabili su questo Mac senza Docker Desktop.
- Screenshot browser: da eseguire in ambiente con Chromium/Playwright.
