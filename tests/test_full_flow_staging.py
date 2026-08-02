from fastapi.testclient import TestClient

from backend.staging_app import app
from backend.full_flow import run_stress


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


def test_stress_report_counts_real_assertions_and_valid_combinations():
    report = run_stress(24, 20260802)
    assert report["passed"] == 24
    assert report["assertions_checked"] == 24 * 13
    assert report["matrix"]["invalid_combinations"] == 0
