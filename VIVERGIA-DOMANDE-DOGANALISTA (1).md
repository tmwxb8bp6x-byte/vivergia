# Vivergia — Domande per il doganalista (accise energia elettrica)
_Punti da confermare prima dell'operatività. Ancorati ai valori realmente usati nel nostro software e alle fonti ADM (istruzioni EE 2025; circolare n. 20/2026 del 31/07/2026)._

**Contesto.** Prepariamo, su delega del titolare, le dichiarazioni di consumo per officine elettriche fotovoltaiche. Il titolare resta il dichiarante e invia con il proprio SPID sul PUDM. Queste domande servono a confermare regime, codici e scadenze prima di operare con clienti reali.

## 1. Regime FV — esenzione
- Confermate che un impianto FV con potenza **>20 kW** è "officina di produzione da fonti rinnovabili — uso proprio esente" e che l'energia autoconsumata è **esente da accisa** (accisa dovuta = 0)?
- Per queste officine si compilano i **soli quadri pertinenti** (produzione / energia ceduta) e il **quadro L non è richiesto** (circolare 20/2026): confermate?
- Esistono casi in cui parte dell'autoconsumo FV diventa **assoggettato** (usi non esenti, cessione a terzi)? Come si trattano?

## 2. Obbligo di licenza e soglia
- L'officina FV >20 kW deve comunque **ottenere la licenza** di officina elettrica e **presentare la dichiarazione**, anche con accisa 0?
- La soglia dei 20 kW si riferisce alla **potenza disponibile** o alla potenza nominale / di picco? Come si conta per un impianto FV?

## 3. Codici della dichiarazione
Nel nostro XML usiamo i codici seguenti: confermate quelli corretti per una officina FV?
- **TipoSogg** (soggetto obbligato con licenza): valore corretto?
- **CodAtt** (codice attività): quale per la produzione FV?
- **Codice ditta / accisa**: formato `AAE12345C` (2 lettere provincia + `E` + 5 cifre + lettera di controllo) — confermato?
- **CodCat** nel quadro dell'energia ceduta: quale?
- **Capitolo / Articolo** di bilancio dell'accisa EE (per il percorso assoggettato): valori corretti?

## 4. Diritto di licenza / canone
- Esiste un **diritto annuale di licenza** o un **canone di abbonamento** per l'officina FV rinnovabili-esente? Con quale importo attuale?
- (Il valore **23,24 €** che circola NON ci è stato confermato dalle istruzioni: è ancora attuale? si applica a questo tipo di officina?)

## 5. Aliquota (solo percorso assoggettato)
- Per il consumo **assoggettato non domestico**, l'aliquota accisa EE vigente è **0,0125 €/kWh**? Esistono fasce o casi diversi rilevanti?

## 6. Regime 2026 = semestrale
- Confermate che **dal 2026** l'officina presenta la dichiarazione **semestrale** (non più annuale)?
- Scadenze: **1° semestre → 30/09**; **2° semestre → ?** (confermare la data esatta, anche per l'anno transitorio 2026 → è 31/03/2027?).
- Sequenza corretta nel passaggio: **annuale 2025** entro 31/03/2026, poi **semestrale dal 2026**?
- Regole del campo "**Debito all'inizio del semestre**" per il primo semestre.

## 7. Metodo autoconsumo
- Quando l'autoconsumo non è misurato direttamente, è corretto determinarlo **per differenza** (prodotta − ceduta) e indicarlo come kWh calcolato **senza** matricola / letture (circolare 20/2026, punto 1)?

## 8. Delega / conto terzi
- Un terzo (noi, come software su delega) può **predisporre** la dichiarazione, mentre il **titolare la invia** con il proprio SPID? Ci sono vincoli su chi predispone, sottoscrive o invia?
- In prospettiva, per l'invio automatico **S2S** (web service ADM / inDogana): chi risulta mittente e sottoscrittore, e con quale firma/certificato?

---
_Nota: dove il software oggi usa valori provvisori (codici, aliquota, diritto di licenza), la vostra conferma sostituisce i placeholder. Non ci serve nulla di più della conferma punto per punto._
