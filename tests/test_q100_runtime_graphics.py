import json
from pathlib import Path

from backend.q100_runtime_checks import collision_check, run_q100_runtime
from disegni.layout_moduli import build_layout


FIXTURE = Path(__file__).parent / "fixtures" / "q100_via_bidone_expected.json"


def test_q100_collision_runtime_passes_fixture_without_silent_correction():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    layout = build_layout(data["project"], data["segments"], data["module"], source="Q100 fixture")
    result = collision_check(layout)
    assert result["stato"] == data["expected"]["collision_check"]
    assert result["violazioni"] == []
    assert result["cartiglio"] == "BOZZA DA VALIDARE"


def test_q100_runtime_regression_has_no_runtime_failures(tmp_path):
    result = run_q100_runtime(output_dir=tmp_path)
    assert result["stato"] != "FAIL"
    assert result["controlli"]["collision_check"]["stato"] == "PASS"
    assert result["controlli"]["three_render_smoke"]["stato"] == "PASS"
    assert result["controlli"]["screenshot_tavole"]["stato"] in {"PASS", "VER"}
    tavole = result["controlli"]["screenshot_tavole"]["tavole"]
    for name in ("D1", "D3", "D4", "D5"):
        assert tavole[name]["stato"] == "PASS"
        assert tavole[name]["bbox_check"] == "PASS"
        assert tavole[name]["bbox"]["count"] > 0
        assert tavole[name]["bbox"]["partial_overlaps"] == []
    assert tavole["D7"]["stato"] == "VER"
    assert tavole["D7"]["bbox_check"] == "VER_NO_BBOX_METADATA"
    assert result["hard_limits"]
