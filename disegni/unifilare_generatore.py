"""Generatore unifilare BT parametrico, con grafo e simboli SVG.

Il risultato e' una bozza tecnica: la conformita' CEI, il dimensionamento e la
firma restano responsabilita' del professionista.
"""
import json
from html import escape
from pathlib import Path
from typing import Any, Dict, Iterable, List

from .iec60617 import SYMBOL_CATALOG, SYMBOL_DEFS as IEC_SYMBOL_DEFS, SYMBOL_FOR_TYPE as IEC_SYMBOL_FOR_TYPE, symbol_note


STATO = "bozza - DA VALIDARE PERITO"


def _json(value: str | None) -> Dict[str, Any]:
    try:
        return json.loads(value or "{}")
    except json.JSONDecodeError:
        return {}


def _value(commessa: Any, name: str, default=None):
    if isinstance(commessa, dict):
        return commessa.get(name, default)
    return getattr(commessa, name, default)


def _slots(slots: Dict[str, Any]) -> Dict[str, Any]:
    return slots.get("unifilare_slots", slots)


def _node(nodes: List[Dict[str, Any]], node_id: str, tipo: str, label: str, **attrs) -> None:
    nodes.append({"id": node_id, "tipo": tipo, "label": label, **attrs})


def build_graph(commessa: Any, slots: Dict[str, Any]) -> Dict[str, Any]:
    slot = _slots(slots)
    modules = _json(_value(commessa, "moduli_json", "{}"))
    inverter = _json(_value(commessa, "inverter_json", "{}"))
    connection = _json(_value(commessa, "connessione_json", "{}"))
    source = _json(_value(commessa, "fonte_json", "{}"))
    strings = slots.get("stringhe") or modules.get("sottocampi") or []
    inverter_outputs = slots.get("uscite_inverter") or inverter.get("uscite") or []
    n_mppt = int(inverter.get("mppt") or len(inverter_outputs) or len(strings) or 1)
    n_strings = len(strings) or int(modules.get("numero_stringhe") or n_mppt)
    fasi = str(connection.get("fasi") or connection.get("fase") or "trifase").lower()
    m2_omesso = bool(source.get("m2_omesso") or source.get("m2_non_accise"))
    accumulo = _json(_value(commessa, "accumulo_json", "{}"))
    has_storage = bool(accumulo.get("presente"))

    nodes: List[Dict[str, Any]] = []
    edges: List[List[str]] = []
    _node(nodes, "rete", "rete_bt", "Rete BT", fasi=fasi, tensione_v=400 if fasi == "trifase" else 230)
    _node(nodes, "m1", "misuratore_scambio", "M1", funzione="energia scambiata")
    _node(nodes, "dg", "interruttore_generale", "DG", in_a=slot.get("DG_In_A"), curva="C")
    _node(nodes, "pi", "protezione_interfaccia", "PI / DDI", modello=slot.get("SPI_DDI"), norma="CEI 0-21")
    _node(nodes, "nodo", "nodo_parallelo", "Nodo di parallelo")
    _node(nodes, "qd", "quadro_utenze", "QD utenze", differenziale_idn_ma=slot.get("AC_utenze_differenziale_Idn_mA"))
    _node(nodes, "qfv", "quadro_fv", "Quadro FV", differenziale_idn_ma=slot.get("AC_FV_differenziale_Idn_mA"), differenziale_tipo=slot.get("AC_FV_differenziale_tipo"))
    if not m2_omesso:
        _node(nodes, "m2", "misuratore_produzione", "M2", funzione="energia prodotta")
    _node(nodes, "inv", "inverter", "Inverter", mppt=n_mppt, accumulo=has_storage)
    if has_storage:
        _node(nodes, "accumulo", "accumulo", "Accumulo", kwh=accumulo.get("kwh"))

    for a, b in [("rete", "m1"), ("m1", "dg"), ("dg", "pi"), ("pi", "nodo"), ("nodo", "qd"), ("nodo", "qfv")]:
        edges.append([a, b])
    if not m2_omesso:
        edges.extend([["qfv", "m2"], ["m2", "inv"]])
    else:
        edges.append(["qfv", "inv"])
    if has_storage:
        edges.append(["inv", "accumulo"])
    for index in range(1, n_mppt + 1):
        mppt_id = f"mppt{index}"
        sez_id = f"sezdc{index}"
        spd_id = f"spddc{index}"
        _node(nodes, mppt_id, "mppt", f"MPPT {index}")
        _node(nodes, sez_id, "sezionatore_dc", "Sezionatore DC", in_a=slot.get("DC_sezionatore_A"), vdc=slot.get("DC_sezionatore_V"))
        _node(nodes, spd_id, "spd_dc", "SPD DC")
        edges.extend([["inv", mppt_id], [mppt_id, sez_id], [sez_id, spd_id]])
        assigned = [item for idx, item in enumerate(strings) if idx % n_mppt == index - 1]
        if not assigned:
            assigned = [{"id": f"S{index}", "moduli": None}]
        for item_index, item in enumerate(assigned, 1):
            sid = str(item.get("id") or f"S{index}_{item_index}").lower()
            string_id = f"stringa_{sid}"
            terra_id = f"terra_{sid}"
            _node(nodes, string_id, "stringa", f"Stringa {str(item.get('id') or index)}", moduli=item.get("moduli"), wp=item.get("potenza_wp"), cavo_tipo=slot.get("DC_cavo_tipo"), sezione_mm2=slot.get("DC_cavo_sezione_mm2"))
            _node(nodes, terra_id, "terra", "PE / terra")
            edges.extend([[spd_id, string_id], [string_id, terra_id]])

    return {"stato": STATO, "impianto": {"kwp": _value(commessa, "potenza_kwp_dc"), "kw_ac": _value(commessa, "potenza_kw_ac"), "fasi": fasi, "accumulo": has_storage, "m2_omesso": m2_omesso}, "nodi": nodes, "archi": edges}


