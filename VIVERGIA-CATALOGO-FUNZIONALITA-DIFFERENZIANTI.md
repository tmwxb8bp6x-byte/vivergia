# VIVERGIA — Catalogo funzionalità differenzianti (100 funzioni)
### 28 luglio 2026 · "iperfunzionale su tutto" (regola di Loris) · ancorato ai benchmark del Progetto

_Fonti nel Progetto: VIVERGIA-CUORE-MODULI-PRATICHE, VIVERGIA-PRATICHE-NORMATIVA-E-CONCORRENZA, VIVERGIA-REONIC-OFFERTA-E-DECISIONE, VIVERGIA-OPTIFLOW-SCHEMA-DATI-API, VIVERGIA-CONCORRENTE-LENERGY-BENCHMARK, VIVERGIA-BUILD-BLOCCHI-CHECKLIST, VIVERGIA-INSUN-CALL-BRIEF-31LUG, PREZZARIO-CONCORRENTI-PRATICHE-FV._

---

## IL PUNTO (perché "in più" è vero, non marketing)

Il tetto dei concorrenti, verificato:

- **optiFlow** (Nimaia) = gestionale/CRM di workflow. **Nessun limite di kW**, ma **non fa le pratiche e non invia nulla**: le organizza in checklist, AI solo per riassunti. Il documento vero e il deposito non li tocca.
- **Reonic** = CRM + preventivazione + qualche AI (ROI, componenti datasheet). Pratiche native **solo ≤20 kW residenziale**; sopra → **studio esterno** (~€200/pratica → €500-600/impianto). Anche lì, **non invia**.
- **Software di disegno** (SurgePV, Solergo, Solarius) = fanno gli elaborati a norma, ma **non depositano** nulla.
- **Studi umani "pratiche come servizio"** (allacciofotovoltaico, pratichegse, se2.store…) = **manuali**.
- **Portali DSO/GSE/Dogane** = manuali, **nessuna API pubblica** d'invio.

> Verdetto dal doc PRATICHE-NORMATIVA-E-CONCORRENZA: *"lo spazio dell'automazione end-to-end con AI (compila + invia) è VUOTO. Gap reale e difendibile."*

Quindi le nostre "100 funzioni in più" non sono 100 bottoncini: sono **6-7 moduli interi che la concorrenza non ha** (Deposito automatico, Dogane-rendita, Firma perito in rete, Finanziamento, Marketplace multi-lato, Cervello AI end-to-end), ognuno con molte funzioni dentro.

### IL FOSSATO (le poche cose che fanno vincere — tutto il resto le amplifica)
1. **Compila E invia** end-to-end (AI + RPA/browser + PEC) — nessuno lo fa.
2. **Genera davvero la pratica e la invia, a qualsiasi kW** (Reonic si ferma ai 20 kW residenziali; optiFlow non la fa affatto).
3. **Dogane / officina elettrica integrata** = rendita ricorrente (il beachhead).
4. **Un solo perito serve tutta la rete — ma firma SOLO il progetto elettrico** (unifilare+relazione+calcoli CEI 0-21/0-16; ≤150€/firma, ~130 a volume). Le pratiche amministrative e **le Dogane non passano dal perito** (le manda il cliente col suo SPID).
5. **Marketplace a 3 lati** (installatori gratis / firmatari / fornitori a pagamento).

### Legenda
- 🟢 **SOLO NOI** = nessun concorrente diretto lo fa (fossato)  ·  🔵 **MEGLIO** = qualcuno lo fa a metà, noi più completo  ·  ⚪ **PARITÀ** = base
- **[ORA]** = costruibile subito (shell/logica pronta)  ·  **[DOPO]** = avanzata (dopo pratiche vere + API Insun/inDogana + 5 cancelli)

---

