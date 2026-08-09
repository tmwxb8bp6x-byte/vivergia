import json
from io import BytesIO
from uuid import uuid4
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from backend.adapters.indogana import (
    AdmWebServiceS2S,
    DichiarazioneMeta,
    InvioManualeSPID,
    adapter_for_channel,
)
from backend.app import app


def auth_headers(client, email="operatore@vivergia.local", password="demo-operatore"):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def meta() -> DichiarazioneMeta:
    return DichiarazioneMeta(
        dichiarazione_id=77,
        anno_imposta=2026,
        periodo="SEM1",
        titolare_denominazione="Cliente Test",
        codice_ditta_adm="TOE77000C",
        canale_invio="spid_cliente",
    )


def test_adapter_manual_spid_produce_pacchetto_zip():
    adapter = InvioManualeSPID()
    package = adapter.prepara_pacchetto(b"%PDF-test", b"<EnergiaElettrica/>", meta())

    assert package.filename == "vivergia-dogane-77-2026-SEM1-spid.zip"
    assert package.content_type == "application/zip"
    assert package.manifest["trasmissione_automatica"] is False

    with ZipFile(BytesIO(package.data)) as archive:
        names = set(archive.namelist())
        assert "dichiarazione-77.pdf" in names
        assert "dichiarazione-77.xml" in names
        assert "ISTRUZIONI_INVIO_SPID_PUDM.txt" in names
        manifest = json.loads(archive.read("manifest.json"))
        instructions = archive.read("ISTRUZIONI_INVIO_SPID_PUDM.txt").decode("utf-8")

    assert manifest["codice_ditta_adm"] == "TOE77000C"
    assert manifest["canale_invio"] == "spid_cliente"
    assert "SPID" in instructions
    assert "Vivergia prepara" in instructions

    outcome = adapter.trasmetti(b"<xml/>", meta())
    assert outcome.stato == "DA_INVIARE_CLIENTE"
    assert outcome.trasmesso is False
    assert outcome.id_trasmissione is None


def test_adapter_factory_e_stub_s2s_non_trasmettono():
    assert isinstance(adapter_for_channel("spid_cliente"), InvioManualeSPID)
    assert isinstance(adapter_for_channel("manuale"), InvioManualeSPID)
    assert isinstance(adapter_for_channel("s2s"), AdmWebServiceS2S)

    stub = AdmWebServiceS2S()
    outcome = stub.trasmetti(b"<xml/>", meta())
    assert outcome.stato == "SEMESTRALE_PROVVISORIO_NON_TRASMISSIBILE"
    package = stub.prepara_pacchetto(b"%PDF", b"<xml/>", meta())
    assert package.manifest["validazione_xsd"] == "PROVVISORIO_SEMESTRALE_2026_NON_VALIDATO"


def test_endpoint_pacchetto_spid_restituisce_zip_pdf_xml_istruzioni():
    suffix = uuid4().hex[:8]
    with TestClient(app) as client:
        response = client.post(
            "/intake/dogane",
            json={
                "denominazione": f"Pacchetto SPID {suffix}",
                "cf_piva": "09876543210",
                "codice_ditta_adm": "GOE13001F",
                "email": f"pacchetto-{suffix}@vivergia.local",
                "password": "password-pacchetto",
                "sede": "Via Pacchetto 1, Genova",
                "referente": "Cliente Pacchetto",
                "ufficio_adm": "ADM Genova",
                "pod": f"IT001E00PK{suffix[:6].upper()}",
                "potenza_kw": 45.0,
                "ubicazione": "Via Pacchetto 1, Genova",
                "data_attivazione": "01/01/2026",
                "anno_imposta": 2026,
                "periodo": "SEM1",
                "prodotta_kwh": 30000,
                "immessa_kwh": 21000,
            },
        )
        assert response.status_code == 200
        body = response.json()
        headers = {"Authorization": "Bearer " + body["access_token"]}
        declaration_id = body["dichiarazione"]["id"]

        package = client.post(f"/dichiarazioni/{declaration_id}/pacchetto-spid", headers=headers)
        assert package.status_code == 200
        assert package.headers["content-type"].startswith("application/zip")

        with ZipFile(BytesIO(package.content)) as archive:
            names = set(archive.namelist())
            assert f"dichiarazione-{declaration_id}.pdf" in names
            assert f"dichiarazione-{declaration_id}.xml" in names
            assert "ISTRUZIONI_INVIO_SPID_PUDM.txt" in names
            manifest = json.loads(archive.read("manifest.json"))

        assert manifest["dichiarazione_id"] == declaration_id
        assert manifest["trasmissione_automatica"] is False

        audit = client.get(f"/dichiarazioni/{declaration_id}/audit", headers=headers).json()
        assert "PREPARA_PACCHETTO_SPID" in [event["azione"] for event in audit]


