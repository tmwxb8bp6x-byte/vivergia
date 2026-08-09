from pathlib import Path

from backend.v27_voice_ai_2080 import (
    PROVIDERS,
    build_v27_package,
    route_voice_request,
)


def test_live_customer_voice_uses_openai_realtime_primary():
    result = route_voice_request(
        "Cliente: voglio piu pannelli possibile e poi mostrami la soluzione in 3D",
        {"customer_live": True},
    )

    assert result["accepted"] is True
    assert result["primary_provider"] == "openai_realtime_2"
    assert result["primary_model"] == "GPT-Realtime-2"
    assert "start_realtime_session" in result["actions"]
    assert "sync_3d_scene" in result["actions"]


def test_recorded_call_uses_diarization():
    result = route_voice_request("Trascrivi questa call e separa cliente e professionista")

    assert result["accepted"] is True
    assert result["primary_provider"] == "openai_transcribe_diarize"
    assert "diarize_audio" in result["actions"]
    assert "google_chirp3" in result["fallback_providers"]


def test_offline_voice_uses_apple_fallback():
    result = route_voice_request("Offline usa voce locale e prepara una preview grafica", {"offline": True})

    assert result["accepted"] is True
    assert result["primary_provider"] == "apple_speech_analyzer"
    assert "local_transcribe" in result["actions"]
    assert result["requires_human_review"] is True


def test_out_of_scope_voice_command_is_blocked():
    result = route_voice_request("Firma e invia la pratica al cliente")

    assert result["accepted"] is False
    assert result["reason"] == "FUORI_PERIMETRO_GRAFICO"
    assert "firma" in result["blocked_terms"]
    assert "invia" in result["blocked_terms"]
    assert result["actions"] == []


def test_provider_registry_is_future_proof():
    ids = {provider.id for provider in PROVIDERS}

    assert "openai_realtime_2" in ids
    assert "deepgram_flux" in ids
    assert "google_chirp3" in ids
    assert "apple_speech_analyzer" in ids
    assert len(PROVIDERS) >= 6


def test_v27_package_writes_outputs_and_has_no_secrets(tmp_path: Path):
    result = build_v27_package(output_root=tmp_path)

    assert result["ai_everywhere_voice_ready"] is True
    assert result["legal_fiscal_core_scope"] is False
    assert result["no_real_send"] is True
    assert result["no_signature"] is True
    assert result["no_secret"] is True
    assert result["score_average"] >= 97

    for output in result["outputs"].values():
        assert Path(output).exists()

    markdown = Path(result["outputs"]["markdown"]).read_text(encoding="utf-8")
    assert "OpenAI GPT-Realtime-2" in markdown
    assert "Legal.ai, Fiscal.ai e core non grafico restano fuori perimetro" in markdown
