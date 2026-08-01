# Integrazione Dogana, inDogana e inSun verso Vivergia

Ultimo aggiornamento: 2026-07-31.

Obiettivo: collegare Vivergia a due motori esterni senza far dipendere il cuore
del prodotto da un vendor specifico.

- Dogana/inDogana: dichiarazioni consumo energia elettrica, invio/ricevute,
  deleghe e tracciati ADM.
- inSun: progettazione FV, layout, schema unifilare, simulazione, BOM,
  distinta strutture e output tecnici per verifica professionale.

## Principio architetturale

Ogni integrazione deve essere un adapter sostituibile.

Vivergia deve mantenere internamente:

- modello dati cliente/impianto/pratica;
- fascicolo documentale versionato;
- audit trail completo;
- stati pratica e SLA;
- log di chi ha confermato, modificato, firmato, depositato o inviato;
- gestione dati mancanti;
- fallback umano quando un'API non e' disponibile o fallisce.

## Flusso target

1. Installatore crea cliente, sede e ordine.
2. Vivergia raccoglie intake tecnico: POD, potenza, BT/MT, moduli, inverter,
   accumulo, planimetrie, foto, bollette, deleghe e dati consumo.
3. AI estrae e precompila, ma i calcoli critici restano deterministici o
   validati dal professionista.
4. Adapter inSun genera o acquisisce layout, unifilare, simulazione, BOM e
   distinte.
5. Professionista riceve dossier, controlla, modifica se serve, valida e firma
   gli elaborati riservati ad albo.
6. Motore Dogane Vivergia prepara dichiarazione PDF/XML e dati strutturati.
7. Adapter inDogana importa o trasmette i dati secondo canale confermato.
8. Cliente o operatore autorizzato conferma l'invio secondo delega/certificati.
9. Vivergia archivia ricevute, protocolli, versioni e prossime scadenze.

## Dogana / inDogana

### Stato locale

Esiste un prototipo funzionante in:

- `motore-dogane/modello.py`
- `motore-dogane/calcolo.py`
- `motore-dogane/genera.py`
- `motore-dogane/main.py`
- `motore-dogane/dichiarazione_esempio.xml`
- `motore-dogane/dichiarazione_esempio.pdf`

Il motore modella titolare, impianto, contatori, energia mensile, autoconsumo,
accisa, diritto licenza e quadri A/E/G/P/Q.

### Verifica eseguita

- La struttura XML demo esiste ed e' leggibile.
- Il comando `python3 main.py` non rigenera il PDF nell'ambiente corrente perche'
  manca il pacchetto Python `weasyprint`.
- `requirements.txt` richiede `weasyprint>=60`.
- L'XML e' dichiaratamente `bozza-vivergia-0.1` e non ancora conforme allo XSD
  ADM ufficiale `EnergiaElettrica.xsd`.

### Cosa emerge dal transcript inDogana del 2026-07-28

Il fornitore dichiara:

- possibilita' di importare basi dati strutturate;
- web service dedicati;
- protocollo SOAP con descrittore WSDL, indicato nel transcript come "VDSL";
- automazione molto forte per casi FV semplici, soprattutto cessione totale o
  soggetti obbligati che non pagano tributi;
- necessita' pratica di controllo operatore prima dell'invio;
- invio telematico legato a firma digitale qualificata;
- firma automatica massiva possibile in astratto, ma economicamente delicata;
- rivendita del loro software a terzi non ammessa contrattualmente;
- modello centro servizi/conto terzi da chiarire;
- volumi 200-560 dichiarazioni/mese considerati gestibili e tali da rendere
  necessaria l'automazione.

### Fonte pubblica verificata

La pagina pubblica Hivenet/inDogana indica che inDogana mette a disposizione
web service/API dedicati per integrazione con sistemi esterni, acquisizione
strutturata dei dati, comunicazioni mensili e predisposizione dichiarazioni
annuali/semestrali.

### Implicazione per Vivergia

Non promettere ancora "S2S totalmente invisibile".

Posizionamento prudente:

- MVP: Vivergia prepara dati, PDF/XML e fascicolo; inDogana riceve/importa dati;
  operatore o cliente autorizzato verifica e invia.
- Target: trasmissione via inDogana con delega/certificati se confermata da
  fornitore, doganalista e legale.
- Fallback: cliente invia con SPID oppure operatore lavora nella UI inDogana e
  carica ricevuta in Vivergia.

### Adapter Dogana minimo

Interfaccia logica da prevedere:

- `validateDeclarationPayload(pratica_id)`
- `buildAdmXml(pratica_id, schema_version)`
- `prepareReadablePdf(pratica_id)`
- `sendToIndogana(pratica_id)` oppure `pushToIndogana(pratica_id)`
- `getTransmissionStatus(external_id)`
- `fetchReceipt(external_id)`
- `archiveReceipt(pratica_id, receipt)`

Gli stati devono distinguere:

- `bozza`
- `dati_mancanti`
- `calcolata`
- `pdf_xml_generati`
- `in_revisione_cliente`
- `pronta_indogana`
- `importata_indogana`
- `in_attesa_conferma`
- `inviata`
- `ricevuta_acquisita`
- `integrazione_richiesta`
- `chiusa`
- `errore_adapter`

## inSun

### Stato locale

Il caso tecnico inSun disponibile e' il pacchetto Segrate:

- `schemi-tecnici-ingegnere/demo-projects-inSun-full-output-docs`
- ZIP sorgente: `Downloads/demo-projects-inSun-full-output-docs.zip`

Contiene 11 PDF validi:

- tavole layout/base/statiche/elettriche per `B0 Falda 4` e `B1 Falda 6`;
- due `SingleLine_Electric`;
- `simulazione 2.pdf`;
- `Bom 3.pdf`;
- `distinta strutture 3.pdf`.

