import xml.etree.ElementTree as ET

from fastapi.testclient import TestClient

from backend.app import app
from backend.storage import storage
from backend.validators.adm_xml import XSD_CORRENTE, is_energia_elettrica_xml_valid
from genera import SEMESTRALE_2026_SCHEMA_PROVVISORIO
from parametri_fiscali import REGIME_FISCALE_ASSOGGETTATO, REGIME_FISCALE_RINNOVABILI_USO_ESENTE


ADM_NS = "http://energiaelettrica.jaxb.types.controlliEEGN.accise.adm.finanze.it"


def auth_headers(client, email="operatore@vivergia.local", password="demo-operatore"):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def create_45kw_declaration(
    client,
    headers,
    suffix,
    periodo="ANNO",
    anno_imposta=None,
    acconti=0.0,
    tipo="ASSOGGETTATO",
    regime_fiscale=REGIME_FISCALE_ASSOGGETTATO,
):
    if anno_imposta is None:
        anno_imposta = 2025 if periodo == "ANNO" else 2026
    titolare = client.post(
        "/titolari",
        headers=headers,
        json={
            "denominazione": f"SINTETICO XML {suffix}",
            "cf_piva": "12345678901",
            "codice_ditta_adm": f"TOE{suffix:05d}C",
            "sede": "Via Fittizia 1, Torino",
            "referente": "Seed XML",
            "email": f"xml{suffix}@vivergia.local",
            "ufficio_adm": "ADM Torino",
        },
    )
    assert titolare.status_code == 200
    impianto = client.post(
        "/impianti",
        headers=headers,
        json={
            "titolare_id": titolare.json()["id"],
            "pod": f"IT001EXML{suffix:05d}",
            "potenza_kw": 45.0,
            "tipo": tipo,
            "ubicazione": "Via Fittizia 1, Torino",
            "data_attivazione": "01/01/2026",
            "officina_elettrica": True,
            "regime_fiscale": regime_fiscale,
        },
    )
    assert impianto.status_code == 200
    declaration = client.post(
        "/dichiarazioni",
        headers=headers,
        json={
            "titolare_id": titolare.json()["id"],
            "impianto_id": impianto.json()["id"],
            "anno_imposta": anno_imposta,
            "periodo": periodo,
            "acconti_versati_eur": acconti,
            "regime_fiscale": regime_fiscale,
        },
    )
    assert declaration.status_code == 200
    readings = [
        {"mese": 1, "prodotta_kwh": 1800.0, "immessa_kwh": 1260.0},
        {"mese": 2, "prodotta_kwh": 2400.0, "immessa_kwh": 1680.0},
        {"mese": 3, "prodotta_kwh": 3600.0, "immessa_kwh": 2520.0},
        {"mese": 4, "prodotta_kwh": 4800.0, "immessa_kwh": 3360.0},
        {"mese": 5, "prodotta_kwh": 6000.0, "immessa_kwh": 4200.0},
        {"mese": 6, "prodotta_kwh": 6600.0, "immessa_kwh": 4620.0},
        {"mese": 7, "prodotta_kwh": 6900.0, "immessa_kwh": 4830.0},
        {"mese": 8, "prodotta_kwh": 6300.0, "immessa_kwh": 4410.0},
        {"mese": 9, "prodotta_kwh": 4800.0, "immessa_kwh": 3360.0},
        {"mese": 10, "prodotta_kwh": 3300.0, "immessa_kwh": 2310.0},
        {"mese": 11, "prodotta_kwh": 2100.0, "immessa_kwh": 1470.0},
        {"mese": 12, "prodotta_kwh": 1500.0, "immessa_kwh": 1050.0},
    ]
    if periodo == "SEM1":
        readings = readings[:6]
    if periodo == "SEM2":
        readings = readings[6:]
    response = client.post(f"/dichiarazioni/{declaration.json()['id']}/letture", headers=headers, json={"letture": readings})
    assert response.status_code == 200
    return declaration.json()


