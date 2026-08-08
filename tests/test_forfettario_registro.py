from backend.forfettario_calcolo import calcola_forfettario
from backend.forfettario_registro import genera_registro_incassi_bozza, genera_scadenzario_2026_bozza


def _calcolo(ricavi=40_000):
    return calcola_forfettario(ricavi, "69.20", "gestione_separata", False, False, "persona_fisica_libero_professionista")


def test_registro_incassi_calcola_progressivo_annuo():
    result = genera_registro_incassi_bozza([
        {"data_incasso": "2026-01-10", "numero_fattura": "1", "data_fattura": "2026-01-01", "controparte": "Cliente A", "importo_eur": 1000},
        {"data_incasso": "2026-02-10", "numero_fattura": "2", "data_fattura": "2026-02-01", "controparte": "Cliente B", "importo_eur": 2500},
    ], 2026, _calcolo())
    assert [row["totale_progressivo_anno_eur"] for row in result["incassi"]] == [1000.0, 3500.0]
    assert result["totale_ricavi_progressivo_eur"] == 3500.0
    assert result["invio_reale"] is False


def test_registro_incassi_attiva_gate_85k():
    result = genera_registro_incassi_bozza([
        {"data_incasso": "2026-01-01", "importo_eur": 85_000},
    ], 2026, _calcolo())
    assert result["allerta_soglia_85k"] is True
    assert result["zona"] == "GIALLO"
    assert result["human_gate"] == "COMMERCIALISTA_OBBLIGATORIO"


def test_scadenzario_usa_date_configurate_e_importi_calcolo():
    result = genera_scadenzario_2026_bozza(_calcolo(), cassa="gestione_separata")
    assert [item["data"] for item in result["scadenze"][:3]] == ["2026-06-30", "2026-07-30", "2026-11-30"]
    assert result["scadenze"][0]["importo_eur"] == _calcolo()["acconti"]["saldo_eur"]
    assert result["scadenze"][2]["importo_eur"] == _calcolo()["acconti"]["seconda_rata_novembre_eur"]
    assert result["invio_reale"] is False


def test_scadenzario_contributi_senza_data_non_inventa():
    result = genera_scadenzario_2026_bozza(_calcolo(), cassa="gestione_separata")
    inps = result["scadenze"][3]
    assert inps["data"] is None
    assert inps["stato"] == "VER_SCADENZA_INPS_DA_POSIZIONE"


def test_registro_blocca_calcolo_non_verde():
    result = genera_registro_incassi_bozza([], 2026, _calcolo(86_000))
    assert result["stato"] == "BLOCCATO_GATE_FORFETTARIO"
