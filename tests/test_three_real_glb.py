from __future__ import annotations

from disegni.three_production import _production_html


def test_real_asset_html_uses_gltf_loader_and_real_label():
    html = _production_html(
        {"roof": {"width_m": 10, "length_m": 10, "pitch_degrees": 20, "azimuth_degrees": 180}, "building": {"height_m": 3}, "modules": [], "obstacles": []},
        [],
        {"stato": "REALE_DISPONIBILE", "url": "/portal/cad-editor/assets/podenzano.glb"},
    )
    assert "GLTFLoader" in html
    assert "/portal/cad-editor/assets/podenzano.glb" in html
    assert "3D reale — DTM" in html
    assert "syntheticGroup.visible=false" in html