def create_under_threshold_declaration(client, headers, suffix):
    titolare = client.post(
        "/titolari",
        headers=headers,
        json={
            "denominazione": f"XML sotto soglia {suffix}",
            "cf_piva": "12345678901",
            "codice_ditta_adm": f"TOE{suffix:05d}C",
            "sede": "Via Fixture 2, Genova",
            "referente": "Seed XML",
            "email": f"xml-under{suffix}@vivergia.local",
            "ufficio_adm": "ADM Genova",
        },
    )
    assert titolare.status_code == 200
    impianto = client.post(
        "/impianti",
        headers=headers,
        json={
            "titolare_id": titolare.json()["id"],
            "pod": f"IT001EUND{suffix:05d}",
            "potenza_kw": 7.0,
            "tipo": "FV",
            "ubicazione": "Via Fixture 2, Genova",
            "data_attivazione": "01/01/2026",
            "officina_elettrica": False,
        },
    )
    assert impianto.status_code == 200
    declaration = client.post(
        "/dichiarazioni",
        headers=headers,
        json={
            "titolare_id": titolare.json()["id"],
            "impianto_id": impianto.json()["id"],
            "anno_imposta": 2025,
            "periodo": "ANNO",
        },
    )
    assert declaration.status_code == 200
    readings = [{"mese": i, "prodotta_kwh": 560.0, "immessa_kwh": 250.0} for i in range(1, 13)]
    response = client.post(f"/dichiarazioni/{declaration.json()['id']}/letture", headers=headers, json={"letture": readings})
    assert response.status_code == 200
    return declaration.json()


def test_annuale_45kw_genera_xml_adm_2021_validato_e_regressione():
    with TestClient(app) as client:
        op = auth_headers(client)
        declaration = create_45kw_declaration(client, op, 45101)

        response = client.post(f"/dichiarazioni/{declaration['id']}/calcola", headers=op)
        assert response.status_code == 200
        body = response.json()
        snapshot = body["risultato_snapshot"]

        assert body["stato"] == "CALCOLATA"
        assert snapshot["accisa_dovuta_eur"] == 187.88
        assert snapshot["saldo_eur"] == 187.88
        assert snapshot["diritto_licenza_eur"] == 23.24
        assert snapshot["diritto_licenza_in_liquidazione"] is False
        assert snapshot["regime_fiscale"] == REGIME_FISCALE_ASSOGGETTATO
        assert snapshot["schema_version"] == XSD_CORRENTE.name
        assert snapshot["xml_status"] == "XML_ANNUALE_ADM_VALIDATO"
        assert snapshot["xml_validato"] is True
        assert snapshot["identificativi_adm_placeholder"] is True
        xml_text = storage.path(body["xml_ref"]).read_text()
        assert "bozza-vivergia-0.2" not in xml_text
        assert "23.24" not in xml_text
        assert "23,24" not in xml_text
        assert is_energia_elettrica_xml_valid(storage.path(body["xml_ref"]))

        tree = ET.parse(storage.path(body["xml_ref"]))
        root = tree.getroot()
        assert root.tag == f"{{{ADM_NS}}}EnergiaElettrica"
        element_order = [child.tag.split("}", 1)[-1] for child in root if not callable(child.tag)]
        assert element_order == ["Dich", "Anno", "A", "G", "M", "P", "Q"]


def test_fv_45kw_rinnovabili_uso_esente_accisa_zero_xml_ag():
    with TestClient(app) as client:
        op = auth_headers(client)
        declaration = create_45kw_declaration(
            client,
            op,
            45201,
            tipo="FV",
            regime_fiscale=None,
        )

        response = client.post(f"/dichiarazioni/{declaration['id']}/calcola", headers=op)
        assert response.status_code == 200
        body = response.json()
        snapshot = body["risultato_snapshot"]

        assert body["stato"] == "CALCOLATA"
        assert body["regime_fiscale"] == REGIME_FISCALE_RINNOVABILI_USO_ESENTE
        assert snapshot["classificazione_dogane"] == "rinnovabili_uso_esente"
        assert snapshot["regime_fiscale"] == REGIME_FISCALE_RINNOVABILI_USO_ESENTE
        assert snapshot["accisa_dovuta_eur"] == 0.0
        assert snapshot["diritto_licenza_eur"] == 0.0
        assert snapshot["saldo_eur"] == 0.0
        assert snapshot["quota_assoggettata_kwh"] == 0.0
        assert list(snapshot["quadri"]) == ["A_produzione", "G_energia_ceduta_rete"]
        assert snapshot["xml_status"] == "XML_ANNUALE_ADM_VALIDATO"
        assert is_energia_elettrica_xml_valid(storage.path(body["xml_ref"]))

        tree = ET.parse(storage.path(body["xml_ref"]))
        root = tree.getroot()
        element_order = [child.tag.split("}", 1)[-1] for child in root if not callable(child.tag)]
        assert element_order == ["Dich", "Anno", "A", "G"]
        tags = [element.tag.split("}", 1)[-1] for element in root.iter() if not callable(element.tag)]
        assert "L" not in tags
        assert "M" not in tags
        assert "P" not in tags
        assert "Q" not in tags
        assert root.find(f"{{{ADM_NS}}}Dich/{{{ADM_NS}}}CodAtt").text == "01"


