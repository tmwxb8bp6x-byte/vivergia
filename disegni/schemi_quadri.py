"""Schema parametrico dei quadri BT per il motore disegni D3.

Il modulo descrive la composizione e le verifiche CEI 0-21 come dati strutturati
e le rende in SVG/PDF usando gli stessi simboli IEC 60617 del generatore
unifilare. Ogni soglia e' marcata VER: il perito deve confermare ed emettere.
"""
from __future__ import annotations

import json
from html import escape
from pathlib import Path
from typing import Any

from .iec60617 import SYMBOL_CATALOG, SYMBOL_DEFS, symbol_note


STATO = "bozza - DA VALIDARE PERITO"
VER = "VER"

SPI_THRESHOLDS = [
    ("59.S1", "1.10 Vn", "<= 3 s · media mobile 10 min"),
    ("59.S2", "1.15 Vn", "0.2 s"),
    ("27.S1", "0.85 Vn", "1.5 s"),
    ("27.S2", "0.15 Vn", "0.2 s · obbligatoria >11.08 kW"),
    ("81>.S1", "50.2 Hz", "0.1 s"),
    ("81<.S1", "49.8 Hz", "0.1 s"),
    ("81>.S2", "51.5 Hz", "tempo configurabile"),
    ("81<.S2", "47.5 Hz", "tempo configurabile"),
    ("Telescatto", "-", "0.05 s"),
]

POWER_THRESHOLDS = [
    ("mono_tri", "6 kW", "soglia mono/trifase; DSO puo' elevare a 10 kW"),
    ("trifase", ">10 kW", "trifase obbligatoria"),
    ("tipo_a_b", "11.08 kW", "confine Tipo A/B; SPI esterna e 27.S2 oltre soglia"),
    ("rincalzo", "20 kW", "rincalzo DDI / ridondanza da verificare"),
    ("teledistacco", "2026", "obbligo e scadenza da confermare con DSO/ARERA"),
]


def _json(value: str | None) -> dict[str, Any]:
    try:
        return json.loads(value or "{}")
    except json.JSONDecodeError:
        return {}


