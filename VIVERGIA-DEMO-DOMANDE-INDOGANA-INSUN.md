# Domande per le demo — inDogana + Insun
_Da tenere aperto durante le demo (anche domani mattina). Riprende l'email tecnica inDogana e il brief Insun, con davanti la domanda-chiave: **cosa serve per la demo e per il collegamento**._

## ★ MENTRE TE LA MOSTRANO (come guardare la demo)
Ti faranno vedere il loro prodotto, e sarà bello. Ma la bellezza dell'interfaccia **non è ciò che ci serve**: a noi il motore serve **headless, dietro Vivergia**. Mentre guardi, tieni in testa UNA domanda e falla quando mostrano l'azione centrale:
> **«Tutto questo che mi mostri a mano — si fa via API, senza toccare la vostra interfaccia?»**
- **inDogana:** quando mostrano l'**invio al PUDM** e la **ricevuta**, chiedi se si fa **server-to-server via API** e se gestiscono **tanti codici ditta / deleghe** sotto un unico account.
- **Insun:** quando mostrano la generazione dell'**unifilare/layout**, chiedi se si genera **via API dai dati** o si **disegna a mano**, e se esce **depositabile conforme CEI** così com'è.

Se la risposta è «solo a mano, sulla nostra interfaccia» → l'integrazione è debole: chiedi la **roadmap API** e i tempi, e teniamo aperte le alternative. **È questo che decide, non la grafica.**

## ★ DA CHIEDERE SUBITO A ENTRAMBI (le due domande di Loris)
1. **Per la DEMO:** cosa vi serve da noi per farla? (un caso reale? i dati di un impianto? un accesso/credenziali di prova? un ambiente demo?)
2. **Per il COLLEGAMENTO (integrazione nel nostro portale):** cosa serve esattamente — **API/endpoint, documentazione, ambiente di test/sandbox, credenziali/autenticazione** — chi fa cosa, e **in quanto tempo** si fa una prima prova d'integrazione (proof-of-concept)?

---

## ① inDogana — trasmissione Dogane
**Requisiti demo:** con quale caso la vediamo? Serve un **codice ditta di prova**, un titolare con delega, un accesso al **PUDM in sandbox**?
**Requisiti collegamento:** ci date accesso **S2S**? Endpoint (anagrafica/codice ditta, caricamento dati, invio al PUDM, ricevuta/esito)? Documentazione (**OpenAPI/WSDL**)? Ambiente di test? Autenticazione e limiti di volume?

**Le 6 domande che decidono (dall'email tecnica):**
1. **API (REST/SOAP) o SDK** per integrare il motore in un applicativo terzo? Endpoint principali?
2. Flusso **interamente server-to-server**, senza la vostra interfaccia grafica?
3. **Documentazione + sandbox**: disponibili? A quali condizioni (anche NDA)?
4. **Input**: accettate un **XML conforme al tracciato ADM versionato** o un vostro formato? Specifiche del payload? Per Vivergia oggi lo schema pubblico corrente e' `EnergiaElettrica_2021.xsd`; serve conferma/XSD semestrale 2026.
5. **Autenticazione** (API key/OAuth2/mTLS) e limiti di volume/rate?
6. Ricevuta/esito: **webhook/callback o polling**?

**Delega e certificati:** ogni titolare ci inserisce come **delegato** sul PUDM (invio a suo nome)? Certificato **unico** per noi intermediario o **uno per codice ditta**? La firma **XAdES-BES** chi la applica?
**Copertura:** **annuale + semestrale 2026 + licenza officina**, tutte via API? Il **calcolo accisa** lo fate voi o lo forniamo noi (noi ce l'abbiamo già, testato)?
**Prezzo:** licenza **OEM/partner/white-label**? Modello (canone, a codice ditta / pacchetti da 5, a transazione)? Ordine di grandezza per **~150-200 codici ditta**?

---

## ② Insun — motore disegni CEI
**Requisiti demo:** teniamo aperti i **PDF Segrate** (119 kWp: unifilare, layout, BOM, strutture). Con quale caso reale la vediamo? Cosa vi serve da noi?
**Requisiti collegamento:** **API REST / SDK / batch**? **Modulare** (solo il modulo disegni)? **Multi-tenant**? Formati input/output (**PDF/DWG**)? Ambiente di test? Tempi per una prova d'integrazione?

**Le 4 domande che decidono (dal brief):**
1. **API/batch**: dati impianto → **unifilare / layout / PDF / DWG**, senza lavorare a mano sull'interfaccia?
2. **Modulare**: prendiamo **solo il modulo disegni** nel nostro portale? Differenza **FULL vs MODULARE**?
3. **Prezzo a volume** (scende col volume, non fisso a postazione)? Impegno minimo?
4. **Topologie**: BT (CEI 0-21) e MT (0-16)? Accumulo? PdC/colonnine? Mono/trifase? Fin dove arriva, **dove si ferma**?

**Supporto:** output **depositabili conformi CEI** o serve rilavorazione? Calcola **SPI/DDI, protezioni, sezioni cavi, cadute**? Chi **allinea le norme CEI** quando cambiano? **Referenze** / pratiche già accettate dai distributori?
**White-label:** output col **marchio Vivergia**? La relazione con l'installatore resta **nostra**? **Esclusive/vincoli**?

---

## CHIUDI OGNI DEMO CON (sempre)
1. Un **contatto tecnico** (dev-to-dev) per una prova d'integrazione su un nostro caso reale.
2. Un **ambiente di test/sandbox** con credenziali.
3. Un **preventivo scritto** (a volume / a pacchetti).
4. La **data del passo successivo**.

_Con i fornitori le carte restano coperte: ci presentiamo come **canale a volume**, non sveliamo marketplace, firmatari, numeri esatti, corsia finanziamento._
