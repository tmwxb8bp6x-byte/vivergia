# VIVERGIA — Specifica di build del gestionale (mappa master, a fette verticali)
### 1 agosto 2026 · trasforma "tutto il gestionale" in una coda ordinata di fette costruibili, ognuna col suo cancello
_Cuce insieme tre documenti già nel Progetto: **VIVERGIA-BUILD-BLOCCHI-CHECKLIST** (la sequenza), **VIVERGIA-CATALOGO-FUNZIONALITA-DIFFERENZIANTI** (i 15 moduli / 100 funzioni), **VIVERGIA-SPEC-BUILD-SLICE-DOGANE** (la prima fetta, già in build). Questo è il file che dice al terminale, sempre, qual è la prossima cosa da costruire e in che ordine._

---

## COS'È QUESTO DOCUMENTO (e cosa NON è)
Non è un nuovo elenco di funzioni — quello è il catalogo delle 100. È la **mappa di costruzione**: prende il gestionale intero e lo taglia in **fette verticali** ordinate, ognuna con input, output e **cancello** di verifica. Il terminale costruisce una fetta alla volta; non passa alla successiva finché il cancello non è passato. Così "creare tutto il gestionale" diventa una coda eseguibile, non un cantiere aperto su venti fronti.

## IL PRINCIPIO (non si negozia — è la regola anti-due-mesi)
- **Fette verticali, non moduli orizzontali.** Non si finisce "l'anagrafica perfetta" e dopo due mesi si scopre che i disegni non tornano. Si prende UNA topologia e la si porta da input a PDF depositabile attraverso tutti i moduli — sottile ma intera — poi la si ispessisce.
- **★ La regola d'oro (il cancello):** una fetta non è "fatta" finché il suo output non combacia con un **caso reale accettato** E, dove serve il progetto elettrico, **il perito non firma**. Cancello non passato = non si parte con la fetta dopo. L'errore non si accumula mai in silenzio.
- **Il catalogo delle 100 funzioni è l'ambizione, non l'ordine di costruzione** (regola di Loris). Si costruisce per valore × fattibilità: prima il fossato (Mod. 5, 6, 7, 8), prima le [ORA] delle [DOPO].
- **Cosa NON automatizziamo:** la coda lunga (cabina MT su misura, strutturale speciale, vincoli di rete anomali) è ingegneria su commessa. Lì il motore **assiste**, il perito/ingegnere **fa**. Non è un buco del prodotto: nessun gestionale al mondo lo automatizza. Target = l'80-90% ripetitivo che vale il volume.

## LA BASE CHE SI RIUSA (il "sistema operativo" del gestionale)
Tutto questo il terminale **l'ha già costruito** per le Dogane, ed è identico per ogni altro modulo — è il motivo per cui il gestionale non si fa da zero:
- login / autenticazione e **ruoli-permessi** (installatore · perito · admin · fornitore · cliente);
- **macchina a stati** della pratica (bozza → predisposta → validata → firmata → depositata → accettata);
- **audit trail** di ogni azione (AI e umana) — traccia responsabilità;
- **storage documenti** + assemblaggio in **un unico fascicolo PDF**;
- **motore regole** (già scritto per la soglia Dogane 20 kW; si estende alle altre soglie);
- generazione **PDF leggibile + XML tracciato** (schema ADM) — la meccanica di output;
- **area cliente** (stato pratica in chiaro, conferma/invio con SPID, download ricevute);
- scheletro **multi-tenant** e la **disciplina test/stress** (suite, ancore reali, fuzzer).

→ Ogni fetta nuova aggancia questa base. Si costruisce **molto più in fretta** che partendo da zero, e con la stessa prova di robustezza.

## DOVE SIAMO OGGI (1/8) — Fetta 0 in chiusura
La **Fetta 0 = Dogane / officina elettrica** (Mod. 7 + area cliente Mod. 12) è al ~90%.
- **Fatto:** motore a **due regimi** (FV rinnovabili a uso proprio *esente*, accisa 0 · assoggettato con aliquota); stress **1.000.000 casi, 0 falliti**; **8 ancore reali** PA agganciate; **XML valido** contro `EnergiaElettrica_2021.xsd`; scadenzario **semestrale 2026** corretto.
- **In chiusura (manca questo perché la fetta si dica "fatta"):**
  1. togliere il **diritto di licenza** dalla liquidazione (saldo 45 kW → 187,88; resta come voce separata "DA VERIFICARE") — *task già in coda al terminale*;
  2. **conferma del doganalista** su aliquota (0,0125 €/kWh vigente?) e sul diritto separato — *domande già pronte*;
  3. integrazione **inDogana S2S** (trasmissione) — *attesa risposta di Lisa/Hive*;
  4. **staging online** con soli dati sintetici.

