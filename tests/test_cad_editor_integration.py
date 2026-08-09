from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app import app
from backend.cad_scene_assets import resolve_podenzano_glb


def test_portal_editor_routes_use_patch_pipeline_and_report_real_asset_status():
    with TestClient(app) as client:
        login = client.post("/portal/login", data={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        assert login.status_code in {200, 303}
        page = client.get("/portal/cad-editor")
        assert page.status_code == 200
        assert "BOZZA DA VALIDARE" in page.text
        assert resolve_podenzano_glb()["stato"] == "VER_ASSET_NON_DISPONIBILE"
        scene = client.get("/portal/cad-editor/scene")
        assert scene.status_code == 200
        assert 'canvas id="view"' in scene.text
        assert "M5 sintetico" in scene.text

        proposal = client.post("/portal/cad-editor/propose", json={
            "source": "editor_testo",
            "intent": {"action": "move_module", "module_id": "POD-M1", "delta": {"x": 0.4}},
        })
        assert proposal.status_code == 200
        proposed = proposal.json()
        assert proposed["stato"] == "PROPOSTA_DA_CONFERMA"
        assert proposed["asset"]["stato"] == "VER_ASSET_NON_DISPONIBILE"

        applied = client.post("/portal/cad-editor/apply", json={"patch_id": proposed["patch_id"]})
        assert applied.status_code == 200
        assert applied.json()["stato"] == "APPLICATA_IN_SCENA"
        assert client.post("/portal/cad-editor/undo").json()["stato"] == "UNDO_APPLICATO"
        assert client.post("/portal/cad-editor/redo").json()["stato"] == "REDO_APPLICATO"
