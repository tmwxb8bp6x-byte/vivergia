import pytest

from ape.demo import build_demo
from ape.materiali import stratigraphy_u
from ape.motore import calculate_ape, validate_against_docet


def test_iso_6946_u_from_layers():
    result = stratigraphy_u([{"material": "eps", "spessore_mm": 100}])
    assert 0.33 < result["U_W_m2K"] < 0.36
    assert result["stato"] in {"VER", "OK_M6"}


def test_ape_demo_has_full_chain_and_cartiglio():
    result = build_demo()
    assert result["bilancio"]["Q_H_nd_kWh"] >= 0
    assert set(result["servizi_EP_gl_nren"]) == {"H", "W", "C", "V", "ill"}
    assert result["stato"] == "EP_NON_CALCOLABILE_VER"
    assert result["EP_gl_nren_kWh_m2_anno"] is None
    assert result["classe"]["classe"] is None
    assert "bozza DA VALIDARE TERMOTECNICO" in result["cartiglio"]


def test_docet_adapter_never_invents_reference():
    result = build_demo()
    validation = validate_against_docet(result, None)
    assert validation["stato"] == "NON ESEGUITA"


def test_real_ape_yie_is_accepted_as_aggregated_input():
    result = calculate_ape({
        "comune": "Genova", "superficie_utile_m2": 100,
        "involucro": [], "yie_w_m2k": 0.18,
    })
    assert result["involucro"][0]["YIE_W_m2K"] == 0.18
    assert result["stato"] == "EP_NON_CALCOLABILE_VER"
    assert result["bilancio"]["EP_H_nd_kWh_m2_anno"] is None
