# VIVERGIA — Specifica di build: slice "Dogane" (mini-app reale)
_Brief operativo da eseguire in terminale (Claude Code / Codex). Obiettivo: trasformare la demo Dogane in un'applicazione vera, end-to-end, che fa cassa per prima ed è legalmente pulita senza attendere sblocchi esterni._

## 0. Come usare questo brief
1. Prima di scrivere codice, leggi (sono già nel repo/Drive Vivergia):
   - `VIVERGIA-REGOLE.md` (le 7 regole ferme)
   - `VIVERGIA-CODEX-CONTEXT.md` (stato, vincoli, dati mancanti)
   - `INTEGRAZIONE-DOGANA-INSUN-VIVERGIA.md` (adapter sostituibili, stati pratica)
   - `VIVERGIA-PARAMETRI-FISCALI-REALI-ADM.md` (regime fiscale reale: FV esente)
   - il codice esistente in `motore-dogane/`
2. **Riusa il motore esistente**: NON riscrivere il calcolo. Il backend è un guscio attorno a `motore-dogane`.
3. Repo git unico, un commit per step, test verdi prima di procedere.

## 1. Obiettivo e principio
Costruire il modulo Dogane come applicazione reale: intake dati → calcolo (motore) → PDF/XML → area cliente → conferma → invio → ricevuta, con audit trail.
Principio legale: **il cliente resta il dichiarante**. Vivergia prepara su delega; il cliente rivede, conferma e **invia con il proprio SPID** sul PUDM. L'invio S2S verso inDogana è un secondo canale, dietro adapter, da attivare quando arrivano credenziali.

## 2. Regole non negoziabili
- Vivergia è software, non studio tecnico: non firma, non emette parcelle.
- Dogane = Regime B amministrativo: nessuna firma d'albo.
- Parametri fiscali **parametrici**, mai hardcoded (`parametri_fiscali.py`, PLACEHOLDER dove non confermati).
- Arrotondamenti fiscali: `Decimal` `ROUND_HALF_UP`.
- Nessun invio senza **conferma umana** del cliente.
- Audit trail su ogni cambio di stato.
- Nessuna percentuale.

## 3. Modello dati (entità principali)
- Utente(id, email, ruolo[cliente|operatore], hash_pw, titolare_id?)
- Titolare(id, denominazione, cf_piva, codice_ditta_adm, sede, referente, email)
- Impianto(id, titolare_id, POD, potenza_kw, fonte, tipo_officina/regime, ubicazione, data_attivazione, officina_elettrica)
- Contatore(id, impianto_id, matricola, tipo, note)
- LetturaMese(id, dichiarazione_id, mese[1-12], prodotta_kwh, immessa_kwh)
- Dichiarazione(id, titolare_id, impianto_id, anno_imposta, periodo[ANNO|SEM1|SEM2], regime, acconti_versati_eur, stato, canale_invio, risultato_snapshot, pdf_ref, xml_ref, protocollo_adm, ricevuta_ref, timestamps)
- ValidazioneBloccante(id, dichiarazione_id, tipo, messaggio, risolta)
- AuditEvent(id, entita, entita_id, azione, attore_utente_id, timestamp, payload_json)

## 4. Macchina a stati della Dichiarazione
`BOZZA → CALCOLATA → IN_REVISIONE_CLIENTE → CONFERMATA → INVIATA → RICEVUTA_OK | RICEVUTA_SCARTO`. Trasversali: `BLOCCATA`, `ANNULLATA`. Ogni transizione scrive un AuditEvent. Invio SPID a cura del cliente; S2S dietro adapter.

## 5. API REST (essenziale)
CRUD titolari/impianti/contatori; `POST /dichiarazioni`, `/letture`, `/calcola`, `/invia-al-cliente`, `/conferma`, `/segna-inviata`, `/trasmetti`, `/esito`; `GET /dichiarazioni/{id}` (+pdf/xml/audit); `GET /clienti/{id}/scadenzario`.

## 6. Regime fiscale
Vedi `VIVERGIA-PARAMETRI-FISCALI-REALI-ADM.md`: due regimi (`rinnovabili_uso_esente` → accisa 0, quadri A/G; `assoggettato` → M/P/Q). FV default esente. 2026 = semestrale.

## 7. Test / "fatto"
Motore 11/11 verdi; XML annuale valida contro `EnergiaElettrica_2021.xsd`; FV esente → accisa 0; sotto soglia → non dovuta; percorso stati fino a RICEVUTA_OK con audit; app che parte; README aggiornato.

## 8. Cosa NON fare adesso
Niente S2S reale (solo stub); niente XSD 2026 inventato; niente parametri hardcoded; Vivergia non firma/fattura; non costruire il gestionale installatore.
