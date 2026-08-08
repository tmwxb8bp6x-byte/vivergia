from __future__ import annotations

from backend.v27_voice_ai_2080 import guard_graphics_intent
from backend.v27_voice_realtime import (
    AI_DISCLOSURE,
    BOZZA_STATUS,
    OpenAIRealtimeAdapter,
    apply_graphics_preview,
)


def test_missing_key_keeps_provider_inactive_without_transport_call():
    called = False

    def transport(*_args):
        nonlocal called
        called = True
        return {}

    result = OpenAIRealtimeAdapter(env={}, transport=transport).process("audio")
    assert result["stato"] == "NON_ATTIVO_CREDENZIALE_ASSENTE"
    assert result["called"] is False
    assert called is False


def test_mock_voice_intent_creates_graphics_preview_without_mutating_scene():
    scene = {"modules": [{"id": "M1", "x": 1}], "status": "originale"}

    def transport(audio, api_key, model, context):
        assert audio == b"audio"
        assert api_key == "test-only"
        assert model == "GPT-Realtime-2"
        assert context["job_id"] == "demo"
        return {"transcript": "sposta il modulo", "intent": {"action": "move_module", "module_id": "M1", "delta": {"x": 1}}}

    result = OpenAIRealtimeAdapter(env={"OPENAI_API_KEY": "test-only"}, transport=transport).process(
        b"audio", scene=scene, context={"job_id": "demo"}
    )
    assert result["accepted"] is True
    assert result["preview"]["stato"] == BOZZA_STATUS
    assert result["preview"]["patch"]["operation"] == "move_module"
    assert result["preview_only"] is True
    assert result["real_send"] is False
    assert scene == {"modules": [{"id": "M1", "x": 1}], "status": "originale"}
    assert AI_DISCLOSURE in result["ai_disclosure"]


def test_final_intent_is_guarded_even_when_transcript_is_safe():
    def transport(*_args):
        return {"transcript": "mostra la tavola", "intent": {"action": "firmala"}}

    result = OpenAIRealtimeAdapter(env={"OPENAI_API_KEY": "test-only"}, transport=transport).process("audio")
    assert result["accepted"] is False
    assert "firma" in result["intent_guard"]["blocked_terms"]
    assert "preview" not in result
    assert result["stato_output"] == BOZZA_STATUS


def test_direct_preview_boundary_blocks_out_of_scope_intent():
    result = apply_graphics_preview({}, {"operation": "invia_pratica"})
    assert result["stato"] == "BLOCCATO_FUORI_PERIMETRO"
    assert result["preview_only"] is True
    assert result.get("final") is not True


def test_structured_intent_guard_accepts_graphics_action():
    assert guard_graphics_intent({"action": "evidenzia_falda"})["accepted"] is True
