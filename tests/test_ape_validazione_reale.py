from ape.validazione_reale import run_cened_scale, run_point_checks


def test_point_checks_use_real_fixture_inputs():
    rows = run_point_checks()
    assert len(rows) == 5
    assert all(row["input"]["YIE"] is not None for row in rows)
    assert rows[0]["ep_h_reale"] == 74.02
    assert rows[-1]["ep_h_reale"] == 9.2


def test_cened_scale_has_real_cohorts():
    report = run_cened_scale("storage/ape/validation/cened/sample-10000.csv")
    assert report["rows_read"] == 10000
    assert report["rows_usable"] > 1000
    assert report["cohorts"]
    assert all(item["motor_class"] == "VER" for item in report["cohorts"])
