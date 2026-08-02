import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import app


ANCHORS = Path(__file__).parents[1] / "backend" / "fixtures" / "officina_ancore_reali.json"


def test_fetta2_cancello_flero_e_caab():
    cases = json.loads(ANCHORS.read_text())["casi"]
    expected = {
        "flero-scuola-moro": {
            "classificazione_regime": "soglia_20kw_borderline",
            "codici": {"RETE_CONNESSIONE", "GSE_CONFIGURAZIONE", "GAUDI_ANAGRAFICA", "COMUNE_EDILIZIA", "VVF_SCREENING"},
        },
        "caab-bologna": {
            "classificazione_regime": "officina_sopra_soglia",
            "codici": {"RETE_CONNESSIONE", "GSE_CONFIGURAZIONE", "GAUDI_ANAGRAFICA", "COMUNE_EDILIZIA",
                       "DOGANE_OFFICINA", "PROGETTO_ELETTRICO", "CABINA_MT", "VVF_SCREENING",
                       "ACCUMULO_GSE_DSO"},
        },
    }
    with TestClient(app) as client:
        login = client.post("/auth/login", json={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        imported = client.post("/commesse/import", headers=headers, files={
            "file": ("ancore.json", ANCHORS.read_bytes(), "application/json")
        }).json()["commesse"]
        by_code = {item["codice"]: item for item in imported}
        for code, assertion in expected.items():
            generated = client.post(f"/commesse/{by_code[code]['id']}/pratiche", headers=headers)
            assert generated.status_code == 200, generated.text
            body = generated.json()
            assert body["classificazione_regime"] == assertion["classificazione_regime"]
            assert {item["codice"] for item in body["pratiche"]} == assertion["codici"]
            assert all(item["validazione"] == "PROVVISORIO / DA VALIDARE" for item in body["pratiche"])
            vvf = next(item for item in body["pratiche"] if item["codice"] == "VVF_SCREENING")
            assert vvf["stato"] == "DA_VERIFICARE"
            assert vvf["obbligatoria"] is False
