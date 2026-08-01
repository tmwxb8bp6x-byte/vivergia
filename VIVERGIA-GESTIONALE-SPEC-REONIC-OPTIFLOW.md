# Vivergia - Gestionale installatori: specifica Reonic + optiFlow

Ultimo aggiornamento: 2026-08-01 CEST.

Questa scheda fissa cosa deve entrare nel gestionale Vivergia partendo da
Reonic e optiFlow. La grafica resta un livello separato: qui conta il perimetro
funzionale da implementare.

## Tesi prodotto

Vivergia deve unire tre livelli:

1. Reonic come riferimento per commerciale, AI, progettazione preliminare,
   simulazioni, preventivi a varianti e opportunita' cliente.
2. optiFlow come riferimento per workflow operativo, sopralluoghi, campi
   obbligatori, pratiche, SAL, calendario, ruoli, documenti, conversazioni,
   assistenze, audit e API.
3. Motore Vivergia sopra entrambi: pratiche automatizzate, inDogana, inSun,
   controllo divergenze, fascicolo, responsabilita' professionale corretta e
   connettori dove l'API non basta.

## Da prendere da Reonic

- AI coach di commessa: riassunto stato, prossima azione consigliata, blocchi,
  priorita' e rischio.
- AI chat/voice: input naturale per installatore e cliente, con lettura ad alta
  voce e dettatura.
- Catalogo tecnico AI: ricerca su datasheet, schede tecniche, garanzie,
  manuali, compatibilita' moduli/inverter/accumuli.
- Progettazione preliminare: satellite, ortofoto, foto drone, modello tetto,
  ostacoli, ombre, layout moduli, stringhe, inverter, accumulo.
- Simulazione: confronto scenari, autoconsumo, produzione, risparmio,
  break-even, grafici e ipotesi. I numeri vanno calcolati solo con dati reali.
- Preventivi a varianti: almeno prudente, equilibrata, spinta e noleggio.
- Opportunita' automatiche: accumulo, colonnina, monitoraggio, pratiche,
  assistenza, upgrade futuri.
- Pipeline commerciale: lead, offerta, checklist, simulazione, finalizzazione,
  installazione, tag e stati.
- Firma offerta cliente: solo per accettazione commerciale. Le firme
  professionali restano del professionista.

## Da prendere da optiFlow

- PWA/offline per cantiere: il tecnico deve poter dettare, fotografare e
  salvare anche senza rete, poi sincronizzare.
- Workflow fotovoltaico a 7 fasi:
  - 0 dati cliente e preventivo;
  - 1 sopralluogo;
  - 2 contratto;
  - 3 progettazione e preparazione cantiere;
  - 4 cantiere;
  - 5 post-cantiere;
  - 6 completato.
- Campi obbligatori e custom: POD, P.IVA, potenza impianto, potenza contatore,
  bollette, foto contatore, foto quadro, schema unifilare, mandato, documenti,
  ricevute.
- Pratiche come oggetti dedicati: Paesaggistica, Comunale, Occupazione suolo,
  Connessione, Pratica Autorizzativa, VIA, Autorizzazione Unica.
- Checklist di avanzamento: una fase non deve avanzare se manca un dato
  critico o se AI trova divergenze.
- Conversazioni per commessa: thread, menzioni, note, eccezioni e decisioni
  tracciate.
- Documenti e rapportini: template, allegati, foto integrate, fascicolo finale.
- SAL e fatturazione: anticipo, merce pronta, fine lavori, saldo; ponte futuro
  verso Fattura24.
- Calendario e squadre: sopralluoghi, cantieri, disponibilita', assenze,
  sincronizzazione Google/Outlook.
- Ruoli e permessi: installatore, ufficio, tecnico, professionista esterno,
  fornitore, admin Vivergia.
- Assistenze post-vendita: ticket, garanzie, monitoraggio, anomalie e interventi.
- Audit trail: chi ha modificato cosa, quando, fonte AI/documento/utente,
  recupero allegati e storico cambi fase.
- API/webhook: ricezione lead, lettura/scrittura campi workflow, media,
  conversazioni, export, sync con adapter esterni.

## Cosa aggiunge Vivergia

- Layer AI unico sopra CRM, progetto, pratiche e post-vendita.
- Controllo divergenze tra schema, relazione, DRF, autotest, POD, potenza e
  ricevute.
- Connettore inDogana: API se disponibile, altrimenti adapter/RPA approvato.
- Connettore inSun: API se disponibile, altrimenti adapter/RPA approvato.
- Regola di responsabilita': Vivergia non firma nulla; professionista autore e
  firmatario dove serve; cliente dichiarante nelle pratiche Dogane.
- Nessuna percentuale su pratica, parcella, firma o finanziato. Ricavi ammessi:
  software, canoni, fee fisse, visibilita', strumenti e lavoro amministrativo.
- Fascicolo automatico: documenti sorgente, dati estratti, controlli, output,
  ricevute, storico e prove di validazione.

## Schermate minime del gestionale

- Home installatore pulita: priorita' oggi, pratiche aperte, bloccate,
  documenti mancanti, AI laterale.
- AI vocale: lettura pagina, dettatura, compilazione campi, rilettura dati
  critici.
- Sopralluogo AI: offline, foto, allegati, misure, drone/link video, OCR e
  sincronizzazione.
- Progettazione AI: modello tetto, layout moduli, stringhe, inverter, resa,
  output.
- Offerte a varianti: prudente, equilibrata, spinta, noleggio.
- Workflow optiFlow: 7 fasi, checklist, pratiche, SAL, calendario, ruoli,
  documenti, conversazioni, assistenze.
- Pratiche/API: inDogana, inSun, stato invii, errori, integrazioni, ricevute.
- Audit e fascicolo: timeline, origine dati, validazioni, chiusura commessa.

## Dati mancanti

- Documentazione API ufficiale optiFlow aggiornata.
- Documentazione API ufficiale inDogana.
- Documentazione API ufficiale inSun.
- Listini componenti, cataloghi e datasheet da usare nel preventivatore.
- Regole definitive per soglie, flussi e responsabilita' validate dal legale.
- Pratiche 10-200 kW richieste all'ingegnere per addestrare controlli e casi
  reali.

## Ipotesi prudente provvisoria

- Il prototipo attuale resta statico ma deve simulare il comportamento atteso.
- I dati economici non vengono inventati: prezzi, rese, break-even e ROI sono
  placeholder logici finche' non arrivano listini, bollette e formule validate.
- Dove le API non sono disponibili o non coprono tutto, si progetta un
  connettore dedicato approvato da Loris.
