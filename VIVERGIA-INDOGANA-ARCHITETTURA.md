# VIVERGIA — Architettura inDogana (trasmissione Dogane)
### 28 luglio 2026 · impostazione voluta da Loris + punti da confermare con inDogana

## COME LO VOGLIAMO (target)
- **inDogana è il motore dietro le quinte; il front è marchiato Vivergia.** Il cliente vede Vivergia, inDogana sta sullo sfondo → uso **conto terzi**, non rivendita del prodotto inDogana.
- inDogana ci fornisce il **canale S2S** (il web service): il nostro programma Vivergia vi accede e **invia i dati** delle pratiche Dogane.
- **Chi invia cosa:**
  - Dove **NON serve il professionista** (amministrative — Dogane e simili, **Regime B**): l'invio **si presenta come Vivergia** (motore inDogana dietro).
  - Dove **serve il professionista** (**Regime A**): se ne occupano **i professionisti** sul portale.
  → coerente con `VIVERGIA-REGOLE` (regole 3-4).

## COERENZA CON LA RESPONSABILITÀ (Regola 6)
Anche se trasmettiamo noi via inDogana S2S **su delega**, il **cliente resta il dichiarante** (ha confermato/adottato la dichiarazione) — come un commercialista che trasmette via Entratel per il contribuente. Trasmettere ≠ essere l'autore della dichiarazione.
Da definire tecnicamente **quale canale**: **(a)** il cliente invia lui via SPID (U2S), oppure **(b)** Vivergia trasmette su delega via inDogana (S2S → serve certificato + delega). Punto già aperto in `VIVERGIA-DELEGA-ONBOARDING-BLOCCO2`.

## DA CONFERMARE CON INDOGANA (domande già pronte nell'email tecnica)
- Ci danno accesso **S2S** al nostro programma? Come ci si integra (endpoint/WSDL, certificato)?
- **Multi-cliente / deleghe** sotto il nostro account (conto terzi)? Quante pratiche/mese regge?
- **Front marchiato Vivergia** con inDogana dietro: ammesso? (loro dissero "non white-label **da rivendere**" → confermare che il **conto-terzi col nostro brand** va bene).
- Copre EE **annuale + semestrale 2026**; costo a pacchetti di codici ditta.

_Le domande sono già nel file **Email-Studio-Dogane-Domande-Tecniche-API**, pronto da inviare._

## STATO
"Dobbiamo capire come funziona inDogana" → servono le risposte della loro parte tecnica (call/email in corso). Questo doc è il **target**; si conferma coi loro riscontri.