Il cancello della Fetta 0 non è il perito (le Dogane non passano dal perito): è la **conferma fiscale del doganalista** + una **dichiarazione reale che ADM accetta**.

---

## LA CODA DELLE FETTE (ordine di build)
Legenda stato: ✅ in chiusura · 🟢 costruibile ORA (nessuna dipendenza esterna) · 🟡 gated (aspetta uno sblocco) · ⚪ dopo che il cuore-pratica gira.

| # | Fetta | Moduli catalogo | Output | Cancello | Sblocco necessario | Stato |
|---|---|---|---|---|---|---|
| **0** | Dogane / officina elettrica | 7, 12 | Dichiarazione PDF + XML ADM, invio col SPID del cliente | Conferma doganalista + dichiarazione reale accettata | doganalista · inDogana | ✅ |
| **1** | Ingresso dati + anagrafica commessa | 1, 2(parziale) | Commessa creata da bolletta/foto/voce, zero-typing | I dati estratti = i dati della bolletta reale | — | 🟢 |
| **2** | Motore regole pratiche (kW × tipo → set pratiche + enti) | 5 | Dato un impianto, elenco esatto pratiche + enti + chi firma | L'elenco = quello di un caso reale (Bari / Via Rivoli / Blu) | matrice requisiti (quasi pronta) | 🟢 |
| **3** | Relazione tecnica generata (scheletro camminante) | 2, 5(31) | La relazione tecnica per UN caso reale | Il perito la legge e dice sì/no | pratica Blu vera · perito | 🟡 |
| **4** | Motore disegni (unifilare + layout) | 4 (29,30) | Schema unifilare CEI 0-21 + layout | Confronto fianco a fianco con l'unifilare reale + perito | **call Insun 6/08** | 🟡 |
| **5** | Calcoli esecutivi CEI | 4 (32) | Stringhe, cadute tensione, sezioni cavi, protezioni, SPI/DDI | I nostri numeri = i numeri del caso reale | perito | 🟡 |
| **6** | Assemblaggio UN PDF + firma perito | 4(34), 8 | Pacchetto completo in un PDF depositabile, firmato | **Il perito firma** → prima fetta progettazione CHIUSA | perito | 🟡 |
| **7** | Deposito automatico (RPA/PEC su UN portale) | 6 | Invio su Ireti/Torino in delega, senza rappresentanza | La pratica arriva sul canale reale dell'ente | mandato/procura | 🟡 |
| **8** | Preventivo & simulazione + SAL | 3 | Preventivo da consumi, ROI, scenari, quote SAL | Numeri coerenti con un'offerta Blu reale | — | 🟢 |
| **9** | Finanziamento / noleggio | 9 | Corsia noleggio operativo Grenke, rata, pratica annegata | Una simulazione = un contratto Grenke reale | convenzione Grenke | ⚪ |
| **10** | Fatturazione & amministrazione | 10 | Bozza fattura da SAL (ponte Fattura24) | Fattura elettronica valida | API Fattura24 | ⚪ |
| **11** | Cantiere & collaudo | 11 | Foto strutturate, DiCo, verbale allaccio, taratura SPI | Documenti = quelli di un cantiere Blu reale | — | ⚪ |
| **12+** | Topologie aggiuntive | 4, 5, 7 | +accumulo → +PdC/colonnine → MT/cabina | Ogni topologia: caso reale accettato + firma perito | pratiche per fascia | ⚪ |
| **★** | Strato marketplace / multi-tenant | 13, 8(63), 9(69) | Installatori (gratis) · firmatari · Area Fornitori | Un motore-pratica che **già gira** sotto | tutte le sopra | ⚪ |

