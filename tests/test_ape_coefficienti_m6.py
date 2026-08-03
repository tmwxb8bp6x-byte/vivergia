from ape.clima import lookup_climate
from ape.coefficienti import load_dataset, record
from ape.validazione_reale import run_point_checks


def test_genova_uses_official_uni_temperature_seed():
    climate = lookup_climate("Genova")
    assert climate.provincia == "GE"
    assert climate.temperature_medie_c == (10.2, 10.3, 10.9, 15.1, 18.5, 22.2, 24.4, 23.4, 22.0, 18.0, 13.1, 9.8)
    assert climate.media_annua_c == 16.5
    assert climate.gradiente_d == "1/200"
    assert climate.stato == "OK_M6"
    assert "UNI 10349-1:2016" in climate.fonte


def test_unknown_climate_is_explicit_ver_fallback():
    climate = lookup_climate("Comune Non Mappato")
    assert climate.provincia == "VER"
    assert climate.stato == "VER_FALLBACK_COMUNE_NON_MAPPATO"


def test_practice_municipalities_use_requested_province_mapping():
    assert lookup_climate("Tivoli").provincia == "RM"
    assert lookup_climate("San Salvo").provincia == "CH"
    assert lookup_climate("Sanluri").provincia == "VS"
    assert all(lookup_climate(city).stato == "OK_M6" for city in ("Tivoli", "San Salvo", "Sanluri"))


def test_missing_m6_record_returns_explicit_fallback():
    dataset = load_dataset("lambda_uni10351.json")
    assert dataset["manifest"]["stato"] == "OK_M6"
    value, source = record("lambda_uni10351.json", "eps")
    assert value["lambda_W_mK"] == 0.036
    assert source["stato"] == "OK_M6"
    missing, missing_source = record("lambda_uni10351.json", "EPS80")
    assert missing is None
    assert missing_source["stato"] == "VER_FALLBACK_VALORE_MANCANTE"


def test_real_ape_checks_have_no_regression():
    rows = run_point_checks()
    assert len(rows) == 5
    assert all(row["classe_banda_ok"] for row in rows)
