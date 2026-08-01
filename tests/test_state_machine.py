from fastapi.testclient import TestClient

from backend.app import app


def auth_headers(client, email="operatore@vivergia.local", password="demo-operatore"):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def create_case(client, headers, suffix, potenza_kw=45.0, canale_invio="spid_cliente"):
    titolare = client.post(
        "/titolari",
        headers=headers,
        json={
            "denominazione": f"STATO TEST {suffix}",
            "cf_piva": "12345678901",
            "codice_ditta_adm": f"TOE{suffix:05d}C",
            "sede": "Via Stati 1, Genova",
            "referente": "Test Stati",
            "email": f"stati{suffix}@vivergia.local",
            "ufficio_adm": "ADM Genova",
        },
    )
    assert titolare.status_code == 200
    impianto = client.post(
        "/impianti",
        headers=headers,
        json={
            "titolare_id": titolare.json()["id"],
            "pod": f"IT001ESTM{suffix:05d}",
            "potenza_kw": potenza_kw,
            "tipo": "FV",
            "ubicazione": "Via Stati 1, Genova",
            "data_attivazione": "01/01/2026",
            "officina_elettrica": potenza_kw > 20,
        },
    )
    assert impianto.status_code == 200
    user = client.post(
        "/auth/users",
        headers=headers,
        json={
            "email": f"cliente-stati{suffix}@vivergia.local",
            "password": "demo-cliente",
            "ruolo": "cliente",
            "titolare_id": titolare.json()["id"],
        },
    )
    assert user.status_code == 200
    declaration = client.post(
        "/dichiarazioni",
        headers=headers,
        json={
            "titolare_id": titolare.json()["id"],
            "impianto_id": impianto.json()["id"],
            "anno_imposta": 2026,
            "periodo": "ANNO",
            "canale_invio": canale_invio,
        },
    )
    assert declaration.status_code == 200
    return declaration.json(), f"cliente-stati{suffix}@vivergia.local"


def add_valid_readings(client, headers, dichiarazione_id):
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
    response = client.post(f"/dichiarazioni/{dichiarazione_id}/letture", headers=headers, json={"letture": readings})
    assert response.status_code == 200


def login_cliente(client, email):
    return auth_headers(client, email, "demo-cliente")


def state_events(audit):
    return [
        event
        for event in audit
        if event["payload"].get("stato_prima") is not None and event["payload"].get("stato_dopo") is not None
    ]


def test_macchina_stati_percorso_spid_completo_con_audit():
    with TestClient(app) as client:
        op = auth_headers(client)
        declaration, cliente_email = create_case(client, op, 50101)
        add_valid_readings(client, op, declaration["id"])
        cliente = login_cliente(client, cliente_email)

        assert client.post(f"/dichiarazioni/{declaration['id']}/calcola", headers=op).json()["stato"] == "CALCOLATA"
        assert client.post(f"/dichiarazioni/{declaration['id']}/invia-al-cliente", headers=op).json()["stato"] == "IN_REVISIONE_CLIENTE"
        assert client.post(f"/dichiarazioni/{declaration['id']}/conferma", headers=cliente).json()["stato"] == "CONFERMATA"
        sent = client.post(
            f"/dichiarazioni/{declaration['id']}/segna-inviata?protocollo_adm=ADM-STATE-001",
            headers={**cliente, "Content-Type": "application/octet-stream"},
            content=b"ricevuta adm",
        )
        assert sent.json()["stato"] == "INVIATA"
        outcome = client.post(
            f"/dichiarazioni/{declaration['id']}/esito",
            headers=op,
            json={"esito": "RICEVUTA_OK", "protocollo_adm": "ADM-STATE-001"},
        )
        assert outcome.json()["stato"] == "RICEVUTA_OK"

        audit = client.get(f"/dichiarazioni/{declaration['id']}/audit", headers=op).json()
        path = [
            (event["payload"]["stato_prima"], event["payload"]["stato_dopo"], event["azione"])
            for event in state_events(audit)
        ]
        assert path == [
            ("BOZZA", "CALCOLATA", "CALCOLA_GENERA_ARTEFATTI"),
            ("CALCOLATA", "IN_REVISIONE_CLIENTE", "INVIA_AL_CLIENTE"),
            ("IN_REVISIONE_CLIENTE", "CONFERMATA", "CONFERMA_CLIENTE"),
            ("CONFERMATA", "INVIATA", "SEGNA_INVIATA_SPID_CLIENTE"),
            ("INVIATA", "RICEVUTA_OK", "REGISTRA_ESITO_ADM"),
        ]


