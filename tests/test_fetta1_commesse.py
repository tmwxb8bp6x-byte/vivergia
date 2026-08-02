import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import app
from backend.commesse import classify_regime


ANCHORS = Path(__file__).parents[1] / "backend" / "fixtures" / "officina_ancore_reali.json"


def auth_headers(client):
    response = client.post("/auth/login", json={"email": "operatore@vivergia.local", "password": "demo-operatore"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_fetta1_classifica_le_otto_ancore_e_crea_bozze():
    payload = json.loads(ANCHORS.read_text())
    with TestClient(app) as client:
        headers = auth_headers(client)
        response = client.post("/commesse/import", headers=headers, files={
            "file": ("officina_ancore_reali.json", ANCHORS.read_bytes(), "application/json")
        })
        assert response.status_code == 200, response.text
        imported = response.json()["commesse"]
        assert len(imported) == len(payload["casi"]) == 8
        for item, expected in zip(imported, payload["casi"]):
            assert item["stato"] == "BOZZA"
            assert item["classificazione_regime"] == expected["classificazione_attesa"]
            assert item["fonte"]["classificazione_attesa"] == expected["classificazione_attesa"]


def test_fetta1_classificatore_gestisce_soglia_e_assoggettato():
    assert classify_regime(3.7, "rinnovabili_uso_esente", 3.78) == "sotto_soglia_non_dovuta"
    assert classify_regime(20.0, "rinnovabili_uso_esente", 19.53) == "soglia_20kw_borderline"
    assert classify_regime(45.0, "assoggettato", 45.0) == "officina_assoggettata"
