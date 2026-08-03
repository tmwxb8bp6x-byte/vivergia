from produzione.solare_p50p90 import reconcile
from storage.solare.riconciliazione_pvsyst import run_pvsyst_reconciliation


def test_pvsyst_runner_stays_da_validare_without_report():
    result = run_pvsyst_reconciliation()
    assert result["stato"] == "DA_VALIDARE"
    assert result["riconciliazione"]["status"] == "DA_VALIDARE_NON_RICONCILIATA"
    assert result["nostro_p50_kwh"] == 26701.197


def test_pvsyst_runner_uses_only_supplied_reference():
    result = run_pvsyst_reconciliation({"p50_kwh": 26701.197, "perdite": {"soiling": 0.02}})
    assert result["riconciliazione"]["status"] == "RICONCILIATA"
    assert result["pvsyst_input"]["p50_kwh"] == 26701.197
