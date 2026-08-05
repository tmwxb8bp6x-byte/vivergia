from io import BytesIO

from fastapi.testclient import TestClient

from backend.app import app


def test_copilot_is_context_aware_and_cites_ruleset():
    with TestClient(app) as client:
        response = client.post("/portal/login", data={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        assert response.status_code == 200
        response = client.post("/portal/copilot", data={"message": "cosa manca per il sottotetto?", "vertical": "edilizia", "context_json": '{"comune":"Torino"}'})
        body = response.json()
        assert response.status_code == 200
        assert body["stato"] == "SUGGERIMENTO_DA_VALIDARE"
        assert body["citations"]
        assert "NUEA" in body["citations"][0]["testo"] or "Torino" in body["citations"][0]["fonte"]


def test_unified_intake_and_document_extraction_are_server_side():
    with TestClient(app) as client:
        response = client.post("/portal/login", data={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        assert response.status_code == 200
        intake = client.post("/portal/intake/parse-unified", data={"text": "connessione 90 kW a Pontecorvo con accumulo"}).json()
        assert intake["vertical"] == "fv"
        assert intake["potenza_kw"] == 90.0
        assert intake["accumulo"] is True

        document = client.post(
            "/portal/documents/extract",
            files={"file": ("visura.txt", BytesIO(b"Foglio 1351 Particella 449 Sub 104 POD IT001E1234567890 potenza 90 kW"), "text/plain")},
        )
        body = document.json()
        assert document.status_code == 200
        assert body["campi"]["foglio"] == "1351"
        assert body["campi"]["particella"] == "449"
        assert body["campi"]["subalterno"] == "104"
        assert body["campi"]["potenza_kw"] == 90.0
        assert body["stato"] == "ESTRATTO_DA_VALIDARE"
