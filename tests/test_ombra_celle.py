from disegni.ombra_celle import GoogleSolarDataLayersAdapter, calculate_shadow_hour, derive_cell_layout, hourly_solar_positions


def scene_with_chimney():
    return {
        "latitude": 44.35,
        "longitude": 8.95,
        "roof": {"width_m": 20, "length_m": 20, "pitch_degrees": 30, "azimuth_degrees": 180, "base_z_m": 3.2},
        "modules": [{"id": "R1-M1", "center": [-10.0, -8.66, 3.7], "width_m": 1.134, "length_m": 1.722}, {"id": "R1-M2", "center": [-10.0, -4.33, 3.7], "width_m": 1.134, "length_m": 1.722}],
        "obstacles": [{"id": "CHIMNEY-1", "u_m": 10.0, "v_m": 14.0, "width_m": 2.0, "length_m": 2.0, "height_m": 3.0}],
    }


def test_pvlib_positions_cover_year_and_have_sunrise_sunset():
    positions = hourly_solar_positions(44.35, 8.95, 2026)
    assert len(positions) == 8760
    assert positions["elevation"].max() > 60
    assert (positions["elevation"] < 0).any()


def test_cell_layout_fallback_is_explicit_ver():
    layout = derive_cell_layout()
    assert layout == {"columns": 6, "rows": 12, "stato": "VER", "fonte": "fallback standard 6x12 da confermare col datasheet"}


def test_partial_cell_shadow_and_sun_below_horizon():
    scene = scene_with_chimney()
    partial = calculate_shadow_hour(scene, 60, 180, {"celle_Ns": 72})
    assert all(0 <= module["shadow_fraction"] <= 1 for module in partial["modules"])
    assert any(0 < module["shadow_fraction"] < 1 for module in partial["modules"])
    dark = calculate_shadow_hour(scene, -5, 180, {"celle_Ns": 72})
    assert all(module["shadow_fraction"] == 1 for module in dark["modules"])
    assert all("shadow_length_m" in calculate_shadow_hour(scene, 60, 180, {"celle_Ns": 72})["sun"] for _ in [0])


def test_google_layers_404_or_missing_coverage_stays_ver():
    result = GoogleSolarDataLayersAdapter().fetch(44.35, 8.95)
    assert result["stato"] == "VER"
    assert result["copertura"] is False


def test_complanar_modules_without_declared_gaps_have_no_auto_shadow():
    scene = scene_with_chimney()
    scene["obstacles"] = []
    result = calculate_shadow_hour(scene, 45, 180, {"celle_Ns": 96})
    assert all(module["shadow_fraction"] == 0 for module in result["modules"])
    assert result["n_celle_per_modulo"] == 96
