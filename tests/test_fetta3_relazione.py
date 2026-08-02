import json

from fastapi.testclient import TestClient

from backend.app import app
from backend.relazioni_tecniche import SEZIONI_REALI_DOSSENA
from backend.storage import storage


def test_fetta3_relazione_tecnica_confronto_dossena():
    case = {
        "id": "dossena-relazione-gate",
        "ente": "Fixture Dossena - dati anagrafici oscurati",
        "ubicazione": "Fixture Dossena - ubicazione oscurata",
        "tipo_edificio": "residenziale",
        "potenza_kwp": 7.44,
        "potenza_kw_ac": 6.0,
        "moduli": {"numero": 32, "modello": "fixture", "wp": 270},
        "inverter": {"numero": 3, "modello": "fixture"},
        "connessione": "BT",
        "regime": "rinnovabili_uso_esente",
    }
    with TestClient(app) as client:
        login = client.post("/auth/login", json={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        imported = client.post("/commesse/import", headers=headers, files={
            "file": ("dossena.json", json.dumps({"casi": [case]}).encode(), "application/json")
        })
        assert imported.status_code == 200, imported.text
        commessa_id = imported.json()["commesse"][0]["id"]
        response = client.post(f"/commesse/{commessa_id}/relazioni-tecniche", headers=headers, json={
            "produzione_annua_kwh": 8500,
            "note_perito": "Verificare dati di rete, protezioni e allegati grafici.",
        })
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["stato"] == "bozza - DA VALIDARE PERITO"
        assert body["confronto_sezioni"]["mancanti"] == []
        assert len(body["confronto_sezioni"]["reale"]) == len(SEZIONI_REALI_DOSSENA)
        assert "4 CALCOLI E VERIFICHE DI PROGETTO" in body["confronto_sezioni"]["reale"]
        assert "5 DESCRIZIONE DELLE MISURE DI PROTEZIONE" in body["confronto_sezioni"]["generata"]
        assert "CONCLUSIONI" in body["confronto_sezioni"]["generata"]
        assert storage.path(body["pdf_ref"]).stat().st_size > 0