SYMBOL_DEFS = """
<defs>
 <symbol id="breaker" viewBox="0 0 40 40"><rect x="8" y="8" width="24" height="24" fill="white" stroke="#111"/><path d="M12 28 L28 12" stroke="#111" stroke-width="2"/></symbol>
 <symbol id="diff" viewBox="0 0 40 40"><rect x="7" y="7" width="26" height="26" fill="white" stroke="#111"/><path d="M12 20h16M16 14v12M24 14v12" stroke="#111"/></symbol>
 <symbol id="disconnect" viewBox="0 0 40 40"><path d="M20 4v12M20 24v12M10 20h20" stroke="#111" stroke-width="2"/><circle cx="20" cy="20" r="4" fill="white" stroke="#111"/></symbol>
 <symbol id="meter" viewBox="0 0 40 40"><circle cx="20" cy="20" r="14" fill="white" stroke="#111"/><text x="20" y="23" text-anchor="middle" font-size="8">kWh</text></symbol>
 <symbol id="pi" viewBox="0 0 40 40"><rect x="5" y="7" width="30" height="26" fill="white" stroke="#111"/><path d="M10 25h20M13 12v8M20 12v8M27 12v8" stroke="#111"/></symbol>
 <symbol id="spd" viewBox="0 0 40 40"><path d="M20 5v10M10 32l10-17 10 17M10 32h20" fill="none" stroke="#111" stroke-width="2"/></symbol>
 <symbol id="inverter" viewBox="0 0 60 42"><rect x="4" y="4" width="52" height="34" fill="white" stroke="#111"/><path d="M10 27h12l4-14 5 18 5-12h12" fill="none" stroke="#111"/></symbol>
 <symbol id="string" viewBox="0 0 70 34"><rect x="4" y="5" width="26" height="24" fill="white" stroke="#111"/><path d="M4 13h26M4 21h26M13 5v24M22 5v24" stroke="#111"/><path d="M35 17h30" stroke="#111"/></symbol>
 <symbol id="ground" viewBox="0 0 40 40"><path d="M20 5v17M8 25h24M12 30h16M16 35h8" stroke="#111" stroke-width="2"/></symbol>
</defs>"""


SYMBOL_FOR_TYPE = {"interruttore_generale": "breaker", "misuratore_scambio": "meter", "misuratore_produzione": "meter", "protezione_interfaccia": "pi", "sezionatore_dc": "disconnect", "spd_dc": "spd", "inverter": "inverter", "stringa": "string", "terra": "ground", "quadro_fv": "diff", "quadro_utenze": "diff"}

# The renderer uses the reviewed catalog above; the older names remain only for
# compatibility with callers importing this module.
SYMBOL_DEFS = IEC_SYMBOL_DEFS
SYMBOL_FOR_TYPE = IEC_SYMBOL_FOR_TYPE


