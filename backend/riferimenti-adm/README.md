# Riferimenti ADM - cache locale

Questa cartella contiene una cache locale non versionata dei riferimenti ADM
scaricati per la Fase 1 del runbook Dogane.

Regola repository:

- PDF, ZIP, XLSX, JAR, JNLP e HTML scaricati da ADM restano ignorati da git.
- Nel repository entra solo questo README, `manifest.json`, il codice validatore
  e gli XSD versionati copiati in `backend/schema/`.

Esito Fase 1:

- Ultimo XSD pubblico trovato: `Dichiarazione Energia Elettrica 2024 ok xsd.zip`.
- Lo ZIP contiene `EnergiaElettrica_2021.xsd` e i tipi collegati.
- Lo schema e' stato copiato mantenendo il nome reale versionato:
  `backend/schema/EnergiaElettrica_2021.xsd`.
- Il codice applicativo lo referenzia tramite `XSD_CORRENTE` in
  `backend/validators/adm_xml.py`.
- La pagina ADM ambiente prova indica che la documentazione tecnica relativa
  alle dichiarazioni successive al 2024 e' disponibile solo da Area Riservata
  ADM, servizio Toolbox.
- Non sono stati trovati JAR/JNLP pubblici del software di compilazione da cui
  estrarre uno schema 2025/2026.
- La semestrale 2026 risulta pubblicata da ADM con circolare, determinazione e
  allegati specifici per energia elettrica/officine, ma non con XSD pubblico
  scaricabile.
- Decisione operativa: in Fase 3 validare l'XML annuale contro
  `EnergiaElettrica_2021.xsd`; il semestrale 2026 resta provvisorio ed
  etichettato finche' non arriva il suo XSD.

Gap operativo:

Serve accesso operatore ADM all'Area Riservata/Toolbox per verificare o
recuperare l'eventuale schema tecnico successivo al 2024 e il pacchetto software
di compilazione piu' recente.

Serve inoltre recuperare l'XSD semestrale 2026 da Area Riservata ADM o da
inDogana.

## Correzione fiscale applicata

Riferimento locale: `VIVERGIA-PARAMETRI-FISCALI-REALI-ADM.md`, basato sui
documenti ADM in questa cache, incluse istruzioni annuali EE 2025, istruzioni
officine semestrale 2026, determinazioni 217477/217479-RU del 09/04/2026 e
circolare ADM 20/2026 del 31/07/2026.

Regole implementate:

- FV >20 kW in uso proprio: `rinnovabili_uso_esente`.
- Accisa FV esente: `0`.
- XML annuale FV esente: quadri `A` e `G`; niente `L`, niente `M/P` con
  imposta.
- Autoconsumo FV: per differenza `prodotta - ceduta`.
- Assoggettato: percorso separato mantenuto con `M/P/Q` e aliquota parametrica.
- Codice ditta placeholder adeguato al formato `AAE12345C`
  (`TOE45000C`, `TOE45001D` nei seed).
- Semestrale 2026: modello provvisorio, senza XSD pubblico 2026.
- Scadenze da istruzioni/chiarimenti ADM: annuale solo fino all'anno d'imposta
  2025; dal 2026 il regime e' semestrale. `SEM1` entro fine settembre
  dell'anno corrente (`30/09`), `SEM2` entro fine marzo dell'anno successivo
  (`31/03`); per `SEM2 2026` la data operativa e' `31/03/2027`.
- Generatore semestrale implementato in modo provvisorio su modello officine
  2026: frontespizio, quadri mensili `A/G`, autoconsumo FV per differenza,
  accisa `0` per `rinnovabili_uso_esente`; nessuna validazione XSD 2026.

## Da validare col doganalista

Punti tecnici ancora da confermare prima di qualunque uso reale:

- `TipoSogg=L`.
- `CodAtt=01/02` nei casi misti o non standard.
- `Cap=1411` / `Art=01`.
- `CodCat=L219` come placeholder di test.
- Collocazione del diritto di licenza nei riepiloghi, se dovuto.
- Regime semestrale 2026 e relativo tracciato definitivo.
- Aliquota assoggettato e diritto licenza: il diritto resta `DA_VERIFICARE`.
