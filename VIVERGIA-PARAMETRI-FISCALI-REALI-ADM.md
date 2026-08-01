# VIVERGIA — Parametri fiscali reali e correzione regime (fonte ADM)
_Riferimento autorevole che sostituisce i placeholder. Da leggere e applicare nel motore._
_Fonti (in `backend/riferimenti-adm/`): istruzioni ADM dichiarazione energia elettrica 2025; **circolare ADM n. 20/2026 del 31/07/2026** (chiarimenti dichiarazioni semestrali); istruzioni officine semestrale 2026; Determinazioni Direttoriali 217477/217479-RU del 09/04/2026._

## 1. Correzione chiave: il fotovoltaico è ESENTE
Un impianto FV oltre 20 kW è "**officina di produzione da fonti rinnovabili — uso proprio esente**" (istruzioni EE, frontespizio). L'energia autoconsumata da fonte rinnovabile è **esente da accisa** (artt. 52-53 TUA). La **circolare 20/2026** chiarisce inoltre che per queste officine **il quadro L non è richiesto** (art. 53, comma 2, lett. a, TUA).
→ Per il FV: **accisa dovuta = 0.** La dichiarazione resta **obbligatoria** (licenza + presentazione + scadenze), ma non c'è imposta sull'autoconsumo.

Il caso 45 kW attuale con accisa €187,88 è un caso **assoggettato** (energia tassabile, non rinnovabile): va tenuto come fixture tecnica del percorso assoggettato, **non** come rappresentazione di un FV reale.

## 2. Due regimi da modellare
Aggiungi a Impianto/Dichiarazione un attributo di **regime**, derivato dai dati impianto (fonte + potenza + uso):
- **`rinnovabili_uso_esente`** (FV/eolico/idro… >20 kW, autoconsumo proprio):
  - accisa dovuta = **0**;
  - quadri **A (produzione)** e **G (energia ceduta)**;
  - autoconsumo determinato **per differenza** (prodotta − ceduta): nei quadri per differenza **non** valorizzare matricola / lettura iniziale / finale / costante, indica solo i kWh calcolati (chiarimenti 20/2026, punto 1);
  - **quadro L non richiesto** (chiarimenti 20/2026, punto 2);
  - nessun M/P con imposta.
- **`assoggettato`** (officine non rinnovabili / energia tassabile): resta la logica attuale (quadri M/P/Q, aliquota vigente). Il 45 kW synthetic appartiene qui.

Default: impianto fotovoltaico → `rinnovabili_uso_esente`.

## 3. Parametri
- **Aliquota accisa**: non è un valore fisso nelle istruzioni ("aliquota di accisa vigente"). Per il consumo **assoggettato non domestico** vale `0,0125 €/kWh` (= 12,50 €/MWh). Tienila parametrica in `parametri_fiscali.py`. Per il regime esente è ininfluente (accisa 0).
- **Diritto di licenza 23,24 €**: **NON confermato** dai documenti ADM letti (si cita solo un "canone di abbonamento annuale"). Tienilo come placeholder marcato "DA VERIFICARE col doganalista - eventuale obbligo separato, non nella liquidazione"; per le officine rinnovabili-esenti potrebbe non applicarsi. Non inserirlo nella liquidazione o nel saldo della dichiarazione.
- **Esenzione domestica 150 kWh/mese**: esiste per le abitazioni di residenza con potenza ≤3 kW (quadro L, rigo L9). Non è il caso officina, ma mappala se servirà il residenziale.

## 4. Periodo 2026 = SEMESTRALE
Dal 2026 le officine presentano la dichiarazione **semestrale** (nuovi modelli: Determinazioni 217477/217479-RU del 09/04/2026; circolare 9/2026; chiarimenti 20/2026).
- `periodo` = annualità + **1° o 2° semestre**.
- Struttura quadri come l'annuale, con **suddivisione mensile** dei consumi.
- Modelli e istruzioni ufficiali già in `backend/riferimenti-adm/` (`semestrale_2026_*`).
- **Non esiste ancora un XSD 2026 pubblico** → genera l'XML semestrale secondo la struttura del **modello ufficiale**, marcato **provvisorio**, in attesa dell'XSD (Area Riservata ADM / inDogana).
- Campo "Debito all'inizio del semestre": vedi chiarimenti 20/2026, punto 3 (regola specifica per il primo semestre).
- L'**annuale** resta valido per le annualità precedenti / dove applicabile.

## 5. Codice accisa (formato reale)
`AAE12345C` — 2 lettere provincia + `E` (settore energia elettrica) + 5 cifre + 1 lettera di controllo (istruzioni EE). Adegua il placeholder `SYN45000A` a questo formato (es. `TOE45000C`), etichettato come fittizio.

## 6. Fixture e test da aggiungere
- **FV rinnovabili uso esente** (es. 45 kW FV): accisa dovuta = **0**, quadri A/G, nessun M/P → nuovo test.
- **Assoggettato** (45 kW synthetic esistente): regressione **187,88 / 187,88** sul percorso assoggettato; il diritto licenza resta voce separata informativa.
- **Sotto soglia ≤20 kW**: resta "non dovuta" (già presente).
- (Quando pronto) **semestrale 2026**: genera per un caso officina e valida strutturalmente contro il modello (provvisorio, senza XSD).

## 7. Cosa NON fare
- Non eliminare il percorso assoggettato (serve per le officine non rinnovabili).
- Non inventare l'XSD 2026.
- Non asserire il diritto 23,24 € come dovuto finché non confermato.
- Parametri fiscali sempre in `parametri_fiscali.py`, mai hardcoded.

## 8. Messaggio di prodotto (conseguenza)
Il valore del beachhead non è "calcolare/ridurre l'accisa" (per il FV è zero), ma gestire una **compliance obbligatoria**: licenza officina, dichiarazione (dal 2026 semestrale), scadenze e sanzioni in caso di omissione. Vivergia toglie quell'onere. Aggiornare in coerenza i testi dell'area cliente (niente enfasi su "imposta da pagare": enfasi su "adempimento obbligatorio gestito, in regola e nei termini").
