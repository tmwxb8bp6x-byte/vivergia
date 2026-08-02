import json

from fastapi.testclient import TestClient

from backend.app import app


def test_fetta5_calcoli_dossena_riempiono_slot_unifilare():
    case = {
        "id": "dossena-calcoli-gate",
        "ente": "Fixture Dossena - dati anagrafici oscurati",
        "ubicazione": "Fixture Dossena - ubicazione oscurata",
        "potenza_kwp": 7.44, "potenza_kw_ac": 6.0, "connessione": "BT",
        "moduli": {"numero": 32, "descrizione": "26 x 270 Wp + 6 x 70 Wp", "sottocampi": [
            {"id": "S1", "moduli": 8, "potenza_wp": 2160, "vmp_v": 284.8, "voc_v": 370.4, "imp_a": 7.6, "isc_a": 8.2, "length_m": 20, "delta_v_real": 1.55, "delta_percent_real": 0.54, "reale": True},
            {"id": "S2", "moduli": 10, "potenza_wp": 2700, "vmp_v": 356.0, "voc_v": 463.0, "imp_a": 7.6, "isc_a": 8.2, "length_m": 10, "delta_v_real": 0.78, "delta_percent_real": 0.22, "reale": True},
            {"id": "S3", "moduli": 14, "potenza_wp": 2580, "vmp_v": 340.6, "voc_v": 443.6, "imp_a": 7.95, "isc_a": 8.5, "length_m": 15, "delta_v_real": 1.22, "delta_percent_real": 0.36, "reale": True},
        ]},
        "inverter": {"numero": 3, "uscite": [
            {"id": "INV1", "potenza_w": 3000, "corrente_a": 13.04},
            {"id": "INV2", "potenza_w": 3000, "corrente_a": 13.04},
            {"id": "INV3", "potenza_w": 3300, "corrente_a": 14.35},
        ]},
        "regime": "rinnovabili_uso_esente",
    }
    with TestClient(app) as client:
        login = client.post("/auth/login", json={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        imported = client.post("/commesse/import", headers=headers, files={
            "file": ("dossena.json", json.dumps({"casi": [case]}).encode(), "application/json")
        })
        commessa_id = imported.json()["commesse"][0]["id"]
        response = client.post(f"/commesse/{commessa_id}/calcoli-esecutivi", headers=headers, json={"dg_a": 16})
        assert response.status_code == 200, response.text
        body = response.json()
        slots = body["calcoli"]["unifilare_slots"]
        assert slots == {
            "DG_In_A": 16, "FV_protezione_stringa_A": 10, "DC_cavo_tipo": "H1Z2Z2-K",
            "DC_cavo_sezione_mm2": 4, "DC_sezionatore_A": 16, "DC_sezionatore_V": 690,
            "DC_fusibile_A": None, "AC_FV_differenziale_Idn_mA": 300,
            "AC_FV_differenziale_tipo": "A", "AC_utenze_differenziale_Idn_mA": 30,
            "AC_utenze_differenziale_tipo": "A", "SPI_DDI": "ABB CM-UFD.M22",
        }
        assert [item["potenza_wp"] for item in body["calcoli"]["stringhe"]] == [2160, 2700, 2580]
        assert body["calcoli"]["stringhe"][0]["caduta_tensione"]["delta_percent"] == 0.54
        assert body["calcoli"]["stato"] == "PROVVISORIO / DA VALIDARE"
