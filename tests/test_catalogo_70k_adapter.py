from catalogo_prodotti.catalogo_70k import find_inverters, find_modules, select_module
from catalogo_prodotti.demo_commessa import build_catalog_demo


def test_catalog_70k_filters_real_module_and_inverter():
    modules = find_modules(pmax_w=450, limit=5)
    inverters = find_inverters(pac_w=6000, limit=5)
    assert modules
    assert inverters
    assert any(item.fonte.endswith("catalogo_prodotti_70k.sqlite") for item in modules)
    assert any(item.fonte.endswith("catalogo_prodotti_70k.sqlite") for item in inverters)


def test_catalog_demo_feeds_layout_bom_and_string_sizing():
    demo = build_catalog_demo()
    assert demo["modulo"]["fallback"] is False
    assert demo["layout"]["module_count_placed"] == 20
    assert demo["bom"]["moduli"]["quantita"] == 20
    assert demo["string_sizing"]["module"]["nome"] == demo["modulo"]["nome"]
    assert demo["commessa"]["potenza_kwp"] == round(20 * demo["modulo"]["pmax_w"] / 1000, 3)


def test_catalog_falls_back_to_d2_seeds_when_sqlite_is_missing():
    module = select_module(pmax_w=440, db_path="/tmp/catalogo-d2-missing.sqlite")
    assert module.fallback is True
    assert module.fonte == "D2 seed fallback"
