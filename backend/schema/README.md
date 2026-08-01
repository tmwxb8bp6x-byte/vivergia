# Schema ADM Energia Elettrica

Fonte Fase 1:

- ZIP pubblico ADM: `Dichiarazione Energia Elettrica 2024 ok xsd.zip`.
- Pagina fonte: `Dichiarazioni Annuali Energia Elettrica - Anno d'imposta 2024`.
- Lo ZIP contiene file datati internamente 2025-01-14, con root
  `EnergiaElettrica_2021.xsd`.

File tracciati:

- `EnergiaElettrica_2021.xsd`: schema corrente pubblico verificato.
- `EE_ComplexTypes_2021.xsd`.
- `EE_SimpleTypes_2021.xsd`.
- `EEGN_SimpleTypes_2021.xsd`.

Il codice non deve usare un nome generico inventato per lo schema corrente:
deve importare `XSD_CORRENTE` da `backend/validators/adm_xml.py`, che oggi punta
a `EnergiaElettrica_2021.xsd`.

Nota operativa:

ADM indica che la documentazione tecnica relativa alle dichiarazioni successive
al 2024 e' disponibile nell'Area Riservata, servizio Toolbox. Finche' non arriva
accesso operatore ADM/Toolbox, questo e' l'ultimo XSD pubblico verificato e non
va spacciato come schema definitivo 2026. In Fase 3 validare solo l'XML annuale
contro questo schema; il semestrale 2026 resta provvisorio finche' non arriva
l'XSD specifico da Area Riservata ADM o da inDogana.
