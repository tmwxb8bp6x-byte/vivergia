import numpy as np
import pandas as pd

from produzione.solare_p50p90 import LossParameters, cec_cell_layout, cec_module_parameters, p50_p90, pvmismatch_equivalent, pvmismatch_string_factor, reconcile


def test_p90_is_lower_than_p50_and_reconciliation_is_gated():
    result = p50_p90({2020: 1000, 2021: 1200, 2022: 800})
    assert result["p90_lt_p50"] is True
    assert result["p90_kwh"] < result["p50_kwh"]
    assert reconcile(result["p50_kwh"], None)["status"] == "DA_VALIDARE_NON_RICONCILIATA"


def test_one_shadowed_cell_reduces_string_factor():
    unshaded = [[1.0] * 72, [1.0] * 72]
    one_cell = [[0.0] + [1.0] * 71, [1.0] * 72]
    assert pvmismatch_equivalent(one_cell) < pvmismatch_equivalent(unshaded)
    actual, status = pvmismatch_string_factor(one_cell)
    assert actual < 1
    assert status.startswith("PVMismatch")


def test_loss_parameters_are_explicit():
    loss = LossParameters()
    assert 0 <= loss.soiling < 1
    assert loss.status.startswith("PROV")


def test_cec_parameters_replace_phase2_fallback_layout():
    module = cec_module_parameters(target_pmax_w=450)
    layout = cec_cell_layout(module)
    assert module["n_s"] > 0
    assert layout["source"] == "CEC N_s"
    assert module["peso_kg"] is None
