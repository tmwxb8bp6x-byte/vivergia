from nazionale.cei_dataset import build_cei_dataset, crosscheck_unifilare_slots


def test_cei_values_are_versioned_and_ver():
    data = build_cei_dataset()
    assert data["fonte_url"].startswith("https://")
    assert data["norme"][0]["versione"] == "2022-03"
    assert all(item["stato"] == "VER" for item in data["norme"][0]["soglie"])


def test_slots_crosscheck_selects_bt_or_mt_dataset():
    assert crosscheck_unifilare_slots({"DG_In_A": 16})["norma"] == "CEI 0-21"
    assert crosscheck_unifilare_slots({"DG_In_A": 200}, connessione="MT")["norma"] == "CEI 0-16"
