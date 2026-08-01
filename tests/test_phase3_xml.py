import xml.etree.ElementTree as ET

from fastapi.testclient import TestClient

from backend.app import app
from backend.storage import storage
from backend.validators.adm_xml import XSD_CORRENTE, is_energia_elettrica_xml_valid


ADM_NS = "http://energiaelettrica.jaxb.types.controlliEEGN.accise.adm.finanze.it"


def auth_headers(client, email="operatore@vivergia.local", password="demo-operatore"):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def _find_declaration(client, headers, denominazione, pod=None, anno_imposta=None, periodo=None):
    response = client.get("/dichiarazioni", headers=headers)
    assert response.status_code == 200
    for item in response.json():
        if item["titolare"]["denominazione"] != denominazione:
            continue
        if pod is not None and item["impianto"]["pod"] != pod:
            continue
        if anno_imposta is not None and item["anno_imposta"] != anno_imposta:
            continue
        if periodo is not None and item["periodo"] != periodo:
            continue
        return item
    raise AssertionError(f"Dichiarazione non trovata: {denominazione}")


def test_annuale_45kw_genera_xml_adm_2021_validato_e_regressione():
    with TestClient(app) as client:
        op = auth_headers(client)
        declaration = _find_declaration(
            client,
            op,
            "SINTETICO - Officina FV 45 kW annuale",
            "IT001E00SYNTH45",
            anno_imposta=2026,
            periodo="ANNO",
        )

        response = client.post(f"/dichiarazioni/{declaration['id']}/calcola", headers=op)
        assert response.status_code == 200
        body = response.json()
        snapshot = body["risultato_snapshot"]

        assert body["stato"] == "CALCOLATA"
        assert snapshot["accisa_dovuta_eur"] == 187.88
        assert snapshot["saldo_eur"] == 211.12
        assert snapshot["schema_version"] == XSD_CORRENTE.name
        assert snapshot["xml_status"] == "XML_ANNUALE_ADM_VALIDATO"
        assert snapshot["xml_validato"] is True
        assert snapshot["identificativi_adm_placeholder"] is True
        assert "bozza-vivergia-0.2" not in storage.path(body["xml_ref"]).read_text()
        assert is_energia_elettrica_xml_valid(storage.path(body["xml_ref"]))

        tree = ET.parse(storage.path(body["xml_ref"]))
        root = tree.getroot()
        assert root.tag == f"{{{ADM_NS}}}EnergiaElettrica"
        element_order = [child.tag.split("}", 1)[-1] for child in root if not callable(child.tag)]
        assert element_order == ["Dich", "Anno", "A", "E", "G", "P", "Q"]


def test_sotto_soglia_non_genera_xml_accise_spurio():
    with TestClient(app) as client:
        op = auth_headers(client)
        declaration = _find_declaration(client, op, "Fixture Dossena - sotto soglia")

        response = client.post(f"/dichiarazioni/{declaration['id']}/calcola", headers=op)
        assert response.status_code == 200
        body = response.json()
        snapshot = body["risultato_snapshot"]

        assert body["stato"] == "CALCOLATA"
        assert body["xml_ref"] is None
        assert snapshot["classificazione_dogane"] == "sotto_soglia_non_dovuta"
        assert snapshot["accisa_dovuta_eur"] == 0.0
        assert snapshot["xml_status"] == "NON_GENERATO_SOTTO_SOGLIA_ACCISA_NON_DOVUTA"
        assert client.get(f"/dichiarazioni/{declaration['id']}/xml", headers=op).status_code == 404


def test_semestrale_2026_resta_provvisorio_non_validato_e_regressione():
    with TestClient(app) as client:
        op = auth_headers(client)
        base = _find_declaration(
            client,
            op,
            "SINTETICO - Officina FV 45 kW annuale",
            "IT001E00SYNTH45",
            anno_imposta=2026,
            periodo="ANNO",
        )
        created = client.post(
            "/dichiarazioni",
            headers=op,
            json={
                "titolare_id": base["titolare_id"],
                "impianto_id": base["impianto_id"],
                "anno_imposta": 2026,
                "periodo": "SEM1",
                "acconti_versati_eur": 50.0,
            },
        )
        assert created.status_code == 200
        dichiarazione_id = created.json()["id"]
        readings = [
            {"mese": 1, "prodotta_kwh": 1800.0, "immessa_kwh": 1260.0},
            {"mese": 2, "prodotta_kwh": 2400.0, "immessa_kwh": 1680.0},
            {"mese": 3, "prodotta_kwh": 3600.0, "immessa_kwh": 2520.0},
            {"mese": 4, "prodotta_kwh": 4800.0, "immessa_kwh": 3360.0},
            {"mese": 5, "prodotta_kwh": 6000.0, "immessa_kwh": 4200.0},
            {"mese": 6, "prodotta_kwh": 6600.0, "immessa_kwh": 4620.0},
        ]
        assert client.post(f"/dichiarazioni/{dichiarazione_id}/letture", headers=op, json={"letture": readings}).status_code == 200

        response = client.post(f"/dichiarazioni/{dichiarazione_id}/calcola", headers=op)
        assert response.status_code == 200
        body = response.json()
        snapshot = body["risultato_snapshot"]

        assert snapshot["accisa_dovuta_eur"] == 94.5
        assert snapshot["saldo_eur"] == 44.5
        assert snapshot["schema_version"] == "provvisorio-vivergia-semestrale-2026"
        assert snapshot["xml_status"] == "SEMESTRALE_2026_PROVVISORIO_NON_VALIDATO"
        assert snapshot["xml_validato"] is False
        xml_text = storage.path(body["xml_ref"]).read_text()
        assert "provvisorio-vivergia-semestrale-2026" in xml_text
        assert not is_energia_elettrica_xml_valid(storage.path(body["xml_ref"]))