**Note sulle fette non ovvie**
- **Fetta 1 e 2 sono le prossime, e non aspettano nessuno.** Appena il terminale chiude il diritto di licenza sulle Dogane, parte da qui: sono [ORA], costruibili su base già decisa (matrice requisiti + estrazione dati). Danno subito il "prodotto camminante" a monte delle Dogane.
- **Fetta 4 (disegni) è l'unico vero bivio.** Il 6/08 la call Insun dice quali topologie copre il loro motore:
  - *Branch A* — Insun copre la topologia (API / white-label): agganciamo il loro motore, la Fetta 4 si fa in fretta.
  - *Branch B* — non copre / niente API: integriamo un motore italiano (Solergo / Solarius-PV / SPAC) via RPA o accordo OEM. Mail OEM già inviate (Electro Graphics / SDProget / ACCA).
  Fino al 6/08 la Fetta 4 resta in specifica, non in build.
- **Fette 3-5-6 hanno il perito come cancello.** Si possono *preparare* (impianto AI, template), ma non si *chiudono* senza il sì/firma del perito su un caso reale. Per questo il perito è uno dei tre sblocchi qui sotto.
- **Il marketplace è l'ultimo strato, non il primo.** È SOPRA un motore che già gira. Costruirlo prima sarebbe vendere una piattaforma che non sa ancora fare una pratica.

---

## I TRE SBLOCCHI (in mano a Loris — non sono codice)
Il terminale può costruire tutte le fette 🟢 da solo. Le fette 🟡 aspettano questi tre pezzi, che solo Loris procura:

| Sblocco | Cosa sblocca | Stato al 1/8 |
|---|---|---|
| **Call Insun** (mer 6/08) | Fetta 4 (motore disegni) → Branch A o B | spostata dal 31/7 al 6/08 |
| **1-2 pratiche Blu reali già accettate da Ireti** | Chiude la matrice requisiti (Blocco 0) e alimenta le Fette 3-7 con materia prima vera (non gare pubbliche) | da procurare |
| **Un perito nel loop** | È il cancello umano delle Fette 3, 5, 6 (senza firma non si "chiude") | da agganciare |

Finché mancano pratiche accettate e perito, le Fette 3-7 restano tarate su gare pubbliche, non su realtà-accettata-dal-DSO. Con quei tre pezzi, la prima fetta di progettazione parte su base verificata.

## COME LAVORA IL TERMINALE (il metodo)
- **Una fetta alla volta.** Ogni fetta diventa un task nel file `DA-INCOLLARE-TERMINALE.md`. Cancello prima di passare alla successiva.
- **Prima le 🟢, in parallelo agli sblocchi.** Mentre Loris procura pratiche/perito e si aspetta Insun, il terminale non è fermo: costruisce Fetta 1, Fetta 2, Fetta 8 (nessuna dipendenza esterna).
- **Ogni funzione di generazione passa i cancelli su casi reali** (le pratiche vere dei periti + il test A-Z dell'ingegnere di Loris). Nessuna funzione "spuntata" finché non gira su un caso reale.

## PROSSIME DUE SETTIMANE (proposta operativa)
1. **Terminale:** chiude le Dogane (togli diritto di licenza) → poi **Fetta 1** (ingresso dati) e **Fetta 2** (motore regole). Entrambe ORA, zero dipendenze.
2. **6/08:** call Insun → decide il Branch della Fetta 4. Subito dopo la specifica disegni diventa build.
3. **Loris:** procura **1-2 pratiche Blu accettate da Ireti** + un **primo sì del perito** → sblocca le Fette 3-7.
4. **Io (Cowork):** trasformo ogni fetta pronta in un task `DA-INCOLLARE`, tengo aggiornata questa mappa, preparo le domande al doganalista/inDogana.

---

## RUOLI (per ogni fetta, sempre gli stessi)
**Terminale:** scrive il codice, aggancia la base riusabile, esegue suite + stress + ancore.
**Loris:** procura il caso reale, fa da oracolo di dominio col perito, valida l'output. Non scrive codice.
**Cowork (io):** mappa e sequenza, specifica di ogni fetta, domande fiscali/legali, ricerca casi reali, docs nel Progetto.

_Questo file si aggiorna quando una fetta cambia stato (chiusa / sbloccata / bivio risolto). È la spina dorsale del build: se una sessione riparte da zero, questa mappa dice esattamente dove eravamo e qual è la prossima fetta._
