from strutturale.motore import calculate_structural_case


SITE = {
    "vb0_m_s": 28, "a0_m": 1000, "ks": 0.54, "altitude_m": 30,
    "exposure_category": "III", "qsk_kN_m2": 1.0, "snow_exposure": 1.0,
    "latitude": 44.4, "longitude": 8.95,
    "seismic_nodes": [
        {"lat": 44.3, "lon": 8.8, "ag_g": 0.06, "f0": 2.4, "tc_s": 0.28},
        {"lat": 44.5, "lon": 8.8, "ag_g": 0.07, "f0": 2.5, "tc_s": 0.30},
        {"lat": 44.3, "lon": 9.1, "ag_g": 0.065, "f0": 2.45, "tc_s": 0.29},
        {"lat": 44.5, "lon": 9.1, "ag_g": 0.075, "f0": 2.55, "tc_s": 0.31},
    ],
}


def test_falda_k2_uplift_and_capacity_input():
    result = calculate_structural_case({
        "id": "falda-k2-demo", "site": SITE,
        "geometry": {"height_m": 8, "inclination_deg": 20, "cp": 1.2, "cd": 1},
        "mounting": {"system": "K2 falda", "capacity_kN_m2": 2.0, "capacity_source": "INPUT SINTETICO DA K2 BASE · VER"},
        "module_weight_kg": 21.5, "structure_weight_kg": 8.0, "module_area_m2": 1.95,
    })
    assert result["stato"] == "bozza DA VALIDARE STRUTTURISTA"
    assert result["wind"]["cp_status"] == "VER"
    assert result["combinations"]["UPLIFT_dimensionante_kN_m2"] >= 0
    assert result["capacity_comparison"]["status"] == "VERIFICA_INPUT_CONFIGURATORE"
    assert result["seismic"]["status"] == "VER"


def test_piano_sun_ballast_requires_configurator_capacity():
    result = calculate_structural_case({
        "id": "piano-sunballast-demo", "site": {**SITE, "qsk_kN_m2": 0.6},
        "geometry": {"height_m": 3, "inclination_deg": 10, "cp": 1.5, "cd": 1},
        "mounting": {"system": "Sun Ballast piano", "capacity_source": "INSUN DA INSERIRE"},
        "module_weight_kg": 31.8, "structure_weight_kg": 0, "module_area_m2": 2.58,
    })
    assert result["capacity_comparison"]["status"] == "CAPACITA_DA_CONFIGURATORE"
    assert result["capacity_comparison"]["capacity_kN_m2"] is None
    assert result["combinations"]["UPLIFT_dimensionante_kN_m2"] >= 0