## MODULO 1 — INGRESSO SENZA DIGITARE (cattura dati)
| # | Funzione | Chi | Quando |
|---|---|---|---|
|1|Trascini la bolletta → l'AI estrae cliente, P.IVA, POD, consumi F1/F2/F3, potenza|🟢|ORA|
|2|**QR telefono→PC**: foto bolletta/contatore/tetto dal cellulare, niente app|🟢|ORA|
|3|Comando vocale ("capannone 100 kW a Torino") apre la commessa|🟢|DOPO|
|4|OCR contatore: matricola, potenza contrattuale, tipo POD|🔵|ORA|
|5|OCR visura / documento identità → anagrafica precompilata|🔵|ORA|
|6|Foto tetto → stima falda, esposizione, ombreggiamenti, ostacoli (AI vision)|🟢|DOPO|
|7|Lettura datasheet moduli/inverter → libreria componenti|⚪|ORA|
|8|Catasto/dati immobile da indirizzo|🔵|DOPO|
|9|Zero-typing: il cliente non scrive nemmeno il nome|🟢|ORA|
|10|PEC/email in ingresso → crea pratica dall'allegato|🟢|DOPO|

## MODULO 2 — CERVELLO AI TRASVERSALE (AI ovunque)
| # | Funzione | Chi | Quando |
|---|---|---|---|
|11|Copilota che indica sempre "il prossimo passo" (deal-coach)|⚪|ORA|
|12|**Propone → tu confermi → chiede se è incerto** (rete di sicurezza su ogni dato)|🟢|ORA|
|13|Chat sulla commessa ("a che punto è la pratica X?")|⚪|DOPO|
|14|Spiegazione normativa in linea ("perché qui serve la Dogana?")|🟢|DOPO|
|15|Rilevamento anomalie (consumi incoerenti, potenza sovradimensionata)|🟢|DOPO|
|16|Auto-compilazione dei moduli ente dai dati raccolti|🟢|ORA|
|17|Riassunto commessa + email al cliente generata|⚪|ORA|
|18|Assistente per l'installatore-solo: "ti guido ovunque, ti dico cosa fare"|🟢|ORA|
|19|Memoria preferenze installatore (marche, margini abituali)|🔵|DOPO|
|20|Sintesi di documenti tecnici lunghi|⚪|DOPO|

## MODULO 3 — PREVENTIVO & SIMULAZIONE
| # | Funzione | Chi | Quando |
|---|---|---|---|
|21|Preventivo automatico da consumi + potenza|⚪|ORA|
|22|ROI: rientro, rendimento %/anno, risparmio 20 anni, grafico|⚪|ORA|
|23|SAL automatico (quote 30/30/30/10)|🔵|ORA|
|24|Scenari con/senza accumulo, con/senza colonnina|🔵|DOPO|
|25|Incentivo per tipologia (Transizione 5.0, CER, Conto Termico, Reddito Energetico)|🟢|DOPO|
|26|Confronto acquisto vs **noleggio operativo a rata**|🟢|ORA|
|27|Preventivo brandizzato installatore (white-label)|🔵|DOPO|
|28|Aggiornamento prezzi componenti da listini fornitori|🔵|DOPO|

## MODULO 4 — MOTORE PROGETTO & DISEGNI (via Insun)
| # | Funzione | Chi | Quando |
|---|---|---|---|
|29|Schema unifilare CEI 0-21 automatico|🔵|DOPO*|
|30|Layout/planimetria da satellite + n° moduli|🔵|DOPO*|
|31|**Relazione tecnica generata** (i gestionali non la fanno)|🟢|DOPO|
|32|Calcoli esecutivi: stringhe, cadute tensione, sezioni cavi (CEI 20-91), protezioni, SPI/DDI|🟢|DOPO*|
|33|BOM / distinta materiali + strutture|🔵|DOPO*|
|34|Output PDF + DWG/DXF depositabile|🔵|DOPO*|
|35|Topologie: BT → +accumulo → +PdC/colonnine → MT/cabina|🔵|DOPO|
|36|Allineamento norme CEI a carico del motore|🔵|DOPO|

_(*) dipende dall'esito call Insun 31/7 (API/modulare)._

## MODULO 5 — MOTORE PRATICHE & REGOLE (il cuore)
| # | Funzione | Chi | Quando |
|---|---|---|---|
|37|Motore regole **kW × tipo → set esatto di pratiche + enti**|🟢|ORA|
|38|Riconosce le soglie: 20 kW Dogane, 100/200 kW MT, >200 kW iter ordinario|🟢|ORA|
|39|Libreria moduli versionata per ente + sorveglianza modifiche (niente API → si vigila)|🟢|DOPO|
|40|Pacchetti per: Connessione/Modello Unico, GSE RID, GAUDÌ, Dogane, Comune/PAS, Paesaggistica|🟢|DOPO|
|41|Checklist artefatti obbligatori/esclusi per topologia|🔵|ORA|
|42|Mandato/procura precompilati per la delega|🟢|ORA|
|43|Fascicolo pratica in **un unico PDF**|🔵|ORA|

