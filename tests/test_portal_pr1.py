import re
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app import app


def test_portal_shell_auth_and_protected_case_endpoint():
    with TestClient(app) as client:
        assert client.get("/portal/login").status_code == 200
        assert client.get("/api/portal/cases/via-bidone").status_code == 401
        login = client.post(
            "/portal/login",
            data={"email": "operatore@vivergia.local", "password": "demo-operatore"},
            follow_redirects=False,
        )
        assert login.status_code == 303
        assert client.get("/portal").status_code == 200
        protected = client.get("/api/portal/cases/via-bidone")
        assert protected.status_code == 200


def test_portal_dogane_e2e_generates_validated_xml_and_shared_status_link():
    suffix = uuid4().hex[:8]
    with TestClient(app) as client:
        client.post("/portal/login", data={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        response = client.post(
            "/portal/dogane",
            data={
                "denominazione": f"SINTETICO - PR1 {suffix}",
                "email": "cliente.demo@vivergia.local",
                "sede": "Pontecorvo (FR)",
                "ubicazione": "Pontecorvo (FR)",
                "pod": f"IT001E00PR1{suffix}",
                "potenza_kw": "45",
                "anno_imposta": "2025",
                "periodo": "ANNO",
                "prodotta_kwh_mese": "1000",
                "immessa_kwh_mese": "500",
                "regime_fiscale": "assoggettato",
                "licenza_adm": "IT00VIE03002G",
                "diritto_licenza_eur": "23.24",
            },
            follow_redirects=False,
        )
        assert response.status_code == 303
        detail = client.get(response.headers["location"])
        assert detail.status_code == 200
        assert "XML annuale validato contro ADM 2021" in detail.text
        assert "Licenza ADM: FORMATO_OK" in detail.text
        assert "Diritto licenza: OK_BENCHMARK" in detail.text
        assert "AD-1 integrale: VUOTO_DA_CLIENTE" in detail.text
        assert "PUDM" in detail.text
        assert "IN REVISIONE CLIENTE" in detail.text
        link = re.search(r"/portal/status/[0-9]+\.[a-f0-9]+", detail.text)
        assert link is not None
        public_status = client.get(link.group(0))
        assert public_status.status_code == 200
        assert "BOZZA DA VALIDARE" in public_status.text


def test_portal_natural_intake_is_server_side_prefill_only():
    with TestClient(app) as client:
        result = client.post("/portal/intake/parse", data={"text": "carica un 90 kW a Pontecorvo"})
        assert result.status_code == 200
        assert result.json() == {
            "potenza_kw": 90.0,
            "ubicazione": "a Pontecorvo",
            "stato": "PRECOMPILAZIONE_DA_VERIFICARE",
        }