def test_guardie_bloccano_salti_e_modifiche_dopo_revisione():
    with TestClient(app) as client:
        op = auth_headers(client)
        declaration, cliente_email = create_case(client, op, 50102)
        cliente = login_cliente(client, cliente_email)

        too_early = client.post(f"/dichiarazioni/{declaration['id']}/conferma", headers=cliente)
        assert too_early.status_code == 409

        add_valid_readings(client, op, declaration["id"])
        assert client.post(f"/dichiarazioni/{declaration['id']}/calcola", headers=op).json()["stato"] == "CALCOLATA"
        assert client.post(f"/dichiarazioni/{declaration['id']}/invia-al-cliente", headers=op).json()["stato"] == "IN_REVISIONE_CLIENTE"

        recalc = client.post(f"/dichiarazioni/{declaration['id']}/calcola", headers=op)
        assert recalc.status_code == 409

        edit_readings = client.post(
            f"/dichiarazioni/{declaration['id']}/letture",
            headers=op,
            json={"letture": [{"mese": 1, "prodotta_kwh": 2000.0, "immessa_kwh": 1000.0}]},
        )
        assert edit_readings.status_code == 409

        update = client.put(
            f"/dichiarazioni/{declaration['id']}",
            headers=op,
            json={"acconti_versati_eur": 12.0},
        )
        assert update.status_code == 409


def test_operatore_non_puo_segnare_inviata_spid_al_posto_del_cliente():
    with TestClient(app) as client:
        op = auth_headers(client)
        declaration, cliente_email = create_case(client, op, 50103)
        add_valid_readings(client, op, declaration["id"])
        cliente = login_cliente(client, cliente_email)

        client.post(f"/dichiarazioni/{declaration['id']}/calcola", headers=op)
        client.post(f"/dichiarazioni/{declaration['id']}/invia-al-cliente", headers=op)
        assert client.post(f"/dichiarazioni/{declaration['id']}/conferma", headers=cliente).json()["stato"] == "CONFERMATA"

        response = client.post(
            f"/dichiarazioni/{declaration['id']}/ricevuta?protocollo_adm=ADM-OP-NO",
            headers=op,
            files={"file": ("ricevuta.txt", b"ricevuta", "text/plain")},
        )
        assert response.status_code == 403


def test_blocco_dati_incoerenti_e_riapertura_dopo_risoluzione():
    with TestClient(app) as client:
        op = auth_headers(client)
        declaration, _ = create_case(client, op, 50104)
        readings = [{"mese": i, "prodotta_kwh": 1000.0, "immessa_kwh": 700.0} for i in range(1, 13)]
        readings[4]["immessa_kwh"] = 2000.0
        response = client.post(f"/dichiarazioni/{declaration['id']}/letture", headers=op, json={"letture": readings})
        assert response.status_code == 200

        blocked = client.post(f"/dichiarazioni/{declaration['id']}/calcola", headers=op)
        assert blocked.status_code == 200
        body = blocked.json()
        assert body["stato"] == "BLOCCATA"
        assert body["pdf_ref"] is None
        assert body["xml_ref"] is None
        validazione_id = body["blocchi"][0]["id"]

        resolved = client.post(f"/validazioni/{validazione_id}/risolvi", headers=op)
        assert resolved.status_code == 200
        assert resolved.json()["stato"] == "BOZZA"

        audit = client.get(f"/dichiarazioni/{declaration['id']}/audit", headers=op).json()
        path = [
            (event["payload"]["stato_prima"], event["payload"]["stato_dopo"], event["azione"])
            for event in state_events(audit)
        ]
        assert ("BOZZA", "BLOCCATA", "CALCOLO_BLOCCATO") in path
        assert ("BLOCCATA", "BOZZA", "RISOLVI_VALIDAZIONE_BLOCCANTE") in path
