# VIVERGIA — Specifica di build: slice "Dogane" (mini-app reale)
_Brief operativo da eseguire in terminale (Claude Code / Codex). Obiettivo: trasformare la demo Dogane in un'applicazione vera, end-to-end, che fa cassa per prima ed è legalmente pulita senza attendere sblocchi esterni._

## 0. Come usare questo brief
1. Prima di scrivere codice, leggi (sono già nel repo/Drive Vivergia):
   - `VIVERGIA-REGOLE.md` (le 7 regole ferme)
   - `VIVERGIA-CODEX-CONTEXT.md` (stato, vincoli, dati mancanti)
   - `VIVERGIA-PARAMETRI-FISCALI-REALI-ADM.md` (correzione fiscale FV esente / assoggettato)
   - `INTEGRAZIONE-DOGANA-INSUN-VIVERGIA.md` (adapter sostituibili, stati pratica)
   - il codice esistente in `motore-dogane/` (`modello.py`, `calcolo.py`, `genera.py`, `test_calcolo.py`)
2. **Riusa il motore esistente**: NON riscrivere il calcolo. Il backend è un guscio attorno a `motore-dogane`.
3. Repo git unico, un commit per step, test verdi prima di procedere.

## 1. Obiettivo e principio
Costruire il modulo Dogane come applicazione reale: intake dati → calcolo (motore esistente) → PDF/XML → area cliente → conferma → invio → ricevuta, con audit trail.
Principio legale di partenza: **il cliente resta il dichiarante**. Vivergia prepara su delega; il cliente rivede, conferma e **invia con il proprio SPID** sul PUDM. L'invio automatico S2S verso inDogana è un secondo canale, dietro adapter, da attivare quando arrivano credenziali e documentazione.

## 2. Regole non negoziabili
- Vivergia è software, non studio tecnico: non firma, non emette parcelle.
- Dogane = Regime B amministrativo: nessuna firma d'albo richiesta.
- Parametri fiscali e regimi (`rinnovabili_uso_esente`, `assoggettato`) **parametrici**, mai hardcoded: unica fonte in `parametri_fiscali.py`. FV >20 kW default `rinnovabili_uso_esente`; il diritto licenza resta `DA_VERIFICARE` fino a conferma del doganalista.
- Arrotondamenti fiscali: `Decimal` con `ROUND_HALF_UP` (già così nel motore).
- Nessun invio senza **conferma umana** esplicita del cliente.
- Audit trail su ogni cambio di stato e ogni azione con effetto.
- Nessuna percentuale, da nessuna parte.

## 3. Cosa esiste già (riusa, non rifare)
`motore-dogane/`:
- `modello.py`: dataclass `Titolare`, `Impianto`, `Contatore`, `MeseEnergia`, `Dichiarazione` (con `periodo` ∈ {ANNO, SEM1, SEM2} e `acconti_versati_eur`), e `Dichiarazione.valida()` (soglia 20 kW, coerenza mesi/periodo, immessa ≤ prodotta).
- `calcolo.py`: `calcola(d, aliquota=12.50, quota_esente_kwh=0.0, diritto_licenza_eur=None) -> RisultatoCalcolo` (autoconsumo, regime fiscale, assoggettata, accisa, diritto licenza informativo separato, acconti, saldo = accisa - acconti, quadri A/G per FV esente e A/G/M/P/Q per assoggettato, proprietà `a_debito`).
- `genera.py`: `genera_xml(...)` annuale ADM `EnergiaElettrica_2021.xsd`
  tramite backend, semestrale 2026 provvisorio etichettato + `genera_pdf(...)`
  (weasyprint).
- `test_calcolo.py`: 12 test verdi. Mantienili verdi.

## 4. Stack (proposto, adattabile)
- Backend: **Python 3.11 + FastAPI**, con `motore-dogane` importato come package. Crea il backend in una nuova cartella `backend/` accanto a `motore-dogane/`, stesso repo.
- DB: **SQLite** in dev, schema pronto per Postgres in prod. ORM: SQLModel o SQLAlchemy.
- Auth: standard, ruoli `cliente` e `operatore`; password con hashing (argon2/bcrypt) o link magico. Vivergia non gestisce mai lo SPID del cliente.
- Frontend: riusa `area-clienti.html` e `beachhead-dogane.html` agganciandoli all'API JSON (sostituisci i dati finti con fetch reali).
- File PDF/XML su storage locale in dev (cartella `storage/`), dietro un'interfaccia astratta.

