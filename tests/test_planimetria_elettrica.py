import re

from disegni.layout_moduli import build_layout, roof_segments_from_osm
from disegni.planimetria_elettrica import planimetria_elettrica_svg


def test_d5_draws_components_routes_and_cable_labels():
    segments = roof_segments_from_osm({"elements": [{"id": 9, "geometry": [{"lat": 44.0, "lon": 8.0}, {"lat": 44.0, "lon": 8.001}, {"lat": 44.001, "lon": 8.001}, {"lat": 44.001, "lon": 8.0}]}]})
    layout = build_layout({"id": "d5", "n_moduli": 8}, segments, {"length_mm": 1722, "width_mm": 1134})
    svg = planimetria_elettrica_svg(layout, {"stringhe": [{"id": "S1", "moduli": 8, "cavo_tipo": "H1Z2Z2-K", "sezione_mm2": 4}], "uscite_inverter": [{"cavo_tipo": "FG7(O)R", "sezione_mm2": 2.5}]})
    assert "Inverter" in svg and "Quadro FV" in svg and "M1 / POD" in svg
    assert "H1Z2Z2-K" in svg and "FG7(O)R" in svg and "bozza DA VALIDARE PERITO" in svg
    assert "d5-clip" in svg and "PE / terra" in svg


def test_d5_does_not_repeat_generic_dc_route_label():
    segments = roof_segments_from_osm({"elements": [{"id": 10, "geometry": [{"lat": 44.0, "lon": 8.0}, {"lat": 44.0, "lon": 8.001}, {"lat": 44.001, "lon": 8.001}, {"lat": 44.001, "lon": 8.0}]}]})
    layout = build_layout({"id": "d5-many", "n_moduli": 12}, segments, {"length_mm": 1722, "width_mm": 1134})
    svg = planimetria_elettrica_svg(layout, {"stringhe": [{"id": f"S{i}", "moduli": 4, "cavo_tipo": "H1Z2Z2-K", "sezione_mm2": 4} for i in range(1, 4)]})
    assert "DC verso inverter" not in svg
    assert svg.count("H1Z2Z2-K") == 6
    assert 'width="' in svg


def test_d5_inverter_has_a_dedicated_column_after_dc_cabinets():
    segments = roof_segments_from_osm({"elements": [{"id": 11, "geometry": [{"lat": 44.0, "lon": 8.0}, {"lat": 44.0, "lon": 8.001}, {"lat": 44.001, "lon": 8.001}, {"lat": 44.001, "lon": 8.0}]}]})
    layout = build_layout({"id": "d5-columns", "n_moduli": 12}, segments, {"length_mm": 1722, "width_mm": 1134})
    svg = planimetria_elettrica_svg(layout, {"stringhe": [{"id": f"S{i}", "moduli": 4} for i in range(1, 4)]})
    qdc_s2 = re.search(r'<text x="([0-9.]+)"[^>]*>QDC S2</text>', svg)
    inverter = re.search(r'<text x="([0-9.]+)"[^>]*>Inverter</text>', svg)
    assert qdc_s2 and inverter
    assert float(inverter.group(1)) - float(qdc_s2.group(1)) >= 200
