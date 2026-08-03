from ape.caso_torino import calculate_torino_case


def test_torino_complete_chain_is_in_expected_real_case_band():
    result = calculate_torino_case()
    assert result["input_reali"]["gradi_giorno"] == 2617
    assert abs(result["q_h_nd_motore_kWh"] - result["target_pubblicato_kWh"]) / result["target_pubblicato_kWh"] < 0.15
    assert abs(result["scarto_percento"]) < 15
    assert result["esito"] == "PASS_TARGET_15_PERCENTO"
