# Q100 Grafica FV - Stato runtime

## Metodo

- D6/D7/D8 sono verificati sul codice e sugli output dei generatori reali.
- Screenshot esclusivamente Playwright Chromium; i PNG sono screenshot Playwright.
- D7: overlay SVG con bbox 2D proiettati dai vertici della geometria Three.js mediante `camera.project`.
- PASS bbox: count > 0, valori validi, nessun overlap parziale; contenimento ammesso.
- D8 non riceve bbox: eredita solo dalla validazione delle sorgenti prima dell impaginazione.
- Output: BOZZA DA VALIDARE; nessuna firma, trasmissione, deposito o bancabilita automatica.

Golden referenziato: `/Users/lorisflorio/Downloads/VIVERGIA-Q100-GOLDEN-DATASET-GRAFICA-FV-20260808-CLEAN.zip`

## Esiti

- Collision runtime: **PASS**
- 3D render smoke: **PASS**
- D8 via sorgente: **PASS_VIA_SORGENTE**

## Tavole

| Tavola | Stato | BBox | Generatore | Funzione | Evidenza |
|---|---|---|---|---|---|
| D1 | PASS | PASS | disegni/unifilare_generatore.py | graph_to_svg | `storage/q100-runtime/tavole/D1.png` |
| D2 | VER | VER | non presente | VER | `nessuna` |
| D3 | PASS | PASS | disegni/schemi_quadri.py | quadri_to_svg | `storage/q100-runtime/tavole/D3.png` |
| D4 | PASS | PASS | disegni/layout_moduli.py | layout_to_svg | `storage/q100-runtime/tavole/D4.png` |
| D5 | PASS | PASS | disegni/planimetria_elettrica.py | planimetria_elettrica_svg | `storage/q100-runtime/tavole/D5.png` |
| D6 | PASS | PASS | strutturale/motore.py | report_svg | `storage/q100-runtime/tavole/D6.png` |
| D7 | PASS | PASS | disegni/three_production.py | _production_html | `storage/q100-runtime/tavole/D7.png` |
| D8 | VER | VER_PDF_NON_HTML_SVG | disegni/fascicolo_d8.py | VER_PDF | `nessuna` |

## D8 - sorgenti validate

| Sorgente | Stato |
|---|---|
| D1 | PASS |
| D3 | PASS |
| D4 | PASS |
| D5 | PASS |
| D6 | PASS |
| D7 | PASS |

Il PDF D8 non viene analizzato come DOM: `PASS_VIA_SORGENTE` significa che le sorgenti SVG/HTML reali richieste hanno superato il run Playwright.
