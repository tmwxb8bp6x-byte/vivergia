from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app import app


def auth_headers(client, email, password):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": "Bearer " + token}


def test_flusso_spid_cliente_end_to_end_con_audit():
    with TestClient(app) as client:
        op = auth_headers(client, "operatore@vivergia.local", "demo-operatore")
        cliente = auth_headers(client, "cliente.demo@vivergia.local", "demo-cliente")
        dash = client.get("/clienti/1/dashboard", headers=cliente).json()
        dichiarazione_id = dash["dichiarazioni"][0]["id"]

        calc = client.post(f"/dichiarazioni/{dichiarazione_id}/calcola", headers=op)
        assert calc.status_code == 200
        assert calc.json()["stato"] == "CALCOLATA"

        assert client.get(f"/dichiarazioni/{dichiarazione_id}/pdf", headers=cliente).status_code == 200
        assert client.get(f"/dichiarazioni/{dichiarazione_id}/xml", headers=cliente).status_code == 200

        review = client.post(f"/dichiarazioni/{dichiarazione_id}/invia-al-cliente", headers=op)
        assert review.json()["stato"] == "IN_REVISIONE_CLIENTE"

        confirmed = client.post(f"/dichiarazioni/{dichiarazione_id}/conferma", headers=cliente)
        assert confirmed.json()["stato"] == "CONFERMATA"

        sent = client.post(
            f"/dichiarazioni/{dichiarazione_id}/segna-inviata?protocollo_adm=ADM-TEST-001",
            headers={**cliente, "Content-Type": "application/octet-stream"},
            content=b"ricevuta adm test",
        )
        assert sent.json()["stato"] == "INVIATA"

        outcome = client.post(
            f"/dichiarazioni/{dichiarazione_id}/esito",
            headers=op,
            json={"esito": "RICEVUTA_OK", "protocollo_adm": "ADM-TEST-001"},
        )
        assert outcome.json()["stato"] == "RICEVUTA_OK"

        audit = client.get(f"/dichiarazioni/{dichiarazione_id}/audit", headers=op).json()
        actions = [event["azione"] for event in audit]
        assert "CALCOLA_GENERA_ARTEFATTI" in actions
        assert "INVIA_AL_CLIENTE" in actions
        assert "CONFERMA_CLIENTE" in actions
        assert "SEGNA_INVIATA_SPID_CLIENTE" in actions
        assert "REGISTRA_ESITO_ADM" in actions


def test_endpoint_protetti_richiedono_login():
    with TestClient(app) as client:
        response = client.get("/clienti/1/dashboard")
        assert response.status_code == 401


def test_accesso_per_ruolo_area_cliente_e_operatore():
    with TestClient(app) as client:
        op = auth_headers(client, "operatore@vivergia.local", "demo-operatore")
        cliente = auth_headers(client, "cliente.demo@vivergia.local", "demo-cliente")

        dash = client.get("/clienti/1/dashboard", headers=cliente)
        assert dash.status_code == 200
        dichiarazione_id = dash.json()["dichiarazioni"][0]["id"]

        assert client.post(f"/dichiarazioni/{dichiarazione_id}/calcola", headers=cliente).status_code == 403
        assert client.post(
            "/auth/users",
            headers=cliente,
            json={"email": "no-role@vivergia.local", "password": "x", "ruolo": "cliente", "titolare_id": 1},
        ).status_code == 403

        assert client.get("/clienti/1/dashboard", headers=op).status_code == 200


def test_scadenzario_2026_espone_prossima_scadenza_e_lista_cliente():
    with TestClient(app) as client:
        cliente = auth_headers(client, "cliente.demo@vivergia.local", "demo-cliente")

        response = client.get("/clienti/1/scadenzario?oggi=2026-08-01", headers=cliente)
        assert response.status_code == 200
        body = response.json()

        assert body["prossima_scadenza"]["periodo"] == "SEM1"
        assert body["prossima_scadenza"]["anno_imposta"] == 2026
        assert body["prossima_scadenza"]["scadenza"] == "2026-09-30"
        assert body["prossima_scadenza"]["scadenza_label"] == "30/09/2026"
        assert not any(item["periodo"] == "ANNO" and item["anno_imposta"] >= 2026 for item in body["scadenze"])
        assert any(
            item["periodo"] == "SEM2" and item["anno_imposta"] == 2026 and item["scadenza"] == "2027-03-31"
            for item in body["scadenze"]
        )
        response_2027 = client.get("/clienti/1/scadenzario?oggi=2027-02-01", headers=cliente)
        assert response_2027.status_code == 200
        body_2027 = response_2027.json()
        assert body_2027["prossima_scadenza"]["periodo"] == "SEM2"
        assert body_2027["prossima_scadenza"]["anno_imposta"] == 2026
        assert body_2027["prossima_scadenza"]["scadenza"] == "2027-03-31"
        assert not any(item["periodo"] == "ANNO" and item["anno_imposta"] >= 2026 for item in body_2027["scadenze"])

        dash = client.get("/clienti/1/dashboard", headers=cliente)
        assert dash.status_code == 200
        payload = dash.json()
        assert payload["scadenzario"]["prossima_scadenza"] is not None
        assert payload["dichiarazioni"][0]["scadenza"]["scadenza_label"]