## 5. Modello dati (entità principali)
- **Utente**(id, email, ruolo[cliente|operatore], hash_pw, titolare_id?)
- **Titolare**(id, denominazione, cf_piva, codice_ditta_adm, sede, referente, email) — intestatario della licenza officina.
- **Impianto**(id, titolare_id, POD, potenza_kw, tipo, regime_fiscale[rinnovabili_uso_esente|assoggettato], ubicazione, data_attivazione, officina_elettrica[bool])
- **Contatore**(id, impianto_id, matricola, tipo[M1|M2|generale], note)
- **LetturaMese**(id, dichiarazione_id, mese[1-12], prodotta_kwh, immessa_kwh) — autoconsumo derivato = prodotta − immessa.
- **Dichiarazione**(id, titolare_id, impianto_id, anno_imposta, periodo[ANNO|SEM1|SEM2], regime_fiscale[rinnovabili_uso_esente|assoggettato], acconti_versati_eur, stato, canale_invio[spid_cliente|s2s], risultato_snapshot[json], pdf_ref, xml_ref, protocollo_adm, ricevuta_ref, created_at, updated_at)
- **ValidazioneBloccante**(id, dichiarazione_id, tipo, messaggio, risolta[bool]) — per lo stato BLOCCATA (dati mancanti, incoerenze).
- **AuditEvent**(id, entita, entita_id, azione, attore_utente_id, timestamp, payload_json)

`risultato_snapshot` congela l'output del motore (accisa, diritto, saldo, quadri) al momento del calcolo: la dichiarazione resta storicizzata anche se i parametri cambiano.

## 6. Macchina a stati della Dichiarazione
Stati: `BOZZA → CALCOLATA → IN_REVISIONE_CLIENTE → CONFERMATA → INVIATA → RICEVUTA_OK | RICEVUTA_SCARTO`. Trasversali: `BLOCCATA` (se esistono ValidazioneBloccante non risolte) e `ANNULLATA`.
Transizioni (chi → cosa):
- BOZZA→CALCOLATA: operatore lancia il calcolo (se `valida()` KO → BLOCCATA). Genera PDF/XML draft.
- CALCOLATA→IN_REVISIONE_CLIENTE: operatore invia al cliente per revisione.
- IN_REVISIONE_CLIENTE→CONFERMATA: **cliente** conferma i dati (azione tracciata).
- CONFERMATA→INVIATA:
  - canale `spid_cliente`: il cliente scarica PDF/XML, invia sul PUDM col proprio SPID, poi segna "inviata" e carica la **ricevuta**.
  - canale `s2s`: l'adapter inDogana trasmette (solo quando abilitato).
- INVIATA→RICEVUTA_OK/RICEVUTA_SCARTO: da ricevuta ADM (manuale ora; webhook/polling con S2S dopo).
Ogni transizione scrive un AuditEvent.

## 7. Flusso legale pulito + adapter inDogana
```python
class InDoganaAdapter(Protocol):
    def trasmetti(self, xml: bytes, meta: DichiarazioneMeta) -> EsitoTrasmissione: ...
    def stato(self, id_trasmissione: str) -> StatoTrasmissione: ...
```
Due implementazioni:
- `InvioManualeSPID` (default ORA): non trasmette; prepara il pacchetto (PDF + XML + istruzioni) per l'invio del cliente via SPID. `trasmetti()` ritorna "da inviare a cura del cliente".
- `InDoganaS2S` (stub): solleva `NotImplementedError` finché non abbiamo endpoint, autenticazione, formato XML (XSD ADM), firma XAdES-BES, gestione delega e ricevuta. Selezione via config `CANALE_INVIO`.

inDogana ha **confermato l'esistenza dell'API**: progetta l'interfaccia API-first verso di loro, ma non implementare la trasmissione reale finché non arriva la documentazione (§14).

