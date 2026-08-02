from disegni.layout_moduli import build_layout, layout_to_svg, planimetria_to_svg, roof_segments_from_google, roof_segments_from_osm


def test_google_roof_segments_and_module_layout():
    segments = roof_segments_from_google({"solarPotential": {"roofSegmentStats": [{"segmentId": "R1", "pitchDegrees": 12, "azimuthDegrees": 180, "areaMeters2": 120}]}})
    layout = build_layout({"id": "tetto-reale-demo", "n_moduli": 20}, segments, {"length_mm": 1722, "width_mm": 1134, "pmax_w": 440})
    assert layout["module_count_placed"] == 20
    assert layout["segments"][0]["status"] == "VER"
    assert "bozza DA VALIDARE PERITO" in layout_to_svg(layout)
    assert "Planimetria fotovoltaica" in planimetria_to_svg(layout)


def test_osm_footprint_is_a_ver_candidate_with_area():
    segments = roof_segments_from_osm({"elements": [{"id": 7, "geometry": [{"lat": 44.0, "lon": 8.0}, {"lat": 44.0, "lon": 8.001}, {"lat": 44.001, "lon": 8.001}, {"lat": 44.001, "lon": 8.0}]}]})
    assert segments[0]["area_m2"] > 0
    assert segments[0]["source_status"] == "VER"