def test_api_rifiuta_annuale_dal_2026():
    with TestClient(app) as client:
        op = auth_headers(client, "operatore@vivergia.local", "demo-operatore")
        response = client.post(
            "/dichiarazioni",
            headers=op,
            json={"titolare_id": 1, "impianto_id": 1, "anno_imposta": 2026, "periodo": "ANNO"},
        )
        assert response.status_code == 422
        assert "annuale solo fino al 2025" in response.json()["detail"]


def test_intake_dogane_crea_pratica_cliente_pdf_xml_e_ricevuta():
    with TestClient(app) as client:
        payload = {
            "denominazione": "Intake Energia S.r.l.",
            "cf_piva": "09876543210",
            "codice_ditta_adm": "GOE12000C",
            "email": "intake.cliente@vivergia.local",
            "password": "password-intake",
            "sede": "Via Test 10, Genova",
            "referente": "Cliente Intake",
            "ufficio_adm": "ADM Genova",
            "pod": "IT001E00INTAKE",
            "potenza_kw": 35.0,
            "ubicazione": "Via Test 10, Genova",
            "data_attivazione": "10/01/2026",
            "anno_imposta": 2026,
            "periodo": "SEM2",
            "prodotta_kwh": 24000,
            "immessa_kwh": 16800,
            "acconti_versati_eur": 10.0,
        }
        response = client.post("/intake/dogane", json=payload)
        assert response.status_code == 200
        body = response.json()
        token_headers = {"Authorization": "Bearer " + body["access_token"]}
        declaration = body["dichiarazione"]
        assert declaration["stato"] == "IN_REVISIONE_CLIENTE"
        assert declaration["risultato_snapshot"]["tot_autoconsumo_kwh"] == 7200.0

        assert client.get(f"/dichiarazioni/{declaration['id']}/pdf", headers=token_headers).status_code == 200
        assert client.get(f"/dichiarazioni/{declaration['id']}/xml", headers=token_headers).status_code == 200

        confirmed = client.post(f"/dichiarazioni/{declaration['id']}/conferma", headers=token_headers)
        assert confirmed.status_code == 200
        assert confirmed.json()["stato"] == "CONFERMATA"

        uploaded = client.post(
            f"/dichiarazioni/{declaration['id']}/ricevuta?protocollo_adm=ADM-INTAKE-001",
            headers=token_headers,
            files={"file": ("ricevuta.txt", b"ricevuta adm reale", "text/plain")},
        )
        assert uploaded.status_code == 200
        assert uploaded.json()["stato"] == "INVIATA"
        assert uploaded.json()["protocollo_adm"] == "ADM-INTAKE-001"

        audit = client.get(f"/dichiarazioni/{declaration['id']}/audit", headers=token_headers).json()
        actions = [event["azione"] for event in audit]
        assert "INTAKE_CALCOLATO" in actions
        assert "INTAKE_IN_REVISIONE_CLIENTE" in actions
        assert "CONFERMA_CLIENTE" in actions
        assert "UPLOAD_RICEVUTA_E_SEGNA_INVIATA" in actions


def test_flusso_area_cliente_spid_upload_ricevuta_ed_esito_cliente():
    suffix = uuid4().hex[:8]
    email = f"ui-cliente-{suffix}@vivergia.local"
    with TestClient(app) as client:
        op = auth_headers(client, "operatore@vivergia.local", "demo-operatore")
        response = client.post(
            "/intake/dogane",
            json={
                "denominazione": f"UI FV Esente {suffix}",
                "cf_piva": "09876543210",
                "codice_ditta_adm": "GOE12002D",
                "email": email,
                "password": "password-ui",
                "sede": "Via UI 10, Genova",
                "referente": "Cliente UI",
                "ufficio_adm": "ADM Genova",
                "pod": f"IT001E00UI{suffix[:6].upper()}",
                "potenza_kw": 45.0,
                "ubicazione": "Via UI 10, Genova",
                "data_attivazione": "10/01/2026",
                "anno_imposta": 2026,
                "periodo": "SEM1",
                "prodotta_kwh": 30000,
                "immessa_kwh": 21000,
                "acconti_versati_eur": 0.0,
            },
        )
        assert response.status_code == 200
        body = response.json()
        cliente = {"Authorization": "Bearer " + body["access_token"]}
        declaration = body["dichiarazione"]
        dichiarazione_id = declaration["id"]

        assert declaration["stato"] == "IN_REVISIONE_CLIENTE"
        assert declaration["risultato_snapshot"]["regime_fiscale"] == "rinnovabili_uso_esente"
        assert declaration["risultato_snapshot"]["accisa_dovuta_eur"] == 0.0

        update_after_review = client.put(
            f"/dichiarazioni/{dichiarazione_id}",
            headers=op,
            json={"acconti_versati_eur": 1.0},
        )
        assert update_after_review.status_code == 409

        confirmed = client.post(f"/dichiarazioni/{dichiarazione_id}/conferma", headers=cliente)
        assert confirmed.status_code == 200
        assert confirmed.json()["stato"] == "CONFERMATA"

        operator_receipt = client.post(
            f"/dichiarazioni/{dichiarazione_id}/ricevuta?protocollo_adm=ADM-UI-NO",
            headers=op,
            files={"file": ("ricevuta.txt", b"ricevuta operatore", "text/plain")},
        )
        assert operator_receipt.status_code == 403

        uploaded = client.post(
            f"/dichiarazioni/{dichiarazione_id}/ricevuta?protocollo_adm=ADM-UI-OK",
            headers=cliente,
            files={"file": ("ricevuta.txt", b"ricevuta adm ok", "text/plain")},
        )
        assert uploaded.status_code == 200
        assert uploaded.json()["stato"] == "INVIATA"

        outcome = client.post(
            f"/dichiarazioni/{dichiarazione_id}/esito",
            headers=cliente,
            json={"esito": "RICEVUTA_OK", "protocollo_adm": "ADM-UI-OK"},
        )
        assert outcome.status_code == 200
        assert outcome.json()["stato"] == "RICEVUTA_OK"

        audit = client.get(f"/dichiarazioni/{dichiarazione_id}/audit", headers=cliente).json()
        actions = [event["azione"] for event in audit]
        assert actions[-3:] == ["CONFERMA_CLIENTE", "UPLOAD_RICEVUTA_E_SEGNA_INVIATA", "REGISTRA_ESITO_ADM"]


