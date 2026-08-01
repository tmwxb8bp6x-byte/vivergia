# Vivergia — Motore Dogane (Blocco 1, v0)

Il cuore del beachhead: prende i dati di un impianto e genera la dichiarazione
di consumo di energia elettrica in due forme:
- **PDF** — copia leggibile che il cliente rivede, conferma e archivia;
- **XML** — annuale in tracciato ADM `EnergiaElettrica_2021.xsd`; semestrale
  2026 provvisorio finche' non arriva l'XSD specifico.

Modello scelto: Vivergia prepara al 100%, **il cliente accetta, conferma e invia** col suo SPID.

## Come si esegue
```bash
pip install -r requirements.txt
python3 main.py
```
Produce `dichiarazione_esempio.pdf` e `dichiarazione_esempio.xml`.

## File
- `modello.py` — struttura dati (titolare, impianto, contatori, energia mensile) + validazioni.
- `calcolo.py` — autoconsumo, regimi fiscali, accisa, quadri. **Aliquota
  assoggettato e diritto licenza = parametri**, diritto da verificare col
  doganalista.
- `genera.py` — generazione XML (tracciato) e PDF (weasyprint).
- Annuale FV esente: root `EnergiaElettrica`, quadri `A/G`, validabile contro
  `backend/schema/EnergiaElettrica_2021.xsd` dal backend.
- Annuale assoggettato: root `EnergiaElettrica`, quadri `A/G/M/P/Q`, validabile contro
  `backend/schema/EnergiaElettrica_2021.xsd` dal backend.
- Sotto soglia: il backend non genera XML accise.
- Semestrale 2026: XML provvisorio etichettato su modello officine
  `semestrale_2026_*`, frontespizio anno/semestre, quadri mensili `A/G`,
  autoconsumo FV per differenza e accisa `0` per `rinnovabili_uso_esente`;
  non validato contro XSD finche' non arriva lo schema 2026.
- `main.py` — demo con un impianto FV 45 kW in regime rinnovabili uso esente.

## Cosa è REALE e cosa è da agganciare
REALE e funzionante ora:
- pipeline dati -> calcolo -> PDF + XML annuale ADM validato dal backend, con
  validazioni.
- FV >20 kW default `rinnovabili_uso_esente`: accisa `0`, diritto licenza non
  inserito come dovuto.
- Percorso `assoggettato` mantenuto: fixture 45 kW con regressione
  `187.88/187.88` (diritto licenza separato, non nel saldo).
- Scadenze dichiarative centralizzate in `parametri_fiscali.py`: annuale solo
  fino al 2025; dal 2026 solo `SEM1`/`SEM2`. `SEM1` scade `30/09`, `SEM2`
  scade `31/03` anno successivo.

Da agganciare (serve un input esterno, NON riscrittura):
- [ ] **XSD semestrale 2026** da Area Riservata ADM o da inDogana.
- [ ] **Diritto licenza e mapping codici/quadri** → dal doganalista.
- [ ] **Import dati** da GSE/DSO/contatori (oggi inseriti a mano nella demo).
- [x] **Area clienti** web + onboarding attorno a questo motore, con
  scadenzario e flusso SPID cliente.
- [ ] **Invio**: hand-off al portale ADM col SPID del cliente (o S2S) — chiavi reali lato Vivergia/cliente.

## Nota legale
La dichiarazione è del titolare (cliente): la rivede, conferma e invia lui.
Vivergia risponde civilmente della correttezza di ciò che prepara; il penale resta sul dichiarante.
Da blindare con doganalista + avvocato.
