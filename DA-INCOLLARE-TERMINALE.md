# DA INCOLLARE NEL TERMINALE — task corrente
_Copia il blocco qui sotto, oppure di' al terminale: «leggi DA-INCOLLARE-TERMINALE.md e procedi». Questo file contiene sempre l'ultima istruzione._

---

Allinea il calcolo alle **istruzioni ufficiali ADM**. Fonte (istruzioni dichiarazione EE, Quadro P): l'accisa è *"l'importo risultante dal prodotto della quantità per l'aliquota, arrotondato alla seconda cifra decimale"*; le addizionali risultano soppresse. Il **diritto di licenza (23,24 €) NON va incluso nella liquidazione** della dichiarazione: è un obbligo separato.

1. **Togli il diritto di licenza dalla liquidazione/saldo** della dichiarazione. Il saldo diventa: `accisa − acconti` (senza il diritto). Nel Quadro P/Q e nell'XML della dichiarazione non deve più comparire il diritto come voce di saldo.

2. **Tieni il diritto come voce SEPARATA e informativa**, chiaramente etichettata "DA VERIFICARE col doganalista — eventuale obbligo separato, non nella liquidazione". Facilmente riattivabile se il doganalista conferma che va incluso. Non entra nel totale della dichiarazione.

3. **Aggiorna la regressione**: il caso assoggettato 45 kW ora ha **accisa 187,88** e **saldo 187,88** (acconti = 0), NON più 211,12. Aggiorna i test con i nuovi numeri attesi. Le ancore FV esenti restano a **0** (accisa 0, e ora anche nessun diritto nel saldo).

4. **Ri-esegui**: motore, suite, 8 ancore reali, e uno stress rapido (100k) — tutto verde. Conferma che l'XML resta valido contro `EnergiaElettrica_2021.xsd`.

Fermati e mostrami: i nuovi numeri del caso 45 kW (accisa e saldo), l'esito delle 8 ancore, i test verdi, e conferma che il diritto non compare più nella liquidazione ma resta come voce separata etichettata.
