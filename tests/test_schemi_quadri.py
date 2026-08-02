import json
from types import SimpleNamespace

from disegni.schemi_quadri import build_quadri_graph, export_pdf, quadri_to_svg


SLOTS = {
    "unifilare_slots": {
        "DG_In_A": 16,
        "AC_FV_differenziale_Idn_mA": 300,
        "AC_FV_differenziale_tipo": "A",
        "AC_utenze_differenziale_Idn_mA": 30,
        "DC_sezionatore_A": 16,
        "DC_sezionatore_V": 690,
        "SPI_DDI": "ABB CM-UFD.M22",
    },
    "stringhe": [{"id": "S1", "moduli": 8}, {"id": "S2", "moduli": 8}, {"id": "S3", "moduli": 8}],
}


def commessa(storage=False):
    return SimpleNamespace(
        potenza_kw_ac=15.0,
        inverter_json=json.dumps({"mppt": 3}),
        connessione_json=json.dumps({"fasi": "trifase"}),
        accumulo_json=json.dumps({"presente": storage, "kwh": 10.24}),
    )


def test_d3_quadri_contiene_composizione_e_soglie_ver():
    graph = build_quadri_graph(commessa(True), SLOTS)
    assert [item["id"] for item in graph["quadri"][:3]] == ["qdc_utenze", "qfv_ac", "qparallelo"]
    assert len([item for item in graph["quadri"] if item["id"].startswith("qdc_")]) == 4
    assert all(item["status"] == "VER" for item in graph["soglie"])
    qfv = next(item for item in graph["quadri"] if item["id"] == "qfv_ac")
    assert any("Idn 300 mA" in node["detail"] for node in qfv["nodes"])
    parallel = next(item for item in graph["quadri"] if item["id"] == "qparallelo")
    assert any(node["label"] == "Accumulo" for node in parallel["nodes"])


def test_d3_svg_reuses_iec_symbols_and_exports_pdf(tmp_path):
    svg = quadri_to_svg(build_quadri_graph(commessa(), SLOTS))
    assert 'id="breaker"' in svg
    assert 'id="rcd"' in svg
    assert 'id="disconnect"' in svg
    assert 'id="spd"' in svg
    assert 'id="pi"' in svg
    assert "11.08 kW" in svg and ">VER</tspan>" in svg
    path = tmp_path / "schemi-quadri.pdf"
    export_pdf(svg, path)
    assert path.exists() and path.stat().st_size > 0
