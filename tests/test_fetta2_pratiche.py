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
            if code == "caab-bologna":
                assert vvf["stato"] == "DA_AVVIARE"
                assert vvf["obbligatoria"] is True
            else:
                assert vvf["stato"] == "DA_VERIFICARE"
                assert vvf["obbligatoria"] is False


def test_fetta2_cancello_confronto_zoagli_segrate_teatro():
    cases = [
        {
            "id": "zoagli-gate",
            "ente": "Zoagli / Cammarata",
            "ubicazione": "Fixture tecnica Zoagli",
            "tipo_edificio": "impianto FV",
            "potenza_kwp": 7.04,
            "potenza_kw_ac": 6.0,
            "connessione": "BT",
            "accumulo": True,
            "accumulo_kwh": 10.24,
            "interfaccia": "CEI 0-21 DDI",
            "m2_non_accise": True,
            "regime": "rinnovabili_uso_esente",
            "classificazione_attesa": "sotto_soglia_non_dovuta",
        },
        {
            "id": "segrate-gate",
            "ente": "Segrate inSun",
            "ubicazione": "Fixture tecnica Segrate",
            "tipo_edificio": "universita/campus",
            "potenza_kwp": 119.11,
            "potenza_kw_ac": 110.0,
            "connessione": "DA COMPLETARE",
            "interfaccia": "CEI 0-21 DDI",
            "accumulo": False,
            "regime": "rinnovabili_uso_esente",
            "classificazione_attesa": "officina_sopra_soglia",
        },
        {
            "id": "teatro-stabile-genova",
            "ente": "Teatro Stabile di Genova (Sala Mercato)",
            "ubicazione": "Piazza Borgo Pila 42, Genova",
            "tipo_edificio": "teatro/cultura",
            "potenza_kwp": 16.0,
            "potenza_kw_ac": 15.0,
            "connessione": "BT",
            "accumulo": False,
            "regime": "rinnovabili_uso_esente",
            "classificazione_attesa": "sotto_soglia_non_dovuta",
        },
    ]
    expected = {
        "zoagli-gate": {"RETE_CONNESSIONE", "GSE_CONFIGURAZIONE", "GAUDI_ANAGRAFICA", "COMUNE_EDILIZIA", "AUTOTEST_DDI", "ACCUMULO_GSE_DSO", "DICHIARAZIONE_M2_NON_ACCISA"},
        "segrate-gate": {"RETE_CONNESSIONE", "GSE_CONFIGURAZIONE", "GAUDI_ANAGRAFICA", "COMUNE_EDILIZIA", "DOGANE_OFFICINA", "PROGETTO_ELETTRICO", "VVF_SCREENING", "AUTOTEST_DDI"},
        "teatro-stabile-genova": {"RETE_CONNESSIONE", "GSE_CONFIGURAZIONE", "GAUDI_ANAGRAFICA", "COMUNE_EDILIZIA", "AUTOTEST_DDI", "VVF_SCREENING"},
    }
    with TestClient(app) as client:
        login = client.post("/auth/login", json={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        imported = client.post("/commesse/import", headers=headers, files={
            "file": ("gate.json", json.dumps({"casi": cases}).encode(), "application/json")
        })
        assert imported.status_code == 200, imported.text
        for item in imported.json()["commesse"]:
            generated = client.post(f"/commesse/{item['id']}/pratiche", headers=headers)
            assert generated.status_code == 200, generated.text
            body = generated.json()
            assert body["classificazione_regime"] == next(case for case in cases if case["id"] == item["codice"])["classificazione_attesa"]
            assert {row["codice"] for row in body["pratiche"]} == expected[item["codice"]]
            if item["codice"] in {"zoagli-gate", "teatro-stabile-genova"}:
                assert "DOGANE_OFFICINA" not in {row["codice"] for row in body["pratiche"]}
            if item["codice"] == "segrate-gate":
                vvf = next(row for row in body["pratiche"] if row["codice"] == "VVF_SCREENING")
                assert vvf["stato"] == "DA_AVVIARE" and vvf["obbligatoria"] is True
                assert "DOGANE_OFFICINA" in {row["codice"] for row in body["pratiche"]}
            elif item["codice"] == "teatro-stabile-genova":
                vvf = next(row for row in body["pratiche"] if row["codice"] == "VVF_SCREENING")
                assert vvf["stato"] == "DA_VERIFICARE" and vvf["obbligatoria"] is False
