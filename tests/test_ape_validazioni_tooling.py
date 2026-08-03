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