## MODULO 6 — DEPOSITO AUTOMATICO (il fossato)
| # | Funzione | Chi | Quando |
|---|---|---|---|
|44|Invio automatico via RPA/browser sui portali DSO (Ireti, E-Distribuzione)|🟢|DOPO|
|45|Invio via PEC agli enti (Dogane, Comune)|🟢|DOPO|
|46|Delega / mandato senza rappresentanza gestito per ogni canale|🟢|ORA|
|47|Tracciamento stato per ente (inviata / accettata / integrazioni)|🟢|DOPO|
|48|Richieste di integrazione: l'AI prepara la risposta|🟢|DOPO|
|49|Archivio ricevute per commessa|🔵|ORA|
|50|Scadenziario allacci / collaudi|🔵|DOPO|

## MODULO 7 — DOGANE / OFFICINA ELETTRICA (beachhead · rendita)
| # | Funzione | Chi | Quando |
|---|---|---|---|
|51|Verifica obbligo (>20 kW + autoconsumo) in 2 domande|🟢|ORA|
|52|Calcolo accisa / autoconsumo dai dati impianto|🟢|ORA|
|53|Dichiarazione annua/**semestrale 2026** automatica|🟢|ORA|
|54|Genera PDF leggibile **+ XML tracciato ADM versionato** (`XSD_CORRENTE`; annuale 2021, semestrale 2026 da confermare)|🟢|ORA|
|55|Trasmissione via inDogana (S2S)|🟢|DOPO|
|56|Il **cliente conferma+invia con SPID** (responsabilità pulita)|🟢|ORA|
|57|Promemoria automatico prossima scadenza (**rendita ricorrente**)|🟢|ORA|
|58|Multi-cliente / gestione codici ditta|🟢|DOPO|

## MODULO 8 — FIRMA PERITO / RETE FIRMATARI
| # | Funzione | Chi | Quando |
|---|---|---|---|
|59|Instradamento del **progetto elettrico** al perito (unico atto che richiede l'albo; Di.Co./Modello Unico/GSE/Dogane no)|🟢|ORA|
|60|**Un perito serve tutta la rete** (costo condiviso, non 1 per installatore)|🟢|ORA|
|61|Cruscotto perito: coda, validazione, firma|🟢|DOPO|
|62|Log validazioni (5 cancelli) + tracciamento RC/responsabilità|🟢|ORA|
|63|Marketplace firmatari (bacino >350k, **≤150€/firma**, ~130 a volume)|🟢|DOPO|
|64|Matching perito per competenza/territorio (BT / MT / MW)|🟢|DOPO|

## MODULO 9 — FINANZIAMENTO & NOLEGGIO
| # | Funzione | Chi | Quando |
|---|---|---|---|
|65|Corsia **noleggio operativo** (Grenke/Alberto): impianto a rata|🟢|ORA|
|66|Pratica annegata nella rata (€1.000 → +€16,67/mese su 60 mesi)|🟢|ORA|
|67|Matching finanziamento agevolato (Sabatini, Fondo Garanzia PMI, Transizione 5.0, Conto Termico, TEE)|🟢|DOPO|
|68|Trigger cassa = firma Verbale di Consegna|🔵|DOPO|
|69|Portale finanziatori a **canone €300-400/mese** (aperto a tutti, no %)|🟢|DOPO|
|70|Confronto offerte finanziarie per il cliente|🔵|DOPO|

## MODULO 10 — FATTURAZIONE & AMMINISTRAZIONE
| # | Funzione | Chi | Quando |
|---|---|---|---|
|71|Bozza fattura da quote SAL + anagrafica (Fattura24)|🔵|DOPO|
|72|Fattura elettronica via API|⚪|DOPO|
|73|Gestione acconti / saldi per commessa|🔵|DOPO|
|74|Riaddebiti / pass-through oneri enti|🔵|DOPO|

## MODULO 11 — CANTIERE & COLLAUDO
| # | Funzione | Chi | Quando |
|---|---|---|---|
|75|Foto cantiere strutturate (strutture/moduli/inverter/quadro)|⚪|ORA|
|76|DiCo (Dichiarazione di Conformità DM 37/08) generata|🔵|DOPO|
|77|Verbale allaccio / collaudo (stringhe, tensioni)|🔵|DOPO|
|78|Taratura SPI/DDI registrata (passo umano)|🔵|DOPO|
|79|Checklist sicurezza / DL / referenti|⚪|DOPO|

## MODULO 12 — AREA CLIENTE FINALE
| # | Funzione | Chi | Quando |
|---|---|---|---|
|80|Area cliente: stato pratica in chiaro|🔵|ORA|
|81|Conferma + invio Dogane con SPID|🟢|ORA|
|82|Notifiche scadenze / allaccio|🔵|DOPO|
|83|Download fascicolo / ricevute|🔵|ORA|
|84|Firma documenti online|⚪|DOPO|

## MODULO 13 — MARKETPLACE / MULTI-TENANT
| # | Funzione | Chi | Quando |
|---|---|---|---|
|85|Multi-tenant: tanti installatori sotto un account|🟢|DOPO|
|86|Iscrizione installatori **gratis** (land-grab Fase 1)|🟢|ORA|
|87|**Area Fornitori**: vetrina brandizzata + pubblicità|🟢|DOPO|
|88|Convenzioni (Alberto) integrate|🟢|DOPO|
|89|Neutralità/branding Vivergia (non "il software di X")|🟢|ORA|
|90|Rivendita white-label ad altri installatori/ESCo|🟢|DOPO|

## MODULO 14 — CRUSCOTTO / BI / AUTOMAZIONI
| # | Funzione | Chi | Quando |
|---|---|---|---|
|91|Cruscotto pratiche/giorno, margine, colli di bottiglia|🔵|DOPO|
|92|Pipeline Kanban con tag incentivi (CER, Conto Termico)|⚪|DOPO|
|93|Proiettore volumi/iscrizioni/margine (già costruito)|🔵|ORA|
|94|Alert scadenze normative / Dogane|🟢|DOPO|
|95|Report per installatore / perito / fornitore|🔵|DOPO|

## MODULO 15 — CONFORMITÀ / SICUREZZA / GDPR
| # | Funzione | Chi | Quando |
|---|---|---|---|
|96|Dati in UE, GDPR|⚪|DOPO|
|97|Audit trail di ogni azione (AI e umana)|🟢|DOPO|
|98|Ruoli/permessi (installatore, perito, admin, fornitore)|🔵|DOPO|
|99|Continuità (git + Progetto + specifica)|🔵|ORA|
|100|Responsabilità: T&C, gli atti li confermano cliente/perito|🟢|ORA|

---

## CONTEGGIO
- **Totale: 100 funzioni.**
- 🟢 SOLO NOI: **53** · 🔵 MEGLIO: **34** · ⚪ PARITÀ: **13**.
- [ORA] costruibili subito: **42** · [DOPO] avanzate: **58**.
- I concorrenti diretti (optiFlow/Reonic) coprono in pieno ~13 funzioni (la colonna ⚪) e a metà alcune 🔵. **Tutta la parte 🟢 — 53 funzioni — per loro semplicemente non esiste.**

## LA DISCIPLINA (regola di Loris: "deve funzionare perfettamente")
Iperfunzionale sì, ma il conteggio è l'**ambizione**, non l'ordine di costruzione. Si costruisce per **valore × fattibilità reale**:
1. **Fossato prima**: i moduli 🟢 che nessuno ha (5, 6, 7, 8) → è lì che si vince.
2. **[ORA] prima di [DOPO]**: le 41 costruibili subito danno il prodotto camminante.
3. Ogni funzione di generazione passa i **5 cancelli** sulle **20 pratiche vere** dei periti + il test A-Z dell'ingegnere di Loris. Nessuna funzione "spuntata" finché non funziona su un caso reale.

_Prossimo: da questo catalogo esce la **specifica MVP modulo-per-modulo** per gli agenti di build._