def test_endpoint_s2s_stub_resta_protetto_e_non_cambia_stato():
    suffix = uuid4().hex[:6]
    with TestClient(app) as client:
        op = auth_headers(client)
        titolare = client.post(
            "/titolari",
            headers=op,
            json={
                "denominazione": f"S2S Stub {suffix}",
                "cf_piva": "12345678901",
                "codice_ditta_adm": "TOE99000C",
                "sede": "Via S2S 1, Genova",
                "referente": "Cliente S2S",
                "email": f"s2s-{suffix}@vivergia.local",
                "ufficio_adm": "ADM Genova",
            },
        )
        assert titolare.status_code == 200
        titolare_id = titolare.json()["id"]
        impianto = client.post(
            "/impianti",
            headers=op,
            json={
                "titolare_id": titolare_id,
                "pod": f"IT001E00S2S{suffix.upper()}",
                "potenza_kw": 45.0,
                "tipo": "ASSOGGETTATO",
                "ubicazione": "Via S2S 1, Genova",
                "data_attivazione": "01/01/2026",
                "officina_elettrica": True,
                "regime_fiscale": "assoggettato",
            },
        )
        assert impianto.status_code == 200
        user = client.post(
            "/auth/users",
            headers=op,
            json={
                "email": f"cliente-s2s-{suffix}@vivergia.local",
                "password": "demo-cliente",
                "ruolo": "cliente",
                "titolare_id": titolare_id,
            },
        )
        assert user.status_code == 200
        declaration = client.post(
            "/dichiarazioni",
            headers=op,
            json={
                "titolare_id": titolare_id,
                "impianto_id": impianto.json()["id"],
                "anno_imposta": 2026,
                "periodo": "SEM1",
                "canale_invio": "s2s",
                "regime_fiscale": "assoggettato",
            },
        )
        assert declaration.status_code == 200
        declaration_id = declaration.json()["id"]
        readings = [{"mese": i, "prodotta_kwh": 5000.0, "immessa_kwh": 3500.0} for i in range(1, 7)]
        assert client.post(f"/dichiarazioni/{declaration_id}/letture", headers=op, json={"letture": readings}).status_code == 200
        assert client.post(f"/dichiarazioni/{declaration_id}/calcola", headers=op).json()["stato"] == "CALCOLATA"
        assert client.post(f"/dichiarazioni/{declaration_id}/invia-al-cliente", headers=op).json()["stato"] == "IN_REVISIONE_CLIENTE"
        cliente = auth_headers(client, f"cliente-s2s-{suffix}@vivergia.local", "demo-cliente")
        assert client.post(f"/dichiarazioni/{declaration_id}/conferma", headers=cliente).json()["stato"] == "CONFERMATA"

        response = client.post(f"/dichiarazioni/{declaration_id}/trasmetti", headers=op)
        assert response.status_code == 503
        assert "semestrale 2026" in response.json()["detail"]
        assert client.get(f"/dichiarazioni/{declaration_id}", headers=op).json()["stato"] == "CONFERMATA"
