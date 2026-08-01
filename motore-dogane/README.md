# Vivergia — Motore Dogane (Blocco 1, v0)

Il cuore del beachhead: prende i dati di un impianto e genera la **dichiarazione
annuale di consumo di energia elettrica** in due forme:
- **PDF** — copia leggibile che il cliente rivede, conferma e archivia;
- **XML** — il file tecnico per l'invio (struttura da allineare all'XSD ufficiale ADM).

Modello scelto: Vivergia prepara al 100%, **il cliente accetta, conferma e invia** col suo SPID.

## Come si esegue
```bash
pip install -r requirements.txt
python3 main.py
```
Produce `dichiarazione_esempio.pdf` e `dichiarazione_esempio.xml`.

## File
- `modello.py` — struttura dati (titolare, impianto, contatori, energia mensile) + validazioni.
- `calcolo.py` — autoconsumo, accisa, quadri A..Q. **Aliquote/esenzioni = parametri**, da confermare col doganalista.
- `genera.py` — generazione XML (tracciato) e PDF (weasyprint).
- `main.py` — demo con un impianto 45 kW.

## Cosa è REALE e cosa è da agganciare
REALE e funzionante ora:
- pipeline dati → calcolo → PDF + XML, con validazioni.

Da agganciare (serve un input esterno, NON riscrittura):
- [ ] **XSD ufficiale ADM** (`EnergiaElettrica.xsd`) → allineare la struttura XML.
- [ ] **Regime accise FV** (aliquota + esenzione autoconsumo) → dal doganalista.
- [ ] **Import dati** da GSE/DSO/contatori (oggi inseriti a mano nella demo).
- [ ] **Area clienti** web + onboarding attorno a questo motore (prossimo blocco).
- [ ] **Invio**: hand-off al portale ADM col SPID del cliente (o S2S) — chiavi reali lato Vivergia/cliente.

## Nota legale
La dichiarazione è del titolare (cliente): la rivede, conferma e invia lui.
Vivergia risponde civilmente della correttezza di ciò che prepara; il penale resta sul dichiarante.
Da blindare con doganalista + avvocato.
