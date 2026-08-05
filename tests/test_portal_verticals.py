from fastapi.testclient import TestClient

from backend.app import app


def test_unified_portal_exposes_all_server_side_verticals():
    with TestClient(app) as client:
        login = client.post(
            "/portal/login",
            data={"email": "operatore@vivergia.local", "password": "demo-operatore"},
        )
        assert login.status_code == 200
        dashboard = client.get("/portal")
        assert dashboard.status_code == 200
        for vertical in ("ape", "edilizia", "fv", "pnrr"):
            page = client.get(f"/portal/{vertical}")
            assert page.status_code == 200
            result = client.post(f"/portal/{vertical}", data={"comune": "Torino", "kwp": "3390"})
            assert result.status_code == 200
            assert "BOZZA DA VALIDARE" in result.text
            assert "Gate divergenze" in result.text


def test_verticals_require_portal_authentication():
    with TestClient(app) as client:
        for vertical in ("ape", "edilizia", "fv", "pnrr"):
            assert client.get(f"/portal/{vertical}").status_code == 401
