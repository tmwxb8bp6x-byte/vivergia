# PA Technical Dataset Builder

Builder mirato per un corpus interno di progetti FV pubblici. Il primo pass non
scarica documenti: normalizza OCDS, seleziona un solo CPV e prepara la verifica
delle pagine ufficiali della stazione appaltante.

Per un lotto di PDF verificati forniti direttamente:

```bash
python3 -m datasets.pa_technical.cli pdf-pass \
  --urls datasets/pa_technical/first_pdf_urls.txt \
  --out storage/pa_dataset/pdf-pass --delay 1
```

Questo percorso è la discovery primaria corrente. Il percorso OCDS resta
disponibile come indice di gare, non come prova della presenza degli elaborati.

```bash
python3 -m datasets.pa_technical.cli first-pass \
  --source /path/to/ocds.json --cpv 09331200 --limit 50 --verify 5 \
  --out storage/pa_dataset/first-pass
```

Gli output sono sotto `storage/` e quindi fuori dal repository: niente PDF,
ZIP, DB, segreti o dati personali vengono versionati. La classificazione dei
documenti e l'estrazione euristica vanno usate solo dopo verifica manuale della
fonte ufficiale. `complete_technical_packages_verified` passa a vero solo quando
la pagina pubblica espone almeno relazione tecnica e un elaborato tecnico.
