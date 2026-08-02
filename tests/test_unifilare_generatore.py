import json
from types import SimpleNamespace

from disegni.unifilare_generatore import build_graph, compare_topology, export_dwg, export_pdf, graph_to_svg


SLOTS = {
    "unifilare_slots": {
        "DG_In_A": 16, "AC_FV_differenziale_Idn_mA": 300, "AC_FV_differenziale_tipo": "A",
        "AC_utenze_differenziale_Idn_mA": 30, "DC_cavo_tipo": "H1Z2Z2-K", "DC_cavo_sezione_mm2": 4,
        "DC_sezionatore_A": 16, "DC_sezionatore_V": 690, "SPI_DDI": "ABB CM-UFD.M22",
    },
    "stringhe": [
        {"id": "S1", "moduli": 8, "potenza_wp": 2160},
        {"id": "S2", "moduli": 10, "potenza_wp": 2700},
        {"id": "S3", "moduli": 14, "potenza_wp": 2580},
    ],
    "uscite_inverter": [{"id": "INV1", "potenza_w": 3000}, {"id": "INV2", "potenza_w": 3000}, {"id": "INV3", "potenza_w": 3300}],
}


def commessa(code, kwp, ac, phases, strings, mppt, storage=False, m2_omesso=False):
    return SimpleNamespace(
        codice=code, potenza_kwp_dc=kwp, potenza_kw_ac=ac,
        moduli_json=json.dumps({"numero_stringhe": strings}),
        inverter_json=json.dumps({"mppt": mppt}),
        connessione_json=json.dumps({"fasi": phases}),
        accumulo_json=json.dumps({"presente": storage, "kwh": 10.24}),
        fonte_json=json.dumps({"m2_omesso": m2_omesso}),
    )


def test_unifilare_cancello_zoagli_teatro_dossena_topologia_e_pdf(tmp_path):
    dossena = build_graph(commessa("dossena", 7.44, 6.0, "trifase", 3, 3), SLOTS)
    zoagli = build_graph(commessa("zoagli", 7.04, 6.0, "trifase", 2, 2, True, True), {**SLOTS, "stringhe": SLOTS["stringhe"][:2], "uscite_inverter": SLOTS["uscite_inverter"][:2]})
    teatro = build_graph(commessa("teatro", 16.0, 15.0, "trifase", 4, 2), {**SLOTS, "stringhe": [{"id": "S1", "moduli": 10}, {"id": "S2", "moduli": 10}, {"id": "S3", "moduli": 10}, {"id": "S4", "moduli": 10}], "uscite_inverter": SLOTS["uscite_inverter"][:2]})

    common = {"rete_bt", "misuratore_scambio", "interruttore_generale", "protezione_interfaccia", "nodo_parallelo", "quadro_utenze", "quadro_fv", "misuratore_produzione", "inverter", "mppt", "sezionatore_dc", "spd_dc", "stringa", "terra"}
    assert compare_topology(dossena, common, 23)["topologia_coerente"]
    assert "misuratore_produzione" not in {n["tipo"] for n in zoagli["nodi"]}
    assert "accumulo" in {n["tipo"] for n in zoagli["nodi"]}
    assert len([n for n in teatro["nodi"] if n["tipo"] == "stringa"]) == 4
    assert all(compare_topology(item, common | ({"misuratore_produzione"} if item is not zoagli else set()))["nodi_attesi_mancanti"] == [] for item in (dossena, teatro))

    svg = graph_to_svg(dossena)
    assert 'id="breaker"' in svg and 'id="pi"' in svg and 'id="spd"' in svg
    assert "ABB CM-UFD.M22" in svg and "bozza - DA VALIDARE PERITO" in svg
    assert "In 16 A" in svg and "Idn 300 mA" in svg and "Idn 30 mA" in svg
    assert "8 moduli · 2160 Wp · 4 mmq" in svg
    assert "in_a=" not in svg and "differenziale_idn_ma=" not in svg
    wide = graph_to_svg(teatro)
    assert 'height="1030"' in wide
    assert int(wide.split('width="')[1].split('"')[0]) > 1120
    zoagli_svg = graph_to_svg(zoagli)
    assert "Accumulo" in zoagli_svg and "x1=\"" in zoagli_svg
    output = tmp_path / "dossena-unifilare.pdf"
    export_pdf(svg, output)
    assert output.stat().st_size > 0


def test_iec_catalog_metadata_and_dxf_export(tmp_path):
    graph = build_graph(commessa("dossena", 7.44, 6.0, "trifase", 3, 3), SLOTS)
    svg = graph_to_svg(graph)
    assert 'id="breaker"' in svg
    assert 'id="disconnect"' in svg
    assert 'id="inverter_dcac"' in svg
    assert "IEC/CEI 07-13-05" in svg
    assert "VER" in svg
    path = tmp_path / "dossena.dxf"
    export_dwg(graph, path)
    assert path.exists() and path.stat().st_size > 0
