from fastapi.testclient import TestClient

from backend.staging_app import app


def test_staging_exposes_only_synthetic_smoke_cases():
    client = TestClient(app)
    health = client.get("/health").json()
    assert health == {"status": "ok", "environment": "staging", "synthetic_only": True}
    cases = client.get("/api/staging/cases").json()
    assert len(cases) == 3
    for case in cases:
        flow = client.get(f"/api/staging/flow/{case['id']}").json()
        assert flow["ok"] is True
        assert flow["stages"] == 12
        assert flow["artifacts"]["manifest"]["dati_sintetici"] is True
    catalog = client.get("/api/staging/catalog-demo").json()
    assert catalog["modulo"]["fallback"] is False
    assert catalog["layout"]["module_count_placed"] == 20
