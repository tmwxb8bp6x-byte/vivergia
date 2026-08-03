import sqlite3

from nazionale.fonti_gratuite import (
    ingest_cec_modules,
    ingest_puglia_csv,
    national_cadastre_manifest,
    national_particle_checks,
    query_seismic_zone,
)


def test_national_cadastre_is_not_piedmont_scoped():
    manifest = national_cadastre_manifest()
    assert manifest["servizio"]["scope"] == "Italia"
    assert manifest["servizio"]["wfs"].startswith("https://")
    batch = national_particle_checks([
        {"regione": "Lombardia", "foglio": "1", "particella": "2"},
        {"regione": "Puglia", "foglio": "3", "particella": "4"},
        {"regione": "Liguria", "foglio": "5", "particella": "6"},
    ])
    assert batch["regioni"] == ["Liguria", "Lombardia", "Puglia"]
    assert all(row["stato"].startswith("VER_") for row in batch["particelle"])


def test_puglia_ingest_has_regional_scope(tmp_path):
    source = tmp_path / "puglia.csv"
    source.write_text('Codice,Descrizione,UM,Prezzo\nPUG-01,Scavo,m,"12,50"\n', encoding="utf-8")
    result = ingest_puglia_csv(source, tmp_path / "prices.sqlite", source_url="https://dati.puglia.it/ckan/dataset/prezzario-regione-puglia-2025")
    assert result["rows"] == 1
    conn = sqlite3.connect(tmp_path / "prices.sqlite")
    assert conn.execute("select regione,anno from prezzario_regionale").fetchone() == ("Puglia", 2025)


def test_cec_import_records_field_provenance(tmp_path):
    result = ingest_cec_modules(tmp_path / "catalog.sqlite")
    assert result["cec_records"] == 21535
    assert result["peso"] == "VER"
    conn = sqlite3.connect(tmp_path / "catalog.sqlite")
    assert conn.execute("select count(*) from field_provenance where field='Pmax_W'").fetchone()[0] == 21535
    assert conn.execute("select distinct stato from field_provenance where field='peso_kg'").fetchone()[0] == "VER"


def test_seismic_query_network_failure_is_ver(monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("offline")
    monkeypatch.setattr("urllib.request.urlopen", fail)
    assert query_seismic_zone(7.68, 45.06)["stato"] == "VER_FETCH_FALLITA"