### Caso Segrate

- Potenza DC: 119.11 kWp.
- Potenza AC: 110.00 kW.
- Moduli: 277 Jinko Solar `JKM430N-54HL4-V` da 430 Wp.
- Inverter: ZCS Azzurro `3PH 110KTL-LV`.
- Produzione annua stimata: 136.237 MWh.
- Output presenti: simulazione, layout, schema unifilare, BOM e distinta
  strutture.

### Fonte pubblica verificata

La pagina pubblica inSun indica:

- progettazione FV con simulazione del design elettrico;
- esportazione di schema unifilare, analisi e preventivi;
- output con simulazioni, file DWG e schemi unifilari;
- nuovo schema unifilare automatico con export PDF/DXF;
- verifica finale del progettista essenziale per sicurezza e conformita'.

Non e' stata trovata documentazione pubblica che confermi API/batch headless.
Le condizioni pubbliche indicano inoltre di usare solo API rese disponibili da
Engorithm/inSun.

### Implicazione per Vivergia

Non basare l'MVP su un'integrazione inSun full API finche' non arrivano:

- documentazione API o SDK;
- sandbox;
- endpoint;
- contratto/partner agreement;
- conferma su multi-tenant e white-label;
- limiti di volume;
- output generabili senza uso manuale UI.

### Adapter inSun minimo

Interfaccia logica da prevedere:

- `createProject(pratica_id, technical_package)`
- `uploadSiteFiles(pratica_id, files)`
- `setPvConfiguration(pratica_id, modules, inverters, strings, roof_surfaces)`
- `requestDesignGeneration(pratica_id)`
- `getDesignStatus(external_id)`
- `downloadOutputs(external_id, output_types)`
- `archiveDesignOutputs(pratica_id, outputs, parameters)`

Output minimi da gestire:

- simulazione resa;
- layout moduli;
- schema unifilare;
- elaborati elettrici;
- calcoli statici se disponibili;
- BOM;
- distinta strutture;
- PDF, DWG/DXF se disponibili.

Stati minimi:

- `non_richiesto`
- `dati_mancanti`
- `pronto_per_insun`
- `inviato_insun`
- `generazione_in_corso`
- `output_ricevuti`
- `richiede_intervento`
- `validazione_professionista`
- `firmato`
- `errore_adapter`

## Mappa dati condivisa

Campi che devono vivere nel core Vivergia, non solo nel vendor:

- cliente finale: ragione sociale, P.IVA/CF, sede, contatti;
- installatore: tenant, utenti, permessi, SLA;
- impianto: indirizzo, coordinate, POD, potenza, BT/MT, tensione, regime;
- componenti: moduli, inverter, accumulo, strutture, cavi, protezioni;
- produzione/consumi: mensili e annuali, autoconsumo, energia immessa;
- documenti: bollette, planimetrie, foto, deleghe, output inSun, PDF/XML Dogane;
- pratica: tipo, stato, assegnazioni, responsabili, scadenze;
- professionista: albo, RC, P.IVA, firma, note di validazione;
- invio: canale, delega, protocollo, ricevuta, esito, integrazioni.

## Proof-of-concept consigliato

### POC 1 - Dogana

Fixture: impianto demo 45 kW gia' presente nel motore.

Accettazione:

- input validato;
- calcolo eseguito;
- PDF generato dopo installazione dipendenze;
- XML generato;
- stato pratica tracciato;
- campo `schema_version` separato da payload;
- nessuna aliquota o esenzione hardcoded come definitiva;
- invio reale disattivato finche' non c'e' sandbox inDogana.

### POC 2 - inSun

Fixture: caso Segrate 119.11 kWp.

Accettazione:

- fascicolo Vivergia importa tutti gli 11 PDF;
- metadati principali estratti da `simulazione 2.pdf`, `Bom 3.pdf` e
  `distinta strutture 3.pdf`;
- tavole grafiche salvate come output tecnici senza pretendere testo;
- coda professionista riceve output e checklist;
- fallback manuale esplicito se API/batch inSun non e' confermata.

### POC 3 - flusso unico

Pratica FV industriale simulata:

1. ordine installatore;
2. intake tecnico;
3. output inSun allegato;
4. validazione professionista;
5. dichiarazione Dogane calcolata;
6. conferma cliente o operatore;
7. ricevuta simulata archiviata;
8. rinnovo annuale/semestrale schedulato.

## Dati mancanti

- XSD ufficiale ADM `EnergiaElettrica.xsd`.
- Regime accise FV, aliquote, diritto licenza e soglie aggiornate confermate da
  doganalista.
- Risposta scritta inDogana su SOAP/WSDL, payload, sandbox, certificati,
  deleghe, firma, ricevute, licenza conto terzi e prezzi.
- Documentazione ufficiale inSun API/SDK/batch.
- Conferma inSun su output depositabili, PDF/DWG/DXF, BT/MT, CEI 0-21/0-16,
  accumulo, PdC/colonnine, white-label, vincoli e prezzo a volume.
- PDF reali dei casi Dossena, Vercelli, Zoagli, ABB e Scali indicati dai
  placeholder WhatsApp.
- Parere legale finale su deleghe, responsabilita', cliente dichiarante,
  professionisti e uso marketplace.

## Ipotesi prudente provvisoria

Costruire subito il core Vivergia con adapter vuoti/mock e fallback umano.

- Dogana: reale subito come preparazione dichiarazione + fascicolo + area
  cliente; invio automatico solo quando inDogana conferma canale e responsabilita'.
- inSun: reale subito come ingestione output e dossier professionista; API full
  solo quando inSun conferma endpoint e contratto.
- Tutto cio' che richiede albo resta in mano a professionista autore/verificatore
  con potere di modifica e firma propria.