def test_sotto_soglia_non_genera_xml_accise_spurio():
    with TestClient(app) as client:
        op = auth_headers(client)
        declaration = create_under_threshold_declaration(client, op, 70101)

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
        created = create_45kw_declaration(client, op, 45102, periodo="SEM1", acconti=50.0)
        dichiarazione_id = created["id"]

        response = client.post(f"/dichiarazioni/{dichiarazione_id}/calcola", headers=op)
        assert response.status_code == 200
        body = response.json()
        snapshot = body["risultato_snapshot"]

        assert snapshot["accisa_dovuta_eur"] == 94.5
        assert snapshot["saldo_eur"] == 44.5
        assert snapshot["schema_version"] == SEMESTRALE_2026_SCHEMA_PROVVISORIO
        assert snapshot["xml_status"] == "SEMESTRALE_2026_PROVVISORIO_NON_VALIDATO"
        assert snapshot["xml_validato"] is False
        xml_text = storage.path(body["xml_ref"]).read_text()
        assert SEMESTRALE_2026_SCHEMA_PROVVISORIO in xml_text
        assert "DichiarazioneSemestraleEnergiaElettricaProvvisoria" in xml_text
        assert not is_energia_elettrica_xml_valid(storage.path(body["xml_ref"]))

        root = ET.parse(storage.path(body["xml_ref"])).getroot()
        assert root.attrib["validazione_xsd"] == "NON_ESEGUITA_XSD_2026_NON_PUBBLICO"
        assert root.find("Frontespizio/Periodo/Semestre").text == "1"
        assert [int(row.attrib["mese"]) for row in root.findall("QuadroA/RigaMensile")] == [1, 2, 3, 4, 5, 6]
        assert root.find("QuadriLiquidazioneProvvisori") is not None


def test_fv_45kw_semestrale_2026_esente_xml_modello_provvisorio_ag():
    with TestClient(app) as client:
        op = auth_headers(client)
        created = create_45kw_declaration(
            client,
            op,
            45202,
            periodo="SEM1",
            tipo="FV",
            regime_fiscale=None,
        )

        response = client.post(f"/dichiarazioni/{created['id']}/calcola", headers=op)
        assert response.status_code == 200
        body = response.json()
        snapshot = body["risultato_snapshot"]

        assert snapshot["regime_fiscale"] == REGIME_FISCALE_RINNOVABILI_USO_ESENTE
        assert snapshot["accisa_dovuta_eur"] == 0.0
        assert snapshot["saldo_eur"] == 0.0
        assert snapshot["quota_assoggettata_kwh"] == 0.0
        assert snapshot["schema_version"] == SEMESTRALE_2026_SCHEMA_PROVVISORIO
        assert snapshot["xml_status"] == "SEMESTRALE_2026_PROVVISORIO_NON_VALIDATO"
        assert snapshot["xml_validato"] is False

        root = ET.parse(storage.path(body["xml_ref"])).getroot()
        assert root.tag == "DichiarazioneSemestraleEnergiaElettricaProvvisoria"
        assert root.attrib["schema"] == SEMESTRALE_2026_SCHEMA_PROVVISORIO
        assert root.find("Frontespizio/Periodo/Anno").text == "2026"
        assert root.find("Frontespizio/Periodo/Semestre").text == "1"
        assert root.find("Frontespizio/Impianto/RegimeFiscale").text == REGIME_FISCALE_RINNOVABILI_USO_ESENTE
        assert root.find("QuadroA") is not None
        assert root.find("QuadroG") is not None
        assert root.find("AutoconsumoUsoProprioEsente") is not None
        assert root.find("RiepilogoRegime/AccisaDovutaEUR").text == "0.00"
        assert root.find("RiepilogoRegime/LNonRichiesto").text == "true"
        assert [int(row.attrib["mese"]) for row in root.findall("QuadroG/RigaMensile")] == [1, 2, 3, 4, 5, 6]
        tags = [element.tag for element in root.iter()]
        assert "QuadroL" not in tags
        assert "QuadroM" not in tags
        assert "QuadroP" not in tags
        assert "QuadroQ" not in tags
        assert root.find("QuadriLiquidazioneProvvisori") is None
