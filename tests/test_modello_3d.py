import json

from disegni.modello_3d import build_d7_outputs, build_scene, solar_position_noaa


def test_noaa_solstice_returns_daylight_for_genova():
    result = solar_position_noaa(44.405, 8.946, __import__("datetime").datetime(2026, 6, 21, 12), 2)
    assert result["visible"]
    assert 60 < result["elevation_degrees"] < 75
    assert 120 < result["azimuth_degrees"] < 150


def test_d7_scene_uses_pitch_azimuth_and_modules():
    layout = {"source": "test", "segments": [{"roof_width_m": 10, "roof_length_m": 8, "pitch_degrees": 30, "azimuth_degrees": 180, "modules": [{"id": "M1", "x_m": 1, "y_m": 1, "width_m": 1.1, "length_m": 1.7}]}]}
    scene = build_scene(layout, 44.4, 9.2)
    assert scene["roof"]["pitch_degrees"] == 30
    assert scene["roof"]["azimuth_degrees"] == 180
    assert len(scene["modules"]) == 1
    assert scene["modules"][0]["center"][2] > 0
    assert scene["shadow_map"]["self_shading"] is True
    assert scene["building"]["height_m"] == 3.2


def test_d7_outputs_self_contained_html_and_six_solstice_frames(tmp_path):
    layout = {"source": "test", "segments": [{"roof_width_m": 10, "roof_length_m": 8, "pitch_degrees": 30, "azimuth_degrees": 180, "modules": [{"id": "M1", "x_m": 1, "y_m": 1, "width_m": 1.1, "length_m": 1.7}]}]}
    result = build_d7_outputs(layout, tmp_path, 44.4, 9.2)
    html = open(result["html"], encoding="utf-8").read()
    assert "Ombre: ON" in html
    assert "2026-12-21" in html
    assert "three" not in html.lower()  # no external CDN/runtime dependency
    assert len(result["png"]) == 6
    assert all(path.endswith(".png") for path in result["png"])
    assert json.loads((tmp_path / "scene.json").read_text())["scene"]["roof"]["pitch_degrees"] == 30
    assert result["frames"][1]["shadow_length_m"] < result["frames"][4]["shadow_length_m"]
