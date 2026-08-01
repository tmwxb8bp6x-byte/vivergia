# Riferimenti ADM - cache locale

Questa cartella contiene una cache locale non versionata dei riferimenti ADM
scaricati per la Fase 1 del runbook Dogane.

Regola repository:

- PDF, ZIP, XLSX, JAR, JNLP e HTML scaricati da ADM restano ignorati da git.
- Nel repository entra solo questo README, `manifest.json`, il codice validatore
  e gli XSD copiati in `backend/schema/`.

Esito Fase 1:

- Ultimo XSD pubblico trovato: `Dichiarazione Energia Elettrica 2024 ok xsd.zip`.
- Lo ZIP contiene `EnergiaElettrica_2021.xsd` e i tipi collegati.
- Lo schema e' stato copiato in `backend/schema/EnergiaElettrica.xsd`.
- La pagina ADM ambiente prova indica che la documentazione tecnica relativa
  alle dichiarazioni successive al 2024 e' disponibile solo da Area Riservata
  ADM, servizio Toolbox.
- Non sono stati trovati JAR/JNLP pubblici del software di compilazione da cui
  estrarre uno schema 2025/2026.
- La semestrale 2026 risulta pubblicata da ADM con circolare, determinazione e
  allegati specifici per energia elettrica/officine, ma non con XSD pubblico
  scaricabile.

Gap operativo:

Serve accesso operatore ADM all'Area Riservata/Toolbox per verificare o
recuperare l'eventuale schema tecnico successivo al 2024 e il pacchetto software
di compilazione piu' recente.