## 8. API REST (essenziale)
- Titolari / Impianti / Contatori: CRUD basilare.
- `POST /dichiarazioni` → crea BOZZA
- `POST /dichiarazioni/{id}/letture` → inserisci/aggiorna letture mensili
- `POST /dichiarazioni/{id}/calcola` → valida + motore + snapshot + PDF/XML (→ CALCOLATA o BLOCCATA)
- `POST /dichiarazioni/{id}/invia-al-cliente` → IN_REVISIONE_CLIENTE
- `POST /dichiarazioni/{id}/conferma` (ruolo cliente) → CONFERMATA
- `POST /dichiarazioni/{id}/segna-inviata` (ruolo cliente, canale spid) + upload ricevuta → INVIATA
- `POST /dichiarazioni/{id}/trasmetti` (canale s2s, dietro adapter) → INVIATA
- `POST /dichiarazioni/{id}/esito` → RICEVUTA_OK/SCARTO
- `GET /dichiarazioni/{id}` (dettaglio + snapshot), `GET .../pdf`, `GET .../xml`, `GET .../audit`
- `GET /clienti/{id}/scadenzario` (annuale 31/03; semestrale 30/09/2026)

## 9. Parametri fiscali (config unica, placeholder)
`parametri_fiscali.py`:
```python
# PLACEHOLDER / DA VERIFICARE — confermare con doganalista prima del go-live
REGIME_FISCALE_RINNOVABILI_USO_ESENTE = "rinnovabili_uso_esente"
REGIME_FISCALE_ASSOGGETTATO = "assoggettato"
REGIME_FISCALE_DEFAULT_FV = REGIME_FISCALE_RINNOVABILI_USO_ESENTE
ALIQUOTA_ACCISA_EUR_MWH = 12.50
DIRITTO_LICENZA_ANNUO_EUR = 23.24  # DA_VERIFICARE, non dovuto nel caso FV esente
ESENZIONE_AUTOCONSUMO_KWH = 0.0
```
Il motore prende i parametri da qui; nessun valore fiscale hardcoded altrove. Mostra in dichiarazione la nota "parametri provvisori / DA VERIFICARE" finché non confermati. Per `rinnovabili_uso_esente` FV: accisa `0`, diritto non inserito come dovuto, quadri A/G, autoconsumo per differenza prodotta-ceduta. Per `assoggettato`: resta la logica M/P/Q con aliquota `0,0125 €/kWh`.

## 10. Frontend
Riusa `area-clienti.html` come area cliente reale: dashboard (impianto + "DA FARE ORA" con scadenza), apertura dichiarazione (3 step: dati → calcolo → conferma), archivio. Sostituisci l'oggetto `pratiche` finto con chiamate all'API. Mostra sempre saldo a debito/credito e la nota parametri provvisori.

## 11. Audit trail
Ogni azione con effetto (calcolo, invio al cliente, conferma, invio, esito) scrive un AuditEvent con attore, timestamp, stato prima/dopo. Esposto in `GET /dichiarazioni/{id}/audit`.

## 12. Test / criteri di "fatto"
- I 12 test del motore restano verdi.
- Test FV rinnovabili uso esente >20 kW: accisa `0`, diritto `0`, quadri A/G, nessun M/P con imposta.
- Test macchina a stati: una dichiarazione percorre BOZZA→…→INVIATA(spid)→RICEVUTA_OK con audit completo.
- Test "sotto soglia": impianto ≤20 kW → nessuna accisa dovuta, gestito senza errori (usa le 6 fixture reali residenziali in `schemi-tecnici-ingegnere/pdf-da-whatsapp-reali/`).
- Test "blocco": dati incoerenti (es. immessa>prodotta) → stato BLOCCATA, non calcola.
- App che parte (`uvicorn`), area-clienti agganciata, PDF/XML generati e scaricabili.
- README con setup, stato reale e placeholder.

## 13. Cosa NON fare adesso
- Non implementare la trasmissione S2S reale (solo stub + interfaccia).
- Non inventare l'XSD ADM: usa `EnergiaElettrica_2021.xsd` per l'annuale; semestrale 2026 resta provvisorio finché non arriva lo schema ufficiale.
- Non hardcodare parametri fiscali.
- Non far firmare né fatturare nulla a Vivergia.
- Non costruire il gestionale installatore (fase successiva).

## 14. Input esterni da richiedere (in parallelo, non bloccano l'avvio)
- inDogana: documentazione API, sandbox, autenticazione, formato XML/XSD, firma XAdES-BES, gestione delega, ricevuta (webhook/polling).
- Doganalista: conferma aliquota/diritto/esenzione + XSD ADM ufficiale
  versionato corrente. Stato attuale: `EnergiaElettrica_2021.xsd` via
  `XSD_CORRENTE`; XSD semestrale 2026 da recuperare da Area Riservata ADM o
  inDogana.
- 1-2 dichiarazioni reali di officine >20 kW per taratura del motore.