def _human_detail(node: Dict[str, Any]) -> str:
    tipo = node["tipo"]
    if tipo == "interruttore_generale":
        return f"In {node.get('in_a', 'DA VERIFICARE')} A · curva {node.get('curva', 'C')}"
    if tipo == "protezione_interfaccia":
        return f"{node.get('modello') or 'Interfaccia CEI 0-21 · modello DA VERIFICARE'} · CEI 0-21"
    if tipo in {"quadro_fv", "quadro_utenze"}:
        idn = node.get("differenziale_idn_ma", "DA VERIFICARE")
        kind = node.get("differenziale_tipo", "A")
        return f"Idn {idn} mA · Tipo {kind}"
    if tipo == "sezionatore_dc":
        return f"{node.get('in_a', 'DA VERIFICARE')} A · {node.get('vdc', 'DA VERIFICARE')} V DC"
    if tipo == "stringa":
        count = node.get("moduli", "DA VERIFICARE")
        wp = node.get("wp", "DA VERIFICARE")
        section = node.get("sezione_mm2", "DA VERIFICARE")
        return f"{count} moduli · {wp} Wp · {section} mmq"
    if tipo == "inverter":
        return f"{node.get('mppt', 'DA VERIFICARE')} MPPT"
    return ""


def _text_width(text: str, font_size: float) -> float:
    """Stima conservativa della larghezza SVG per il calcolo del canvas."""
    return len(text) * font_size * 0.58


def graph_to_svg(graph: Dict[str, Any], width: int | None = None, height: int | None = None) -> str:
    """Renderizza senza clipping: larghezza e colonne dipendono dalle stringhe."""
    mppts = [node for node in graph["nodi"] if node["tipo"] == "mppt"]
    strings = [node for node in graph["nodi"] if node["tipo"] == "stringa"]
    height = height or 1030
    total_columns = max(1, len(strings))
    left = 150
    gap = 190
    last_string_x = left + (total_columns - 0.5) * gap
    accumulation_x = last_string_x + 240
    if width is None:
        width = max(980, (accumulation_x + 240 if graph["impianto"].get("accumulo") else last_string_x + 280)) + 60
    width = int(round(width))
    positions: Dict[str, tuple[float, float]] = {}
    main = ["rete", "m1", "dg", "pi", "nodo"]
    for index, node_id in enumerate(main):
        positions[node_id] = (170, 70 + index * 72)
    branch_y = 430
    qfv_x = width * (0.60 if graph["impianto"].get("accumulo") else 0.66)
    positions.update({"qd": (width * 0.28, branch_y), "qfv": (qfv_x, branch_y), "m2": (qfv_x, 505), "inv": (qfv_x, 580), "accumulo": (accumulation_x, 580)})

    groups: List[List[Dict[str, Any]]] = []
    for index, mppt in enumerate(mppts):
        children = []
        for source, target in graph["archi"]:
            if source == mppt["id"]:
                sez = target
                spd = next((target2 for src2, target2 in graph["archi"] if src2 == sez), None)
                children.extend(graph_node for src2, target2 in graph["archi"] if spd is not None and src2 == spd for graph_node in graph["nodi"] if graph_node["id"] == target2 and graph_node["tipo"] == "stringa")
        groups.append(children)
    col_index = 0
    for index, mppt in enumerate(mppts):
        children = groups[index] or [{"id": f"stringa_{index + 1}", "tipo": "stringa", "label": f"Stringa {index + 1}", "moduli": "DA VERIFICARE"}]
        child_x = [left + (col_index + offset + 0.5) * gap for offset in range(len(children))]
        col_index += len(children)
        x = sum(child_x) / len(child_x)
        positions[mppt["id"]] = (x, 655)
        positions[f"sezdc{index + 1}"] = (x, 735)
        positions[f"spddc{index + 1}"] = (x, 815)
        for child, child_x_value in zip(children, child_x):
            positions[child["id"]] = (child_x_value, 895)
            positions[f"terra_{child['id'].removeprefix('stringa_')}"] = (child_x_value, 975)

    # Fit after all positions exist, including human labels and IEC notes.
    # The previous fixed margin only considered node centres and clipped the
    # final MPPT annotation on wide projects.
    content_right = 30.0
    dc_types = {"mppt", "sezionatore_dc", "spd_dc", "stringa", "terra"}
    for node in graph["nodi"]:
        if node["id"] not in positions:
            continue
        x, _ = positions[node["id"]]
        symbol = SYMBOL_FOR_TYPE.get(node["tipo"])
        detail = _human_detail(node)
        if node["tipo"] in dc_types:
            content_right = max(content_right, x + _text_width(node["label"], 11) / 2, x + _text_width(detail, 9) / 2)
            if symbol in SYMBOL_CATALOG:
                content_right = max(content_right, x + 39 + _text_width(symbol_note(symbol), 6.5))
        else:
            content_right = max(content_right, x + 34 + _text_width(node["label"], 11), x + 34 + _text_width(detail, 9))
            if symbol in SYMBOL_CATALOG:
                content_right = max(content_right, x + 34 + _text_width(symbol_note(symbol), 7))
    width = max(width, int(round(content_right + 40)))

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Arial,Helvetica,sans-serif">', SYMBOL_DEFS, '<rect width="100%" height="100%" fill="white"/>']
    out.append(f'<text x="30" y="30" font-size="18" font-weight="700">Unifilare BT · {escape(STATO)}</text>')
    for source, target in graph["archi"]:
        if source in positions and target in positions:
            x1, y1 = positions[source]; x2, y2 = positions[target]
            out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#111" stroke-width="2"/>')
    for node in graph["nodi"]:
        if node["id"] not in positions:
            continue
        x, y = positions[node["id"]]
        symbol = SYMBOL_FOR_TYPE.get(node["tipo"])
        if symbol:
            out.append(f'<use data-q100-type="symbol:{node["tipo"]}" data-q100-bbox="{x - 25:.1f},{y - 20:.1f},50,40" href="#{symbol}" x="{x - 25:.1f}" y="{y - 20:.1f}" width="50" height="40"/>')
            if symbol in SYMBOL_CATALOG:
                if node["tipo"] in {"mppt", "sezionatore_dc", "spd_dc", "stringa", "terra"}:
                    # Keep IEC annotation beside the symbol: the detail line below
                    # the DC component must remain readable on every branch.
                    out.append(f'<text x="{x + 39:.1f}" y="{y + 4:.1f}" text-anchor="start" font-size="6.5" fill="#8a4b08">{escape(symbol_note(symbol))}</text>')
                else:
                    out.append(f'<text x="{x + 34:.1f}" y="{y + 28:.1f}" text-anchor="start" font-size="7" fill="#8a4b08">{escape(symbol_note(symbol))}</text>')
        if node["tipo"] in {"mppt", "sezionatore_dc", "spd_dc", "stringa", "terra"}:
            out.append(f'<text x="{x:.1f}" y="{y - 29:.1f}" text-anchor="middle" font-size="11" font-weight="600">{escape(node["label"])}</text>')
            detail = _human_detail(node)
            if detail:
                out.append(f'<text x="{x:.1f}" y="{y + 34:.1f}" text-anchor="middle" font-size="9" fill="#176b3a">{escape(detail)}</text>')
        else:
            out.append(f'<text x="{x + 34:.1f}" y="{y - 4:.1f}" font-size="11" font-weight="600">{escape(node["label"])}</text>')
            detail = _human_detail(node)
            if detail:
                out.append(f'<text x="{x + 34:.1f}" y="{y + 12:.1f}" font-size="9" fill="#176b3a">{escape(detail)}</text>')
    out.append(f'<text x="30" y="{height - 22}" font-size="10" fill="#555">{escape(STATO)} · valori da motore calcoli; il software non firma.</text></svg>')
    return "".join(out)


