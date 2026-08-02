#!/usr/bin/env python3
"""Seed Dossena: usa lo stesso grafo e formatter del renderer applicativo."""
import json
from pathlib import Path
from types import SimpleNamespace

from disegni.unifilare_generatore import build_graph, export_pdf, graph_to_svg


def main() -> None:
    commessa = SimpleNamespace(
        codice="dossena", potenza_kwp_dc=7.44, potenza_kw_ac=6.0,
        moduli_json=json.dumps({"numero": 32}),
        inverter_json=json.dumps({"numero": 3}),
        connessione_json=json.dumps({"fasi": "trifase"}),
        accumulo_json=json.dumps({"presente": False}),
        fonte_json=json.dumps({"m2_omesso": False}),
    )
    slots = {
        "unifilare_slots": {"DG_In_A": 16, "AC_FV_differenziale_Idn_mA": 300, "AC_FV_differenziale_tipo": "A", "AC_utenze_differenziale_Idn_mA": 30, "DC_cavo_tipo": "H1Z2Z2-K", "DC_cavo_sezione_mm2": 4, "DC_sezionatore_A": 16, "DC_sezionatore_V": 690, "SPI_DDI": "ABB CM-UFD.M22"},
        "stringhe": [{"id": "S1", "moduli": 8, "potenza_wp": 2160}, {"id": "S2", "moduli": 10, "potenza_wp": 2700}, {"id": "S3", "moduli": 14, "potenza_wp": 2580}],
        "uscite_inverter": [{"id": "INV1", "potenza_w": 3000}, {"id": "INV2", "potenza_w": 3000}, {"id": "INV3", "potenza_w": 3300}],
    }
    svg = graph_to_svg(build_graph(commessa, slots))
    Path("unifilare_dossena.svg").write_text(svg)
    export_pdf(svg, "unifilare_dossena.pdf")
    print("unifilare_dossena.svg e unifilare_dossena.pdf generati dal builder comune")


if __name__ == "__main__":
    main()