def test_crud_titolare_operatore():
    with TestClient(app) as client:
        op = auth_headers(client, "operatore@vivergia.local", "demo-operatore")
        created = client.post(
            "/titolari",
            headers=op,
            json={
                "denominazione": "CRUD Energia S.r.l.",
                "cf_piva": "11122233344",
                "codice_ditta_adm": "SVE12001C",
                "sede": "Via CRUD 1, Savona",
                "referente": "Referente iniziale",
                "email": "crud@vivergia.local",
                "ufficio_adm": "ADM Savona",
            },
        )
        assert created.status_code == 200
        titolare_id = created.json()["id"]

        updated = client.put(
            f"/titolari/{titolare_id}",
            headers=op,
            json={"referente": "Referente aggiornato"},
        )
        assert updated.status_code == 200
        assert updated.json()["referente"] == "Referente aggiornato"

        listed = client.get("/titolari", headers=op)
        assert listed.status_code == 200
        assert any(item["id"] == titolare_id for item in listed.json())

        deleted = client.delete(f"/titolari/{titolare_id}", headers=op)
        assert deleted.status_code == 200
        assert deleted.json()["ok"] is True


def test_blocco_dati_incoerenti_non_calcola():
    with TestClient(app) as client:
        op = auth_headers(client, "operatore@vivergia.local", "demo-operatore")
        created = client.post(
            "/dichiarazioni",
            headers=op,
            json={"titolare_id": 1, "impianto_id": 1, "anno_imposta": 2026, "periodo": "SEM1"},
        ).json()
        dichiarazione_id = created["id"]
        readings = [{"mese": i, "prodotta_kwh": 1000, "immessa_kwh": 700} for i in range(1, 7)]
        readings[4]["immessa_kwh"] = 2000
        client.post(f"/dichiarazioni/{dichiarazione_id}/letture", headers=op, json={"letture": readings})
        response = client.post(f"/dichiarazioni/{dichiarazione_id}/calcola", headers=op)
        body = response.json()
        assert body["stato"] == "BLOCCATA"
        assert body["blocchi"]
        assert body["pdf_ref"] is None
        assert body["xml_ref"] is None


def test_sotto_soglia_gestito_senza_accisa():
    with TestClient(app) as client:
        op = auth_headers(client, "operatore@vivergia.local", "demo-operatore")
        impianto = client.post(
            "/impianti",
            headers=op,
            json={
                "titolare_id": 1,
                "pod": "IT001E00SOTTO20",
                "potenza_kw": 19.5,
                "tipo": "FV",
                "ubicazione": "Fixture sotto soglia",
                "data_attivazione": "01/01/2026",
                "officina_elettrica": False,
            },
        ).json()
        declaration = client.post(
            "/dichiarazioni",
            headers=op,
            json={"titolare_id": 1, "impianto_id": impianto["id"], "anno_imposta": 2026, "periodo": "SEM1"},
        ).json()
        readings = [{"mese": i, "prodotta_kwh": 500, "immessa_kwh": 250} for i in range(1, 7)]
        client.post(f"/dichiarazioni/{declaration['id']}/letture", headers=op, json={"letture": readings})
        response = client.post(f"/dichiarazioni/{declaration['id']}/calcola", headers=op)
        body = response.json()
        assert body["stato"] == "CALCOLATA"
        assert body["risultato_snapshot"]["obbligo_officina"] is False
        assert body["risultato_snapshot"]["accisa_dovuta_eur"] == 0.0