def export_pdf(svg: str, path: str | Path) -> None:
    from weasyprint import HTML
    HTML(string=svg).write_pdf(str(path))


def export_dwg(graph: Dict[str, Any], path: str | Path) -> None:
    """Esporta una bozza DXF/DWG-compatible con simboli e metadati VER."""
    try:
        import ezdxf
    except ImportError as exc:
        raise NotImplementedError("Installare ezdxf per l'export CAD.") from exc
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_text(STATO.upper(), dxfattribs={"height": 5}).set_placement((0, 180))
    positions = {node["id"]: (index * 45, 150 if node["tipo"] in {"stringa", "terra"} else 170)
                 for index, node in enumerate(graph["nodi"])}
    for source, target in graph["archi"]:
        if source in positions and target in positions:
            msp.add_line(positions[source], positions[target])
    for node in graph["nodi"]:
        if node["id"] not in positions:
            continue
        x, y = positions[node["id"]]
        symbol = SYMBOL_FOR_TYPE.get(node["tipo"])
        note = symbol_note(symbol) if symbol else ""
        msp.add_text(node["label"], dxfattribs={"height": 2.5}).set_placement((x, y + 5))
        if note:
            msp.add_text(note, dxfattribs={"height": 1.8}).set_placement((x, y - 5))
    doc.saveas(str(path))


def compare_topology(graph: Dict[str, Any], expected_types: Iterable[str], expected_edge_count: int | None = None) -> Dict[str, Any]:
    generated_types = {node["tipo"] for node in graph["nodi"]}
    expected = set(expected_types)
    result = {"nodi_attesi_mancanti": sorted(expected - generated_types), "tipi_extra": sorted(generated_types - expected), "archi_generati": len(graph["archi"])}
    if expected_edge_count is not None:
        result["archi_attesi"] = expected_edge_count
        result["archi_coerenti"] = len(graph["archi"]) == expected_edge_count
    result["topologia_coerente"] = not result["nodi_attesi_mancanti"] and not result["tipi_extra"] and result.get("archi_coerenti", True)
    return result
