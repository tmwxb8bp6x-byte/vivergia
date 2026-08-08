# Q100 Grafica FV - Stato runtime

## Metodo

- Check eseguito sugli output prodotti dai generatori reali, non su mockup del check.
- Screenshot esclusivamente con Playwright Chromium; il PNG e' l'evidenza dello screenshot Playwright.
- PASS bbox richiede count > 0, bbox validi e nessuna sovrapposizione parziale; contenimento ammesso.
- Output: BOZZA DA VALIDARE; nessuna firma, trasmissione, deposito o bancabilita' automatica.

Golden referenziato: `/Users/lorisflorio/Downloads/VIVERGIA-Q100-GOLDEN-DATASET-GRAFICA-FV-20260808-CLEAN.zip`

## Controlli

- Collision runtime: **PASS** (fixture Via Bidone; violazioni: 0)
- 3D render smoke Playwright: **PASS** (output reale `disegni.three_production.build_three_production_demo`)
- Screenshot tavole complessivo: **VER** (VER onesto: non tutte le tavole espongono bbox semantici)

## Tavole

| Tavola | Stato | BBox | Generatore | Funzione | Evidenza |
|---|---|---|---|---|---|
| D1 | PASS | PASS | disegni/unifilare_generatore.py | graph_to_svg | `storage/q100-runtime/tavole/D1.png` |
| D2 | VER | VER | non presente | VER | `nessuna` |
| D3 | PASS | PASS | disegni/schemi_quadri.py | quadri_to_svg | `storage/q100-runtime/tavole/D3.png` |
| D4 | PASS | PASS | disegni/layout_moduli.py | layout_to_svg | `storage/q100-runtime/tavole/D4.png` |
| D5 | PASS | PASS | disegni/planimetria_elettrica.py | planimetria_elettrica_svg | `storage/q100-runtime/tavole/D5.png` |
| D6 | VER | VER_NO_BBOX_METADATA | non richiesto in questa versione | VER | `storage/q100-runtime/tavole/D6.png` |
| D7 | VER | VER_NO_BBOX_METADATA | disegni/three_production.py | _production_html | `storage/q100-runtime/tavole/D7.png` |
| D8 | VER | VER_PDF_NON_HTML_SVG | disegni/fascicolo_d8.py | VER_PDF | `nessuna` |

## Lettura

- D1, D3, D4 e D5 sono PASS su SVG generati dalle rispettive funzioni reali e verificati con Playwright.
- D7 è VER: la scena reale è renderizzata in canvas; il generatore espone il canvas ma non coordinate DOM per singoli oggetti, quindi non viene promosso artificialmente a PASS.
- D2 è VER per sorgente assente; D6 è VER perché non ha un generatore bbox richiesto; D8 è VER perché PDF e non SVG/HTML per questo check stretto.
