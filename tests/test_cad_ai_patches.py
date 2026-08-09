from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.cad_ai_patches import PatchError, PatchPipeline, render_patch_diff_html
from backend.v27_voice_realtime import OpenAIRealtimeAdapter


def _scene():
    return {
        "roof": {"width_m": 20, "length_m": 10, "pitch_degrees": 30},
        "modules": [{"id": "M1", "x_m": 1, "y_m": 2, "width_m": 1.1, "length_m": 1.7}],
        "obstacles": [{"id": "CAMINO-1", "x_m": 8, "y_m": 4, "width_m": 1, "length_m": 1}],
        "strings": [],
    }


def test_voice_or_text_patch_chain_preview_confirm_apply_undo_redo_and_audit(tmp_path: Path):
    audit = []
    pipeline = PatchPipeline(_scene(), audit_callback=audit.append)
    proposal = pipeline.propose({"action": "move_module", "module_id": "M1", "delta": {"x": 2}}, source="testo")

    preview = pipeline.preview(proposal)
    assert preview["stato"] == "PROPOSTA_DA_CONFERMA"
    assert preview["human_gate"] == "CONFERMA_UMANA_OBBLIGATORIA"
    assert preview["diff"]["modules"]["prima"][0]["x_m"] == 1
    assert preview["diff"]["modules"]["dopo"][0]["x_m"] == 3
    assert pipeline.scene["modules"][0]["x_m"] == 1

    html = render_patch_diff_html(proposal)
    html_path = tmp_path / "patch-preview.html"
    html_path.write_text(html, encoding="utf-8")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:  # pragma: no cover - environment dependency
        pytest.skip("Playwright non installato")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(html_path.as_uri())
        assert page.locator("[data-patch-id]").count() == 1
        assert page.locator("#before [data-scene-id='M1']").count() == 1
        assert page.locator("#after [data-scene-id='M1']").count() == 1
        assert "CONFERMA UMANA" in page.locator("#patch-state").inner_text()
        browser.close()

    with pytest.raises(PatchError, match="conferma umana"):
        pipeline.apply(proposal)
    pipeline.confirm(proposal, actor="tecnico-demo", confirmation_token=proposal.confirmation_token)
    applied = pipeline.apply(proposal)
    assert applied["scene"]["modules"][0]["x_m"] == 3
    assert any(event["azione"] == "PATCH_APPLICATA" for event in audit)

    pipeline.undo()
    assert pipeline.scene["modules"][0]["x_m"] == 1
    pipeline.redo()
    assert pipeline.scene["modules"][0]["x_m"] == 3
    assert [event["azione"] for event in audit].count("PATCH_UNDO") == 1
    assert [event["azione"] for event in audit].count("PATCH_REDO") == 1


def test_registry_extensibility_still_forces_same_pipeline():
    pipeline = PatchPipeline(_scene())

    def mark_roof(scene, payload):
        scene["roof"]["preview_marker"] = payload.get("marker", "nuova-capacita")
        return {"operation": "mark_roof", "marker": scene["roof"]["preview_marker"]}

    pipeline.register_action("mark_roof", mark_roof)
    proposal = pipeline.propose({"action": "mark_roof", "marker": "azione-registrata"}, source="nuova_skill")
    assert pipeline.preview(proposal)["applied"] is False
    with pytest.raises(PatchError):
        pipeline.apply(proposal)
    pipeline.confirm(proposal, actor="utente", confirmation_token=proposal.confirmation_token)
    assert pipeline.apply(proposal)["scene"]["roof"]["preview_marker"] == "azione-registrata"


def test_intent_guard_blocks_final_action_before_patch():
    pipeline = PatchPipeline(_scene())
    with pytest.raises(PatchError, match="INTENT_BLOCCATO"):
        pipeline.propose({"action": "move_module", "module_id": "M1", "note": "firmala"}, source="voce")


def test_v27_mock_voice_uses_tracked_preview_without_real_network():
    calls = []

    def transport(*args):
        calls.append(args)
        return {"transcript": "sposta M1", "intent": {"action": "move_module", "module_id": "M1", "delta": {"x": 1}}}

    result = OpenAIRealtimeAdapter(env={"OPENAI_API_KEY": "test-only"}, transport=transport).process(
        b"audio", scene=_scene(), context={"source": "voice"}
    )
    assert result["preview"]["patch_id"]
    assert result["preview"]["human_gate"] == "DA_VALIDARE"
    assert result["preview"]["applied"] is False
    assert result["preview"]["scene"]["modules"][0]["x_m"] == 2
    assert len(calls) == 1
