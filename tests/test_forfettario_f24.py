from backend.forfettario_calcolo import calcola_forfettario
from backend.forfettario_f24 import genera_f24_bozza


def _calcolo(cassa="gestione_separata"):
    return calcola_forfettario(
        40_000, "69.20", cassa, False, cassa in {"artigiani", "commercianti"},
        "persona_fisica_libero_professionista",
    )


def _righe(result, codice):
    sezione = next(item for item in result["sezioni"] if item["codice"] == codice)
    return sezione["righe"]


def test_f24_usa_codici_erario_e_importi_del_calcolo():
    calcolo = _calcolo()
    result = genera_f24_bozza(calcolo, 2026, "gestione_separata")
    rows = _righe(result, "ERARIO")
    assert [row["codice_tributo"] for row in rows] == ["1792", "1790", "1791"]
    assert rows[0]["importo_eur"] == calcolo["acconti"]["saldo_eur"]
    assert rows[1]["importo_eur"] == calcolo["acconti"]["prima_rata_giugno_eur"]
    assert rows[2]["importo_eur"] == calcolo["acconti"]["seconda_rata_novembre_eur"]
    assert result["stato"] == "BOZZA_DA_VALIDARE"
    assert result["pagamento_reale"] is False
    assert result["invio_reale"] is False


def test_f24_sezione_inps_distingue_gestione_e_artigiani():
    gestione = _righe(genera_f24_bozza(_calcolo("gestione_separata"), 2026, "gestione_separata"), "INPS_PREVIDENZA")[0]
    artigiani = _righe(genera_f24_bozza(_calcolo("artigiani"), 2026, "artigiani"), "INPS_PREVIDENZA")[0]
    assert gestione["gestione"] == "gestione_separata"
    assert artigiani["gestione"] == "artigiani"
    assert gestione["importo_eur"] == _calcolo("gestione_separata")["contributi"]["importo_eur"]
    assert artigiani["importo_eur"] == _calcolo("artigiani")["contributi"]["importo_eur"]
    assert gestione["stato"] == "VER_CAUSALE_INPS"


def test_f24_gate_blocca_calcolo_non_verde():
    calcolo = calcola_forfettario(86_000, "69.20", "gestione_separata", False, False, "persona_fisica_libero_professionista")
    result = genera_f24_bozza(calcolo, 2026, "gestione_separata")
    assert result["stato"] == "BLOCCATO_GATE_FORFETTARIO"
    assert result["sezioni"] == []
    assert result["pagamento_reale"] is False
