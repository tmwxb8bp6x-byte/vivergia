from __future__ import annotations

import json
from pathlib import Path

from backend.cad_ai_patches import PatchPipeline
from backend.cad_capabilities import CapabilityPackLoader


ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "fixtures" / "capability-golden"
PACKS = ROOT / "dati" / "capability-packs" / "2080"


def _expected_detection(item: dict) -> dict:
    result = {"capability_id": item["capability_id"]}
    if "subject" in item:
        result["subject"] = item["subject"]
    if "target" in item:
        result["target"] = item["target"]
    if "status" in item:
        result["status"] = item["status"]
        result["values"] = item.get("values", {})
    return result


def _actual_detection(item: dict) -> dict:
    evidence = item["evidenza"]
    result = {
        "capability_id": item["capability_id"],
    }
    subject = evidence.get("modulo") or evidence.get("row_id") or evidence.get("stringa_sbilanciata")
    target = evidence.get("ostacolo") or evidence.get("stringa_riferimento")
    if subject is not None:
        result["subject"] = subject
    if target is not None:
        result["target"] = target
    if item.get("status"):
        result["status"] = item["status"]
        result["values"] = {
            "pitch_reale_m": evidence.get("pitch_reale_m"),
            "altezza_tracker_m": evidence.get("altezza_tracker_m"),
        }
    return result


def test_capability_2080_loader_and_thresholds_cover_all_golden_scenes():
    pipeline = PatchPipeline({})
    loader = CapabilityPackLoader(pipeline.registry)
    loaded = loader.load_directory(PACKS)

    assert {item["id"] for item in loaded} == {
        "modulo_su_ostacolo",
        "clearance_sotto_soglia",
        "ombra_interfila_VER",
        "sconfinamento_bordo_falda",
        "stringa_sbilanciata",
        "spiegazione_impatto_preview",
    }
    assert all(loader.registry.get(alias) for alias in ("set_module_clearance", "move_module_to_nearest_safe_cell", "increase_row_pitch"))
    assert not any(name in loader.registry.names() for name in ("firma", "invia", "deposita"))
    assert any(entry.get("soglia", {}).get("valore_numerico") == 1.0 for entry in loader._thresholds["clearance_sotto_soglia"])

    fixtures = sorted(GOLDEN.glob("GS*.json")) + sorted((GOLDEN / "reali").glob("GS_REAL*.json"))
    assert len(fixtures) == 11
    for path in fixtures:
        fixture = json.loads(path.read_text(encoding="utf-8"))
        scene = loader.scene_from_fixture(fixture)
        run = PatchPipeline(scene, registry=loader.registry)
        before = json.dumps(run.scene, sort_keys=True)
        detections = loader.detect_and_propose(run, scene)
        actual = sorted((_actual_detection(item) for item in detections), key=lambda item: (item["capability_id"], item.get("subject", ""), item.get("target", "")))
        expected = sorted((_expected_detection(item) for item in fixture["detections_attese"]), key=lambda item: (item["capability_id"], item.get("subject", ""), item.get("target", "")))
        assert actual == expected, path.name
        assert all(item["proposal"]["applied"] is False for item in detections), path.name
        assert all(item["stato_output"] == "BOZZA_DA_VALIDARE" for item in detections), path.name
        assert json.dumps(run.scene, sort_keys=True) == before, path.name


def test_stringa_sbilanciata_usa_datasheet_reali_sullo_stesso_mppt():
    fixture = json.loads((GOLDEN / "GS05_stringa_sbilanciata_podenzano.json").read_text(encoding="utf-8"))
    scene = CapabilityPackLoader.scene_from_fixture(fixture)
    scene.update({
        "module_id": "seraphim_srp_620_btz_bg",
        "inverter_id": "huawei_sun2000_330ktl_h1",
        "strings": [
            {"id": "S_A", "module_count": 24, "mppt_id": "MPPT-1"},
            {"id": "S_B", "module_count": 18, "mppt_id": "MPPT-1"},
        ],
        "site": {},
    })
    loader = CapabilityPackLoader(PatchPipeline({}).registry)
    loader.load_directory(PACKS)
    run = PatchPipeline(scene, registry=loader.registry)
    before = json.dumps(run.scene, sort_keys=True)

    detections = loader.detect_and_propose(run, run.scene)

    assert len(detections) == 1
    detection = detections[0]
    assert detection["capability_id"] == "stringa_sbilanciata"
    assert detection["evidenza"]["motivo"] == "MODULI_DIVERSI_SULLO_STESSO_MPPT"
    assert detection["evidenza"]["datasheet_rule"] == "podenzano_srp620_huawei330"
    assert detection["evidenza"]["n_min"] == 11
    assert detection["evidenza"]["n_max"] == 32
    assert detection["evidenza"]["max_parallel_imp"] == 4
    assert detection["evidenza"]["max_parallel_isc"] == 8
    assert detection["evidenza"]["tmin_cella_status"] == "VER_SITE_TMIN_CELLA_MANCANTE"
    assert detection["proposal"]["applied"] is False
    assert detection["stato_output"] == "BOZZA_DA_VALIDARE"
    assert json.dumps(run.scene, sort_keys=True) == before
