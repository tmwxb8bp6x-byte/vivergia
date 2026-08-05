from edilizia.tessuto_indici import carica_tessuti, confronta_indici, query_tessuto, verifica_bologna


def test_bologna_dataset_is_versioned_and_exposes_real_layer_codes():
    data = carica_tessuti()
    assert data["manifest"]["endpoint_produzione"] is True
    assert set(("TS_NA", "TS_QG", "TS_C")) <= set(data["tessuti"])
    assert all(item["stato"].startswith("VER_") for item in data["tessuti"].values())


def test_tessuto_gate_compares_proposal_without_claiming_pug_validation():
    rule = carica_tessuti()["tessuti"]["TS_NA"]
    result = confronta_indici(rule, indice_proposto_mc_mq=5.01)
    assert result["checks"][0]["esito"] == "SUPERA_LIMITE"
    assert result["stato"] == "SUPERA_LIMITE"
    assert "art. 60" in result["citazione"]


def test_missing_georeference_is_explicit_ver():
    result = query_tessuto()
    assert result["stato"] == "VER_COORDINATE_MANCANTI"
    assert verifica_bologna().get("gate") == "VER_COORDINATE_MANCANTI"
