from ape.caso_riferimento_completo import calculate_reference_complete
from ape.riconciliazione_docet import run_docet_reconciliation
from ape.validazione_reale import run_point_checks
from ape.motore import validate_against_docet


def test_complete_reference_exercises_absolute_ep_and_class():
    result = calculate_reference_complete()
    assert result["stato"] != "EP_NON_CALCOLABILE_VER"
    assert 0 < result["bilancio"]["EP_H_nd_kWh_m2_anno"] < 300
    assert result["bilancio"]["EP_H_nren_kWh_m2_anno"] is not None
    assert result["classe"]["classe"] in {"A4", "A3", "A2", "A1", "B", "C", "D", "E", "F", "G"}
    assert 20 < result["bilancio"]["EP_H_nd_kWh_m2_anno"] < 30
    assert result["EP_gl_nren_kWh_m2_anno"] == 60.243
    assert result["classe"]["classe"] == "B"
    assert result["avvisi"] == []


def test_docet_runner_is_explicitly_not_executed_without_export():
    result = run_docet_reconciliation()
    assert result["riconciliazione"]["stato"] == "NON ESEGUITA"
    assert result["docet_input"]["EP_gl_nren_kWh_m2_anno"] is None


def test_docet_runner_checks_ep_h_ep_gl_and_class_when_export_is_supplied():
    result = calculate_reference_complete()
    validation = validate_against_docet(result, {
        "EP_H": result["bilancio"]["EP_H_nren_kWh_m2_anno"],
        "EP_gl_nren_kWh_m2_anno": result["EP_gl_nren_kWh_m2_anno"],
        "classe": result["classe"]["classe"],
    })
    assert validation["stato"] == "PASS"
    assert set(validation["checks"]) == {"EP_H", "EP_gl_nren", "classe"}


def test_real_ape_class_controls_remain_correct():
    rows = run_point_checks()
    assert len(rows) == 5
    assert all(row["classe_banda_ok"] for row in rows)


def test_solar_windows_without_envelope_transmission_raise_warning():
    from ape.motore import calculate_ape

    result = calculate_ape({
        "comune": "Genova",
        "superficie_utile_m2": 80,
        "volume_m3": 240,
        "involucro": [{"nome": "pareti", "area_m2": 100, "U_W_m2K": 0.8}],
        "serramenti": [{"area_m2": 10, "f_w_esposizione": 0.9, "irraggiamento_kwh_m2": 200}],
    })
    assert result["avvisi"][0]["codice"] == "FINES_TRE_SENZA_TRASMISSIONE"
    assert result["avvisi"][0]["stato"] == "VER_AVVISO"
