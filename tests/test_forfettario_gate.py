import json

from backend.forfettario_gate import (
    aggregated_form_report,
    classify_forma_giuridica,
    evaluate_forfettario_gate,
    evaluate_red_boundary,
    load_gate_config,
)


def test_forma_societa_disattiva_forfettario():
    result = evaluate_forfettario_gate({"forma_giuridica": "SRL"})
    assert result["forma_giuridica"] == "societa_capitali"
    assert result["forfettario_abilitato"] is False
    assert result["stato"] == "DISATTIVATO"
    assert "non ammesso per societa" in result["motivi"][0]


def test_soglie_ricavi_2026():
    assert evaluate_forfettario_gate({"forma_giuridica": "ditta_individuale", "ricavi": 84000})["zona"] == "VERDE"
    assert evaluate_forfettario_gate({"forma_giuridica": "ditta_individuale", "ricavi": 86000})["zona"] == "GIALLO"
    result = evaluate_forfettario_gate({"forma_giuridica": "ditta_individuale", "ricavi": 101000})
    assert result["zona"] == "GIALLO"
    assert "uscita immediata" in result["motivi"][0]


def test_spese_personale_oltre_soglia_bloccano():
    result = evaluate_forfettario_gate({"forma_giuridica": "persona_fisica", "spese_personale": 21000})
    assert result["zona"] == "GIALLO"
    assert result["stato"] == "BLOCCATO"


def test_rosso_e_nessun_invio_reale():
    result = evaluate_forfettario_gate({"forma_giuridica": "ditta_individuale", "trasmissione_dichiarazione_per_conto_terzi": True})
    assert result["zona"] == "ROSSO"
    assert result["stato"] == "NON_DISPONIBILE"
    assert evaluate_red_boundary({"trasmissione_dichiarazione_per_conto_terzi": True})["bloccato"] is True
    assert result["invio_reale"] is False
    assert evaluate_forfettario_gate({"forma_giuridica": "ditta_individuale"})["invio_reale"] is False


def test_config_e_report_forma_aggregato():
    config = load_gate_config()
    assert config["zone"]["VERDE"]["fattura"]["natura_iva"] == "N2.2"
    assert config["zone"]["VERDE"]["fattura"]["bollo_eur"] == 2.0
    assert classify_forma_giuridica("SNC") == "societa_persone"
    assert callable(aggregated_form_report)
