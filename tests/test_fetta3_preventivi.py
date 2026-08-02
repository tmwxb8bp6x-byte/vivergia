import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import app
from backend.storage import storage


ANCHORS = Path(__file__).parents[1] / "backend" / "fixtures" / "officina_ancore_reali.json"


def test_fetta3_cancello_flero_preventivo_roi_sal_coerente():
    cases = json.loads(ANCHORS.read_text())["casi"]
    flerocase = next(item for item in cases if item["id"] == "flero-scuola-moro")
    with TestClient(app) as client:
        login = client.post("/auth/login", json={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        imported = client.post("/commesse/import", headers=headers, files={
            "file": ("flero.json", json.dumps({"casi": [flerocase]}).encode(), "application/json")
        })
        assert imported.status_code == 200, imported.text
        commessa_id = imported.json()["commesse"][0]["id"]
        response = client.post(f"/commesse/{commessa_id}/preventivi", headers=headers, json={
            "produzione_annua_kwh": 21000,
            "autoconsumo_ratio": 0.35,
            "autoconsumo_ratio_con_accumulo": 0.65,
            "costo_fv_eur_kwp": 900,
            "costo_accumulo_eur_kwh": 500,
            "accumulo_kwh": 20,
            "valore_autoconsumo_eur_kwh": 0.22,
            "valore_immessa_eur_kwh": 0.08,
            "costi_annui_eur": 250,
            "anni_simulazione": 20,
            "sal_quote": {"acconto": 0.30, "avanzamento": 0.40, "saldo": 0.30},
        })
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["validazione"] == "PROVVISORIO / DA VALIDARE"
        assert body["pdf_ref"]
        assert storage.path(body["pdf_ref"]).stat().st_size > 0
        scenarios = {item["nome"]: item for item in body["risultato"]["scenari"]}
        for item in scenarios.values():
            assert item["produzione_annua_kwh"] == item["autoconsumo_kwh"] + item["immessa_kwh"]
        assert scenarios["con_accumulo"]["autoconsumo_kwh"] == 13650.0
        assert body["risultato"]["sal_totale_eur"] == scenarios["con_accumulo"]["investimento_eur"]
