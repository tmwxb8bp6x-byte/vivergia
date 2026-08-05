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


def test_bologna_tessuto_gate_is_visible_in_edilizia_wizard():
    with TestClient(app) as client:
        assert client.post("/portal/login", data={"email": "operatore@vivergia.local", "password": "demo-operatore"}).status_code == 200
        response = client.post("/portal/edilizia", data={
            "comune": "Bologna", "tessuto": "TS_NA", "indice_proposto_mc_mq": "5.01", "altezza_proposta_m": "8"
        })
        assert response.status_code == 200
        assert "TS_NA" in response.text
        assert "SUPERA_LIMITE" in response.text
        assert "RUE Bologna art. 60" in response.text or "DA_CONFERMARE_PUG_VAR2" in response.text


def test_fv_wizard_shows_independent_p50_and_keeps_bankability_disabled(monkeypatch):
    monkeypatch.setattr("backend.portal_verticals.fetch_pvgis_pvcalc", lambda **kwargs: {"stato": "OK_PVGIS", "fonte": "https://re.jrc.ec.europa.eu/api/v5_3/PVcalc", "energia_kwh_anno": 4205219})
    with TestClient(app) as client:
        assert client.post("/portal/login", data={"email": "operatore@vivergia.local", "password": "demo-operatore"}).status_code == 200
        response = client.post("/portal/fv", data={"kwp": "3390"})
        assert response.status_code == 200
        assert "STIMA P50" in response.text
        assert "DA_TARARE" in response.text
        assert "NON_ABILITATA" in response.text
