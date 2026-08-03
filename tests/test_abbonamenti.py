from datetime import datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from backend import models
from backend.app import app
from backend.db import SessionLocal


def test_iscrizione_pagamento_mock_gating_and_scadenza():
    email = f"professionista-{uuid4().hex}@vivergia.test"
    with TestClient(app) as client:
        registered = client.post("/auth/register/professionista", json={"email": email, "password": "test-password", "piano_codice": "pro", "periodo": "mensile"})
        assert registered.status_code == 200
        assert registered.json()["abbonamento"]["stato"] == "in_attesa_pagamento"
        assert registered.json()["abbonamento"]["canone_mensile_eur"] == 300.0

        login = client.post("/auth/login", json={"email": email, "password": "test-password"})
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        assert client.get("/portal/motori", headers=headers).status_code == 402

        paid = client.post("/abbonamento/mock-pagamento", headers=headers, json={"conferma_test": True})
        assert paid.status_code == 200
        assert paid.json()["test_mode"] is True
        assert paid.json()["abbonamento"]["stato"] == "attivo"
        assert client.get("/portal/motori", headers=headers).status_code == 200
        assert client.get("/portal/dossier", headers=headers).status_code == 200

        with SessionLocal() as session:
            subscription = session.query(models.Abbonamento).filter(models.Abbonamento.user_id == login.json()["user"]["id"]).one()
            subscription.expires_at = datetime.utcnow() - timedelta(seconds=1)
            session.commit()
        assert client.get("/portal/dossier", headers=headers).status_code == 402


def test_listino_non_contiene_percentuali_o_prezzi_per_pratica():
    with TestClient(app) as client:
        plans = client.get("/abbonamenti/piani")
        assert plans.status_code == 200
        raw = str(plans.json()).lower()
        assert "%" not in raw
        assert "per pratica" not in raw
