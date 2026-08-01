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

## Da validare col doganalista

Punti tecnici oggi usati per generare un XML annuale valido contro lo XSD 2021,
ma da confermare prima di qualunque uso reale:

- `TipoSogg=L`.
- `CodAtt=02`.
- `Cap=1411` / `Art=01`.
- `CodCat=L219` come placeholder di test.
- Collocazione del diritto di licenza nel Quadro `Q`.
- Regime annuale vs semestrale 2026 e relativo tracciato.
- Aliquota accisa e diritto licenza: restano parametri placeholder.
