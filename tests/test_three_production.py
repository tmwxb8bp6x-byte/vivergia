from disegni.layout_moduli import build_layout
from disegni.three_production import THREE_VERSION, build_three_production_demo


def test_three_production_is_vendored_and_modules_are_addressable(tmp_path):
    layout = build_layout(
        {"id": "three-m5", "n_moduli": 8},
        [{"id": "R1", "area_m2": 100, "pitch_degrees": 28, "azimuth_degrees": 180}],
        {"length_mm": 1722, "width_mm": 1134, "pmax_w": 440},
        source="D4 M5 sintetico",
    )
    result = build_three_production_demo(layout, tmp_path, 44.35, 8.95)
    html = (tmp_path / "modello-3d-three.html").read_text(encoding="utf-8")
    assert result["three_version"] == THREE_VERSION == "0.179.1"
    assert len(result["scene"]["modules"]) == 8
    assert result["geometry_check"] == {"stato": "OK", "moduli": 8, "violazioni": []}
    assert "WebGLRenderer" in html
    assert "userData={moduleId" in html
    assert "<script src=" not in html
    assert "from 'http" not in html
    assert len(result["png"]) == 3
