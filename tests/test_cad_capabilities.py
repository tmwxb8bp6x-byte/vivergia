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


def test_proactive_rules_detect_shadow_boundary_and_string_imbalance():
    scene = {
        "roof": {"width_m": 5, "length_m": 5},
        "modules": [
            {"id": "A", "x_m": 1, "y_m": 1, "width_m": 1.2, "length_m": 1.5},
            {"id": "B", "x_m": 1, "y_m": 2.2, "width_m": 1.2, "length_m": 1.5},
            {"id": "EDGE", "x_m": 4.8, "y_m": 1, "width_m": 1.2, "length_m": 1.5},
        ],
        "obstacles": [],
        "strings": [{"id": "S1", "module_ids": ["A", "B"]}, {"id": "S2", "module_ids": ["EDGE"]}],
    }
    pipeline = PatchPipeline(scene)
    loader = CapabilityPackLoader(pipeline.registry)
    loader.load(Path("dati/capability-packs/modulo-ostacolo-clearance-v1.json"))
    proposals = loader.detect_and_propose(pipeline, pipeline.scene)
    rules = {item["rule"] for item in proposals}
    assert {"ombra_inter_fila", "sconfinamento_bordo_falda", "stringa_sbilanciata"} <= rules
    assert all(item["proposal"]["applied"] is False for item in proposals)
    assert all(item["perche"] and item["impatto"] and item["evidenza"] for item in proposals)
