from catalogo_prodotti.parser import parse_datasheet_text
from catalogo_prodotti.schema import BatterySpec, InverterSpec, ModuleSpec, Product, create_catalog, upsert_product
from catalogo_prodotti.seeds import parse_seeds


def test_five_seed_datasheets_parse_and_trina_is_flagged():
    results = parse_seeds()
    assert [result.status for result in results[:5]] == ["PARSED"] * 5
    assert results[0].fields["pmax_w"] == 580
    assert results[0].fields["vmpp_v"] == 44.02
    assert results[0].fields["weight_kg"] == 31.8
    assert results[1].fields["weight_kg"] == 21.5
    assert results[1].fields["temp_coefficients"] == {"Pmax": -0.29, "Voc": -0.25, "Isc": 0.045}
    assert results[2].fields["pac_w"] == 6000
    assert results[2].fields["n_mppt"] == 2
    assert results[3].fields["n_dc_inputs"] == 6
    assert results[4].fields["chemistry"] == "LFP"
    assert results[4].fields["capacities_kwh"] == [5.12, 7.68, 10.24, 12.8]
    assert results[5].status == "REVIEW_REQUIRED"
    assert len(results[5].raw["pmax_bins_w"]) > 1


def test_multi_bin_selects_median_and_keeps_all_bins():
    result = parse_datasheet_text("POWER RANGE: 425-450 W", "module", "Trina", "multi")
    assert result.status == "REVIEW_REQUIRED"
    assert result.fields["pmax_w"] == 437.5
    assert result.raw["pmax_bins_w"] == [425.0, 450.0]


def test_seed_results_persist_in_product_database():
    engine = create_catalog("sqlite:///:memory:")
    results = parse_seeds()[:5]
    for result in results:
        upsert_product(engine, result)
    from sqlalchemy.orm import Session
    with Session(engine) as session:
        assert session.query(Product).count() == 5
        assert session.query(ModuleSpec).count() == 2
        assert session.query(InverterSpec).count() == 2
        assert session.query(BatterySpec).count() == 1
