# Vivergia — Domande per il doganalista (accise energia elettrica)
_Punti da confermare prima dell'operatività. Ancorati ai valori realmente usati nel software e alle fonti ADM (istruzioni EE 2025; circolare n. 20/2026 del 31/07/2026)._

**Contesto.** Prepariamo, su delega del titolare, le dichiarazioni di consumo per officine elettriche fotovoltaiche. Il titolare resta il dichiarante e invia con il proprio SPID sul PUDM. Il calcolo che facciamo segue le istruzioni ADM (Quadro P): **imposta = quantità assoggettata × aliquota vigente, arrotondata alla seconda cifra decimale**. Le domande servono a confermare regime, valori e codici.

## 1. Regime FV — esenzione
- Confermate che un impianto FV **>20 kW** è "officina di produzione da fonti rinnovabili — uso proprio esente" e che l'energia autoconsumata è **esente da accisa** (accisa dovuta = 0)?
- Per queste officine si compilano i **soli quadri pertinenti** (produzione / energia ceduta) e il **quadro L non è richiesto** (circolare 20/2026): confermate?
- Esistono casi in cui parte dell'autoconsumo FV diventa **assoggettato**? Come si trattano?

## 2. Obbligo di licenza e soglia
- L'officina FV >20 kW deve comunque **ottenere la licenza** e **presentare la dichiarazione**, anche con accisa 0?
- La soglia dei 20 kW è **potenza disponibile** o nominale/di picco? Come si conta per il FV?

## 3. Codici della dichiarazione
Confermate i codici corretti per una officina FV?
- **TipoSogg** (soggetto obbligato con licenza); **CodAtt** (codice attività per produzione FV); **codice ditta/accisa** formato `AAE12345C`; **CodCat** nel quadro dell'energia ceduta; **Capitolo/Articolo** di bilancio dell'accisa EE (per il percorso assoggettato).

## 4. Diritto di licenza — punto chiave da confermare
- Le **istruzioni di calcolo (Quadro P) non includono il diritto di licenza** nella liquidazione dell'accisa, e le addizionali risultano soppresse. **Confermate che il diritto annuale di licenza (art. 63 TUA) è un obbligo SEPARATO, NON parte della liquidazione della dichiarazione di consumo** (quindi non va nel Quadro P/Q né nel saldo della dichiarazione)?
- Qual è l'**importo attuale** del diritto (il valore **23,24 €** è ancora corretto?), come e quando si versa?
- Si applica anche all'**officina FV rinnovabili a uso proprio esente**, o no?

## 5. Aliquota — valore attuale da confermare
- Le istruzioni dicono "aliquota **vigente**". Confermate il **valore attuale** dell'aliquota di accisa EE per i consumi in **locali e luoghi diversi dalle abitazioni** (assoggettato non domestico): è **0,0125 €/kWh**?
- Esistono **fasce/scaglioni** o casi diversi rilevanti?
- (Per il FV a uso proprio esente è ininfluente: accisa 0. Serve solo per il percorso assoggettato.)

## 6. Arrotondamento
- Confermate che l'imposta va **arrotondata alla seconda cifra decimale** con arrotondamento commerciale standard (metà per eccesso, HALF_UP)? Usiamo questo.

## 7. Regime 2026 = semestrale
- Confermate che **dal 2026** l'officina presenta la dichiarazione **semestrale** (non annuale)?
- Scadenze: **1° semestre → 30/09**; **2° semestre → ?** (confermare la data, anche per il 2026 transitorio → 31/03/2027?).
- Sequenza: **annuale 2025** entro 31/03/2026, poi **semestrale dal 2026**? Regola del campo "Debito all'inizio del semestre" per il primo semestre.

## 8. Metodo autoconsumo e delega
- Autoconsumo non misurato direttamente: corretto determinarlo **per differenza** (prodotta − ceduta), come kWh calcolato senza matricola/letture (chiarimenti 20/2026, punto 1)?
- Un terzo (software su delega) può **predisporre** la dichiarazione mentre il **titolare invia** col proprio SPID? Vincoli su chi predispone/sottoscrive/invia? Per l'invio automatico **S2S**: chi risulta mittente/sottoscrittore e con quale firma/certificato?

---
_Le vostre conferme sostituiscono i valori provvisori del software (aliquota, diritto, codici). Ci basta la conferma punto per punto._
