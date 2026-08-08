from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "backend" / "templates" / "voice.html"
SCRIPT = ROOT / "backend" / "static" / "v27-voice.js"


def test_voice_frontend_is_server_side_and_disclosed():
    html = TEMPLATE.read_text(encoding="utf-8")
    js = SCRIPT.read_text(encoding="utf-8")
    assert "/portal/voice/ws" in html
    assert "BOZZA DA VALIDARE" in html
    assert "AI" in html
    assert "OPENAI_API_KEY" not in html + js
    assert "portal/voice/consent" in js


def test_voice_frontend_has_no_send_signature_or_deposit_controls():
    html = TEMPLATE.read_text(encoding="utf-8").lower()
    assert html.count("<button") == 1
    assert "type=\"submit\"" not in html
    assert "getusermedia" in SCRIPT.read_text(encoding="utf-8").lower()


def test_voice_frontend_has_mock_mode_and_blocked_result_copy():
    js = SCRIPT.read_text(encoding="utf-8")
    assert 'get("mock") === "1"' in js
    assert "Bloccato: solo preview grafica." in js
