# VIVERGIA — Dove prendere casi officina FV reali (fonti pubbliche) + cosa cercare
_Doppio scopo: (1) **ancore reali** per tarare e stressare il motore officina; (2) **mappa di clienti** (ogni ente con FV >20 kW è un'officina obbligata a dichiarare). Fonti pubbliche PA: Amministrazione Trasparente, bandi di gara, albo pretorio, GSE._

## Obiettivo tecnico
Per **tarare** il motore bastano ~10-15 casi **diversi** per taglia E per **profilo di consumo**. Per **dimostrare che è privo di errori** si usa il **generatore + stress test** su migliaia di casi. Le ancore reali tengono realistici i parametri del generatore. I dati fiscali privati [L] (letture reali, anagrafica accise) arrivano solo dal cliente.

## Dato di mercato (GSE, fine 2021)
19.583 impianti FV su edifici di **Pubblica Amministrazione, Istruzione e Sanità**, presenti nel **74% dei comuni italiani** → patrimonio enorme, molto ancora senza impianto o sottodimensionato.

## Dove cerchiamo — tassonomia PA (fonte: Loris)
**Istruzione** — scuole (elementari/medie/superiori/istituti tecnici, ~49-56.000 edifici, tetti ampi); università e poli (~1.900).
**Sanità/Assistenza** — ospedali pubblici, ASL, aziende ospedaliere, IRCCS (>5.900 grandi strutture, 24/7); poliambulatori, sedi territoriali; case di riposo comunali, RSA pubbliche.
**Enti locali** — comuni (municipi, uffici, magazzini, depositi, archivi); province e città metropolitane; regioni (palazzi e sedi decentrate).
**Sicurezza / Difesa** — prefetture, questure, commissariati; Vigili del Fuoco; caserme esercito/marina/aeronautica/carabinieri (>10.000 immobili); Guardia di Finanza; Polizia Penitenziaria e istituti penitenziari; Protezione Civile.
**Giustizia** — tribunali e palazzi di giustizia.
**Enti fiscali/previdenziali** — Agenzia delle Entrate, INPS, INAIL, Camere di Commercio.
**Cultura** — biblioteche pubbliche, musei statali e civici, teatri comunali.
**Sport / tempo libero** — palazzetti dello sport, piscine comunali (consumi costanti), centri sportivi, palestre scolastiche.
**Trasporti** — aeroporti pubblici, porti e Autorità Portuali, stazioni gestite da enti pubblici, autorimesse autobus.
**Idrico / ambiente** — depuratori, acquedotti, impianti di sollevamento idrico, centri raccolta rifiuti comunali, mercati ortofrutticoli comunali.

## Priorità di mercato (fonte: Loris)
1. Scuole · 2. Ospedali e ASL · 3. Piscine comunali · 4. Palazzetti dello sport · 5. Depuratori e acquedotti · 6. Caserme · 7. Municipi e uffici comunali · 8. Università · 9. Magazzini e depositi comunali · 10. Carceri.

**Bonus taratura:** piscine, depuratori, acquedotti, ospedali hanno **carico 24/7** → autoconsumo alto e profili di consumo molto diversi dalle scuole (diurne, stagionali). Ottimo per stressare il motore su rapporti autoconsumo/immesso vari.

## Come li troviamo
- **GSE Atlaimpianti** (dataset pubblico impianti incentivati): localizza impianti reali per comune/potenza/tipo.
- **Amministrazione Trasparente** dell'ente → "Opere pubbliche / Bandi di gara e contratti"; Albo Pretorio.
- Portali gare (tuttogare, MEPA); portali **VIA/VAS** regionali per i grandi impianti.

## Cosa cerchiamo per ogni caso (i campi)
Legenda: **[P]** = pubblico (lo trovo io) · **[L]** = da inserire tu (non pubblico)
Ente/edificio + ubicazione **[P]** · potenza kWp (DC) e kW (AC) **[P]** · moduli (n/modello/W) **[P]** · inverter (n/modello) **[P]** · produzione annua kWh **[P]** · connessione BT/MT + tensione + mono/trifase **[P]** · cabina/trasformatore (sì/no, kVA) **[P]** · accumulo (sì/no, kWh) **[P]** · quadri/unifilare **[P]** · POD **[P]/[L]** · **letture mensili reali (prodotta/immessa/autoconsumo) [L]** · **anagrafica accise (titolare, codice ditta ADM, licenza) [L]**.

## Chi fa cosa
**IO:** trovo i casi pubblici, estraggo i campi [P], normalizzo in schede, li consegno al terminale come fixture reali; segnalo i campi [L] mancanti.
**TERMINALE:** generatore + stress test su migliaia di casi (prova "priva di errori"); aggancia le ancore reali; staging online con dati sintetici.
**LORIS:** conferma le fasce/priorità; per i casi che diventano pilota/cliente procura i campi [L]; segnala enti/impianti specifici.

## Ancore reali già raccolte
- **Parco Bisenzio, Prato** — 3,78 kWp, BT (sotto soglia).
- **Scuola A. Moro, Flero (BS)** — 19,53 kWp, BT (al limite 20 kW), POD IT001E00084365.
- **S.A.Ba.R., Novellara (RE)** — 155 kWp, MT/cabina.
- **CAAB Bologna** — 449,82 kWp, MT 20 kV, cabina + trasformatore 500 kVA, accumulo 210 kWh.
_(prossime: una scuola 30-80 kWp, un ospedale/ASL MT, una piscina/depuratore 24/7, un'università.)_