def _value(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _node(nodes: list[dict[str, Any]], node_id: str, label: str, symbol: str, **attrs: Any) -> None:
    nodes.append({"id": node_id, "label": label, "symbol": symbol, **attrs})


def _text_width(text: str, font_size: float) -> float:
    return len(text) * font_size * 0.58


def build_quadri_graph(commessa: Any, slots: dict[str, Any]) -> dict[str, Any]:
    """Costruisce QDC, quadro FV, parallelo e un quadro DC per MPPT."""
    slot = slots.get("unifilare_slots", slots)
    inverter = _json(_value(commessa, "inverter_json", "{}"))
    connection = _json(_value(commessa, "connessione_json", "{}"))
    storage = _json(_value(commessa, "accumulo_json", "{}"))
    strings = slots.get("stringhe") or []
    n_mppt = int(inverter.get("mppt") or len(strings) or 1)
    phases = str(connection.get("fasi") or "trifase").lower()
    power = float(_value(commessa, "potenza_kw_ac", 0) or 0)
    vn = "400 V" if phases == "trifase" else "230 V"

    thresholds = [
        {"id": key, "value": value, "note": note, "status": VER}
        for key, value, note in SPI_THRESHOLDS + POWER_THRESHOLDS
    ]
    ddg = "rincalzo DDI (~0.5 s)" if power > 20 else "non previsto: soglia >20 kW · VER"
    quadri: list[dict[str, Any]] = []

    qdc_nodes: list[dict[str, Any]] = []
    _node(qdc_nodes, "qdc_dg", "DG utenze", "breaker", detail=f"In {slot.get('DG_In_A', 'DA VERIFICARE')} A")
    _node(qdc_nodes, "qdc_rcd", "Differenziale utenze", "rcd", detail=f"Idn {slot.get('AC_utenze_differenziale_Idn_mA', 30)} mA · linea separata")
    quadri.append({"id": "qdc_utenze", "label": "QDC utenze", "nodes": qdc_nodes, "edges": [["qdc_dg", "qdc_rcd"]]})

    qfv_nodes: list[dict[str, Any]] = []
    _node(qfv_nodes, "qfv_breaker", "Protezione FV AC", "breaker", detail="quadro FV")
    _node(qfv_nodes, "qfv_rcd", "Differenziale linea FV", "rcd", detail=f"Idn {slot.get('AC_FV_differenziale_Idn_mA', 300)} mA · Tipo {slot.get('AC_FV_differenziale_tipo', 'A')}")
    _node(qfv_nodes, "qfv_spd", "SPD AC Tipo 2", "spd", detail="protezione sovratensione")
    quadri.append({"id": "qfv_ac", "label": "Quadro FV AC", "nodes": qfv_nodes, "edges": [["qfv_breaker", "qfv_rcd"], ["qfv_rcd", "qfv_spd"]]})

    parallel_nodes: list[dict[str, Any]] = []
    _node(parallel_nodes, "par_m1", "M1", "meter", detail="contatore bidirezionale / POD")
    _node(parallel_nodes, "par_dg", "DG", "breaker", detail=f"In {slot.get('DG_In_A', 'DA VERIFICARE')} A")
    _node(parallel_nodes, "par_spi", "SPI / DDI", "pi", detail=f"{slot.get('SPI_DDI', 'CEI 0-21 · modello DA VERIFICARE')} · {vn}")
    _node(parallel_nodes, "par_ddg", "DDG", "breaker", detail=ddg)
    if storage.get("presente"):
        _node(parallel_nodes, "par_acc", "Accumulo", "disconnect", detail=f"{storage.get('kwh', 'DA VERIFICARE')} kWh · schema Allegato L VER")
    parallel_edges = [["par_m1", "par_dg"], ["par_dg", "par_spi"], ["par_spi", "par_ddg"]]
    if storage.get("presente"):
        parallel_edges.append(["par_ddg", "par_acc"])
    quadri.append({"id": "qparallelo", "label": "Quadro consegna / parallelo", "nodes": parallel_nodes, "edges": parallel_edges})

    for index in range(1, n_mppt + 1):
        dc_nodes: list[dict[str, Any]] = []
        _node(dc_nodes, f"dc{index}_sez", "Sezionatore DC", "disconnect", detail=f"In {slot.get('DC_sezionatore_A', 'DA VERIFICARE')} A · {slot.get('DC_sezionatore_V', 'DA VERIFICARE')} V DC")
        _node(dc_nodes, f"dc{index}_spd", "SPD DC Tipo 2", "spd", detail="SPD DC · VER")
        parallel_count = sum(1 for item in strings if (item.get("mppt") or item.get("id", "").lower().startswith(f"s{index}")))
        if parallel_count >= 3:
            _node(dc_nodes, f"dc{index}_fuse", "Fusibile stringa", "fuse", detail="taglia da calcolo · VER")
        _node(dc_nodes, f"dc{index}_string", f"Stringa MPPT {index}", "diode", detail="diodo/blocco · IEC 05-03-01")
        _node(dc_nodes, f"dc{index}_pe", "PE / terra", "ground", detail="equipotenziale")
        edges = [[f"dc{index}_sez", f"dc{index}_spd"]]
        if parallel_count >= 3:
            edges.append([f"dc{index}_spd", f"dc{index}_fuse"])
            edges.append([f"dc{index}_fuse", f"dc{index}_string"])
        else:
            edges.append([f"dc{index}_spd", f"dc{index}_string"])
        edges.append([f"dc{index}_string", f"dc{index}_pe"])
        quadri.append({"id": f"qdc_{index}", "label": f"Quadro DC MPPT {index}", "nodes": dc_nodes, "edges": edges})

    return {
        "stato": STATO,
        "impianto": {"kwp": _value(commessa, "potenza_kwp_dc", None), "kw_ac": power, "fasi": phases, "vn": vn, "n_mppt": n_mppt, "accumulo": bool(storage.get("presente"))},
        "quadri": quadri,
        "soglie": thresholds,
        "coerenza_slots": {key: slot.get(key) for key in ("DG_In_A", "DC_cavo_tipo", "DC_cavo_sezione_mm2", "AC_FV_differenziale_Idn_mA", "SPI_DDI")},
    }


def quadri_to_svg(graph: dict[str, Any]) -> str:
    """Renderizza lo schema quadri con colonne stabili e annotazioni leggibili."""
    layout_width = 1380
    row_height = 190
    threshold_height = 390
    height = 90 + len(graph["quadri"]) * row_height + threshold_height
    # First pass uses a stable layout; the final width is calculated from every
    # visible label and IEC annotation, including centred text extents.
    x_by_row: list[dict[str, float]] = []
    content_right = 30.0
    for row, quadro in enumerate(graph["quadri"]):
        nodes = quadro["nodes"]
        x_positions = {node["id"]: 120 + index * (1120 / max(1, len(nodes) - 1)) for index, node in enumerate(nodes)}
        x_by_row.append(x_positions)
        for node in nodes:
            x = x_positions[node["id"]]
            content_right = max(content_right, x + _text_width(node["label"], 10) / 2, x + _text_width(node.get("detail", ""), 8) / 2)
            symbol = node["symbol"]
            if symbol in SYMBOL_CATALOG:
                content_right = max(content_right, x + _text_width(symbol_note(symbol), 7) / 2)
    width = max(900, int(round(content_right + 40)))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Arial,Helvetica,sans-serif">', SYMBOL_DEFS, '<rect width="100%" height="100%" fill="white"/>']
    out.append(f'<text x="28" y="32" font-size="20" font-weight="700">D3 · Schema quadri BT · {escape(STATO)}</text>')
    out.append(f'<text x="28" y="54" font-size="11" fill="#555">Soglie CEI 0-21: ogni valore e&apos; marcato VER fino a riscontro sul testo ufficiale.</text>')
    for row, quadro in enumerate(graph["quadri"]):
        top = 75 + row * row_height
        out.append(f'<line x1="20" y1="{top + row_height - 8}" x2="{width - 20}" y2="{top + row_height - 8}" stroke="#d6d6d6"/>')
        out.append(f'<text x="28" y="{top + 20}" font-size="15" font-weight="700">{escape(quadro["label"])}</text>')
        nodes = quadro["nodes"]
        x_positions = x_by_row[row]
        y = top + 82
        for source, target in quadro["edges"]:
            if source in x_positions and target in x_positions:
                out.append(f'<line x1="{x_positions[source]:.1f}" y1="{y}" x2="{x_positions[target]:.1f}" y2="{y}" stroke="#111" stroke-width="2"/>')
        for node in nodes:
            x = x_positions[node["id"]]
            symbol = node["symbol"]
            out.append(f'<use data-q100-type="symbol:{node["id"]}" data-q100-bbox="{x - 25:.1f},{y - 25:.1f},50,50" href="#{symbol}" x="{x - 25:.1f}" y="{y - 25:.1f}" width="50" height="50"/>')
            out.append(f'<text x="{x:.1f}" y="{y - 38:.1f}" text-anchor="middle" font-size="10" font-weight="600">{escape(node["label"])}</text>')
            out.append(f'<text x="{x:.1f}" y="{y + 40:.1f}" text-anchor="middle" font-size="8" fill="#176b3a">{escape(node.get("detail", ""))}</text>')
            note = symbol_note(symbol) if symbol in SYMBOL_CATALOG else ""
            if note:
                out.append(f'<text x="{x:.1f}" y="{y + 52:.1f}" text-anchor="middle" font-size="7" fill="#8a4b08">{escape(note)}</text>')

    top = 75 + len(graph["quadri"]) * row_height + 15
    out.append(f'<text x="28" y="{top + 18}" font-size="15" font-weight="700">Soglie e verifiche CEI 0-21</text>')
    for index, item in enumerate(graph["soglie"]):
        col = index // 8
        line = index % 8
        x = 40 + col * 650
        y = top + 45 + line * 28
        out.append(f'<text x="{x}" y="{y}" font-size="10"><tspan font-weight="700">{escape(item["id"])}</tspan>  {escape(item["value"])}  {escape(item["note"])}  <tspan fill="#176b3a" font-weight="700">{item["status"]}</tspan></text>')
    out.append(f'<text x="28" y="{height - 20}" font-size="10" fill="#555">{escape(STATO)} · il software non firma.</text></svg>')
    return "".join(out)


def export_pdf(svg: str, path: str | Path) -> None:
    from weasyprint import HTML
    HTML(string=svg).write_pdf(str(path))
