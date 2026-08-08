# Q100 Grafica FV - Stato runtime

Generato: 2026-08-08T15:07:25

Golden usato: `/Users/lorisflorio/Downloads/VIVERGIA-Q100-GOLDEN-DATASET-GRAFICA-FV-20260808-CLEAN.zip`

## Esito onesto

Il runtime è stato eseguito senza usare il golden dataset pesante come fixture di test. Il golden resta solo riferimento e tracciabilità.

| Controllo | Stato | Evidenza |
|---|---|---|
| Collisione moduli/ostacoli/bordi falda | **PASS** | Via Bidone fixture runtime; 8 moduli, 0 violazioni |
| Screenshot tavole D1-D8 | **VER** | Pixel non vuoti verificati; D2 sorgente runtime assente; bbox semantici assenti nelle tavole legacy |
| 3D render smoke | **PASS** | Via Bidone fixture runtime; 9 asset, pixel non vuoti, camera renderizzata |

## Matrice casi golden

| Caso | Collisione | Screenshot D1-D8 | 3D smoke | Nota |
|---|---|---|---|---|
| Via Bidone CAD/3D/tetti | PASS | VER_NON_APPLICABILE | PASS | Input minimo runtime eseguito |
| Bondeno/Gavello | VER | VER | VER | Evidenze documentali, input runtime non associato |
| Podenzano 5MW | VER | VER | VER | Evidenze documentali, input runtime non associato |
| Pontecorvo VIA064 | VER | VER | VER | Evidenze documentali, input runtime non associato |
| Dossena D1-D8 | VER | VER | VER | D1/D3/D4/D5/D6/D7 non vuoti; D2 assente; D8 pixel verificati via `pdftoppm` |
| Teatro layout | VER | VER | VER | Input runtime non associato |
| Zoagli GSE | VER | VER | VER | Input runtime non associato |
| V13 Q97 curato | VER | VER | VER | Gate evidenze, non input CAD runtime |
| Computo/distinta FV | VER | VER | VER | Fuori dal controllo geometrico |
| Voice AI preview | VER | VER | VER | Solo preview, non tavola CAD |

## Dettaglio tavole

| Tavola | Pixel | Bbox | Stato |
|---|---:|---|---|
| D1 | 439 non bianchi | VER_NO_BBOX_METADATA | VER |
| D2 | sorgente assente | VER | VER |
| D3 | 697 non bianchi | VER_NO_BBOX_METADATA | VER |
| D4 | 2532 non bianchi | VER_NO_BBOX_METADATA | VER |
| D5 | 1959 non bianchi | VER_NO_BBOX_METADATA | VER |
| D6 | 245 non bianchi | VER_NO_BBOX_METADATA | VER |
| D7 | 4800 non bianchi | VER_NO_BBOX_METADATA | VER |
| D8 | 742 non bianchi | VER_PDF_BBOX_NON_DISPONIBILE | VER |

Le immagini di evidenza sono in `storage/q100-runtime/evidence/`. I risultati sono tracciati dal modulo `backend/q100_runtime_checks.py`; il test è `tests/test_q100_runtime_graphics.py`.

## Limiti

- Output: `BOZZA DA VALIDARE`.
- Nessuna firma, trasmissione o deposito.
- Nessuna resa bancabile e nessuna modifica silenziosa del layout.
- Il controllo bbox diventerà `PASS` solo dopo che il renderer produrrà metadati semantici per gli elementi grafici.
