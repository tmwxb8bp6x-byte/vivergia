from __future__ import annotations

from pathlib import Path

from backend.cad_ai_patches import PatchPipeline
from backend.cad_capabilities import CapabilityPackLoader
from backend.cad_scene_assets import resolve_pontecorvo_glb


def test_capability_pack_registers_alias_and_proposes_explanation_without_apply():
    scene = {
        "roof": {"width_m": 20, "length_m": 10},
        "modules": [{"id": "M1", "x_m": 1, "y_m": 1, "width_m": 1, "length_m": 1}],
        "obstacles": [{"id": "O1", "x_m": 2, "y_m": 1, "width_m": 1, "length_m": 1}],
    }
    pipeline = PatchPipeline(scene)
    loader = CapabilityPackLoader(pipeline.registry)
    loader.load(Path("dati/capability-packs/modulo-ostacolo-clearance-v1.json"))
    proposals = loader.detect_and_propose(pipeline, pipeline.scene)
    assert "proponi_spostamento_clearance" in pipeline.registry.names()
    assert proposals and proposals[0]["perche"] and proposals[0]["impatto"]
    assert proposals[0]["proposal"]["applied"] is False
    assert pipeline.scene["modules"][0]["x_m"] == 1


def test_pontecorvo_resolver_marks_configured_glb_as_real(tmp_path, monkeypatch):
    glb = tmp_path / "pontecorvo.glb"
    glb.write_bytes(b"glTF-test-fixture")
    monkeypatch.setenv("VIVERGIA_PONTECORVO_GLB", str(glb))
    result = resolve_pontecorvo_glb()
    assert result["stato"] == "REALE_DISPONIBILE"
    assert result["path"] == str(glb.resolve())
