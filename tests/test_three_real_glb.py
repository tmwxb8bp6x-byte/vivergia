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
    assert "setFromObject(realGroup)" in html
    assert "parentInverse" in html
    assert "gltf.scene.position.sub(localCenter)" in html
    assert "gltf.scene.rotation.x=-Math.PI/2" in html
    assert "fitToBounds(realBounds)" in html
    assert "camera.near" in html and "camera.far" in html
    assert "scene3d.fog.near" in html and "scene3d.fog.far" in html
    assert "GLB_FILL_LIGHT" in html and "GLB_KEY_LIGHT" in html
    assert "MeshBasicMaterial" in html
    assert "ground.visible=false" in html
    assert "syntheticGroup.visible=true" in html
