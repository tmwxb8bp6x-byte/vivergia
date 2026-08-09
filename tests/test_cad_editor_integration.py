from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app import app
from backend.cad_scene_assets import resolve_podenzano_glb, resolve_via_bidone_gltf


def test_portal_editor_routes_use_patch_pipeline_and_report_real_asset_status():
    with TestClient(app) as client:
        login = client.post("/portal/login", data={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        assert login.status_code in {200, 303}
        page = client.get("/portal/cad-editor")
        assert page.status_code == 200
        assert "BOZZA DA VALIDARE" in page.text
        asset = resolve_podenzano_glb()
        if asset["stato"] == "REALE_DISPONIBILE":
            assert client.get("/portal/cad-editor/assets/podenzano.glb").status_code == 200
        else:
            assert asset["stato"] == "VER_ASSET_NON_DISPONIBILE"
            assert client.get("/portal/cad-editor/assets/podenzano.glb").status_code == 404
        scene = client.get("/portal/cad-editor/scene")
        assert scene.status_code == 200
        assert 'canvas id="view"' in scene.text
        if asset["stato"] == "REALE_DISPONIBILE":
            assert "3D reale — DTM" in scene.text
            assert "GLTFLoader" in scene.text
        else:
            assert "M5 sintetico/VER" in scene.text

        proposal = client.post("/portal/cad-editor/propose", json={
            "source": "editor_testo",
            "intent": {"action": "move_module", "module_id": "POD-M1", "delta": {"x": 0.4}},
        })
        assert proposal.status_code == 200
        proposed = proposal.json()
        assert proposed["stato"] == "PROPOSTA_DA_CONFERMA"
        assert proposed["asset"]["stato"] == asset["stato"]

        missing_token = client.post("/portal/cad-editor/apply", json={"patch_id": proposed["patch_id"]})
        assert missing_token.status_code == 422
        bad_token = client.post("/portal/cad-editor/apply", json={"patch_id": proposed["patch_id"], "confirmation_token": "wrong"})
        assert bad_token.status_code == 422
        applied = client.post("/portal/cad-editor/apply", json={"patch_id": proposed["patch_id"], "confirmation_token": proposed["confirmation_token"]})
        assert applied.status_code == 200
        assert applied.json()["stato"] == "APPLICATA_IN_SCENA"
        assert client.post("/portal/cad-editor/undo").json()["stato"] == "UNDO_APPLICATO"
        assert client.post("/portal/cad-editor/redo").json()["stato"] == "REDO_APPLICATO"


def test_capability_pack_proposes_without_auto_apply_and_requires_preview_token():
    with TestClient(app) as client:
        login = client.post("/portal/login", data={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        assert login.status_code in {200, 303}
        result = client.post("/portal/cad-editor/proactive")
        assert result.status_code == 200
        payload = result.json()
        assert payload["capabilities"][0]["id"] == "modulo-ostacolo-clearance-v1"
        assert payload["proposte"]
        proposal = payload["proposte"][0]["proposal"]
        assert proposal["stato"] == "PROPOSTA_DA_CONFERMA"
        assert proposal["applied"] is False
        assert payload["proposte"][0]["perche"]
        assert payload["proposte"][0]["impatto"]
        applied = client.post("/portal/cad-editor/apply", json={"patch_id": proposal["patch_id"], "confirmation_token": proposal["confirmation_token"]})
        assert applied.status_code == 200
        assert client.post("/portal/cad-editor/undo").json()["stato"] == "UNDO_APPLICATO"


def test_portal_proactive_loads_2080_and_reports_real_string_limits():
    with TestClient(app) as client:
        login = client.post("/portal/login", data={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        assert login.status_code in {200, 303}

        response = client.post("/portal/cad-editor/proactive")

        assert response.status_code == 200
        payload = response.json()
        capability_ids = {item["id"] for item in payload["capabilities"]}
        assert {"modulo_su_ostacolo", "clearance_sotto_soglia", "stringa_sbilanciata"} <= capability_ids
        detections = [item for item in payload["proposte"] if item["capability_id"] == "stringa_sbilanciata"]
        assert detections
        detection = detections[-1]
        assert detection["evidenza"]["datasheet_rule"] == "podenzano_srp620_huawei330"
        assert detection["evidenza"]["n_min"] == 11
        assert detection["evidenza"]["n_max"] == 32
        assert detection["evidenza"]["max_parallel_imp"] == 4
        assert detection["evidenza"]["max_parallel_isc"] == 8
        assert detection["evidenza"]["tmin_cella_status"] == "VER_SITE_TMIN_CELLA_MANCANTE"
        assert detection["proposal"]["applied"] is False
        assert payload["stato_output"] == "BOZZA_DA_VALIDARE"


def test_portal_viewer_selects_via_bidone_real_gltf_with_fallback_contract():
    asset = resolve_via_bidone_gltf()
    assert asset["stato"] == "REALE_DISPONIBILE"
    with TestClient(app) as client:
        login = client.post("/portal/login", data={"email": "operatore@vivergia.local", "password": "demo-operatore"})
        assert login.status_code in {200, 303}
        scene = client.get("/portal/cad-editor/scene?site=via-bidone")
        assert scene.status_code == 200
        assert "/portal/cad-editor/assets/via-bidone.gltf" in scene.text
        assert "Via Bidone · edificio" in scene.text
        assert "3D reale da DWG" in scene.text
        assert "BOZZA DA VALIDARE" in scene.text
        assert "fitToBounds(realBounds)" in scene.text
        assert client.get("/portal/cad-editor/assets/via-bidone.gltf").status_code == 200
