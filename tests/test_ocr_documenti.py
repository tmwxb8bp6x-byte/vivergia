from backend.copilot import extract_document_bytes


def test_direct_text_extracts_utility_fields_with_provenance():
    result = extract_document_bytes("visura.txt", b"Denominazione: Demo Srl\nP.IVA: 12345678901\nSede legale: Via Roma 1, Torino")
    assert result["campi"]["partita_iva"] == "12345678901"
    assert result["campi"]["denominazione"] == "Demo Srl"
    assert result["campi_provenienza"]["partita_iva"] == "TESTO_DIRETTO_DA_VERIFICARE"
    assert result["stato"] == "ESTRATTO_DA_VALIDARE"


def test_image_without_local_ocr_is_explicit_ver(monkeypatch):
    monkeypatch.setattr("backend.copilot.shutil.which", lambda name: None)
    result = extract_document_bytes("foto-visura.jpg", b"not-an-image")
    assert result["campi"] == {}
    assert result["stato"] == "VER_OCR_TOOL_ASSENTE"


def test_ocr_values_are_marked_uncertain(monkeypatch):
    monkeypatch.setattr("backend.copilot._ocr_content", lambda filename, content: ("POD: IT001E1234567890\nPotenza: 6 kW", "ocr_tesseract_locale"))
    result = extract_document_bytes("bolletta.png", b"image")
    assert result["campi"]["pod"] == "IT001E1234567890"
    assert result["campi"]["potenza_kw"] == 6.0
    assert result["campi_ver"] == ["pod", "potenza_kw"]
    assert result["campi_provenienza"]["pod"] == "OCR_LOCALE_DA_VERIFICARE"
