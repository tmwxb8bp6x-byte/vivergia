# VIVERGIA — Runbook A-Z per il terminale (slice Dogane)
_Sequenza di esecuzione + controlli di qualità. Per modello/API/stati segui `VIVERGIA-SPEC-BUILD-SLICE-DOGANE.md`; per il fisco `VIVERGIA-PARAMETRI-FISCALI-REALI-ADM.md`; regole `VIVERGIA-REGOLE.md`._

## Principi (ogni fase)
Piccoli commit; test verdi prima di avanzare; nessun parametro fiscale hardcoded; audit su ogni cambio stato; onestà tecnica (documenta i gap, non inventare); a fine fase mostra cosa è cambiato, test, validazione XML, domande aperte, poi fermati.

## FASE 0 — Orientamento e baseline
Leggi spec, regole, context, parametri-fiscali, codice motore. `python3 motore-dogane/test_calcolo.py` → 11/11. Scaffold `backend/` (FastAPI, SQLAlchemy, weasyprint, xmlschema, pytest). Commit.

## FASE 1 — Schema ufficiale ADM
Scarica i riferimenti in `backend/riferimenti-adm/` (dal Mac; se 403 usa browser/User-Agent). Estrai lo XSD (anche dentro il JAR del software di compilazione). Schema corrente = `EnergiaElettrica_2021.xsd` (nome versionato, costante `XSD_CORRENTE`). Aggiungi validatore XML.

## FASE 2 — Modello dati + DB
Entità SPEC §3 (SQLAlchemy, SQLite dev). Seed: 6 fixture residenziali sotto-soglia + 1 caso >20 kW sintetico ANNUALE. Test.

## FASE 3 — Motore agganciato + XML conforme
`parametri_fiscali.py`; `POST /calcola` → motore → snapshot → PDF + XML conforme → **valida contro XSD**. Cancelli: annuale valida; regressione 187,88/211,12; sotto soglia → non dovuta. **Applica la correzione regime FV esente** (vedi parametri-fiscali).

## FASE 4 — Macchina a stati + audit
Stati/transizioni SPEC §4 con guardie; audit su tutto. Test percorso felice + percorso bloccato.

## FASE 5 — Area cliente + flusso SPID
Auth ruoli; aggancia `area-clienti.html` all'API; flusso prepara → conferma cliente → invio con SPID → ricevuta → esito. Test ruoli + e2e.

## FASE 6 — Adapter trasmissione (predisposto, non acceso)
`InvioManualeSPID` (default) + `AdmWebServiceS2S` (stub, NotImplemented finché mancano credenziali/certificato/XAdES/delega/ricevuta). Config `CANALE_INVIO`.

## FASE 7 — Sandbox ADM (solo con credenziali)
Auth certificato + firma XAdES-BES + invio S2S al sandbox + ricevuta. Prima resta stub.

## Guardrail
Non inventare XSD; niente S2S reale senza credenziali; Vivergia non firma/fattura; niente percentuali; parametri sempre parametrici; non costruire il gestionale installatore.
