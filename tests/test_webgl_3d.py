from disegni.layout_moduli import build_layout
from disegni.webgl_3d import build_webgl_demo


def test_webgl_demo_is_self_contained_and_uses_d4_dimensions(tmp_path):
    layout = build_layout(
        {"id": "webgl-synthetic", "n_moduli": 12, "setback_m": 0.5},
        [{"id": "R1", "area_m2": 120, "pitch_degrees": 30, "azimuth_degrees": 180}],
        {"length_mm": 1722, "width_mm": 1134, "pmax_w": 440},
        source="M5 synthetic D4",
    )
    result = build_webgl_demo(layout, tmp_path, 44.35, 8.95)
    html = (tmp_path / "modello-3d.html").read_text(encoding="utf-8")
    assert result["scene"]["synthetic_data"] is True
    assert result["scene"]["modules"][0]["width_m"] == 1.134
    assert "getContext('webgl'" in html
    assert "cdn" not in html.lower()
    assert "Ombre" in html
    assert len(result["png"]) == 3
