# Fonti nazionali gratuite

Snapshot e manifest M6: ogni dato deve conservare `fonte_url`, atto, ambito,
anno, versione e `data_ingest`. `VER` significa che il dato non e' stato
verificato o che manca un identificativo sufficiente.

- Catasto: Agenzia delle Entrate INSPIRE WMS/WFS, scope Italia. Visura
  nominativa esclusa: richiede SISTER/SPID del professionista.
- SITAP / Vincoli in Rete: [SITAP](https://sitap.cultura.gov.it/). L'endpoint
  WMS non viene assunto senza un GetCapabilities ufficiale.
- IdroGeo: [ISPRA GeoServer](https://sdi.isprambiente.it/geoserver/ows).
- Sismica: [Protezione Civile](https://rischi.protezionecivile.gov.it/it/approfondimento/classificazione-sismica/)
  e layer INGV/DPC interrogabile via REST ISPRA.
- CEI 0-21/0-16: sono memorizzati solo valori e riferimenti di articolo, non il
  testo protetto. Tutte le soglie restano `VER` fino al riscontro sull'edizione
  ufficiale.
- Moduli CEC/pvlib: 21.535 record; provenienza per campo in
  `field_provenance`. Il peso in kg resta `VER`.
- Prezzario Puglia 2025: ingest canonico e scope regionale predisposti. Il
  download CKAN e' registrato in `prezzari/puglia/manifest-2025.json`; nessuna
  riga viene importata finche' la risorsa non restituisce il CSV/XML, non HTML.
- OMI: ingest da file fornito dall'utente e match geometrico predisposti;
  nessuna quotazione viene inventata o applicata senza zona OMI identificata.

