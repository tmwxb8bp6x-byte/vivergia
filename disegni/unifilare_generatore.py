"""Generatore unifilare BT parametrico, con grafo e simboli SVG.

Il risultato e' una bozza tecnica: la conformita' CEI, il dimensionamento e la
firma restano responsabilita' del professionista.
"""
import json
from html import escape
from pathlib import Path
from typing import Any, Dict, Iterable, List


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


def graph_to_svg(graph: Dict[str, Any], width: int = 1200, height: int = 900) -> str:
    positions: Dict[str, tuple[float, float]] = {}
    main = ["rete", "m1", "dg", "pi", "nodo"]
    for index, node_id in enumerate(main):
        positions[node_id] = (120, 70 + index * 100)
    positions.update({"qd": (390, 470), "qfv": (760, 470), "m2": (760, 570), "inv": (760, 670), "accumulo": (1010, 670)})
    mppts = [node for node in graph["nodi"] if node["tipo"] == "mppt"]
    for index, node in enumerate(mppts):
        x = 420 + index * 170
        positions[node["id"]] = (x, 770)
        positions[f"sezdc{index + 1}"] = (x, 835)
        positions[f"spddc{index + 1}"] = (x + 42, 835)
    strings = [node for node in graph["nodi"] if node["tipo"] == "stringa"]
    for index, node in enumerate(strings):
        positions[node["id"]] = (420 + index * 170, 895)
        positions[next(edge[0] for edge in graph["archi"] if edge[1] == node["id"] and edge[0].startswith("string")) if False else f"terra_{node['id'].removeprefix('stringa_')}"] = (420 + index * 170 + 42, 895)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Arial,Helvetica,sans-serif">', SYMBOL_DEFS, '<rect width="100%" height="100%" fill="white"/>']
    out.append(f'<text x="30" y="30" font-size="18" font-weight="700">Unifilare BT - {escape(STATO)}</text>')
    for source, target in graph["archi"]:
        if source in positions and target in positions:
            x1, y1 = positions[source]; x2, y2 = positions[target]
            out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#111" stroke-width="2"/>')
    for node in graph["nodi"]:
        if node["id"] not in positions:
            continue
        x, y = positions[node["id"]]
        symbol = SYMBOL_FOR_TYPE.get(node["tipo"])
        if symbol:
            out.append(f'<use href="#{symbol}" x="{x - 25}" y="{y - 20}" width="50" height="40"/>')
        out.append(f'<text x="{x + 30}" y="{y - 4}" font-size="11" font-weight="600">{escape(node["label"])}</text>')
        attrs = []
        for key in ("in_a", "differenziale_idn_ma", "differenziale_tipo", "modello", "moduli", "wp", "sezione_mm2"):
            if node.get(key) is not None:
                attrs.append(f"{key}={node[key]}")
        if attrs:
            out.append(f'<text x="{x + 30}" y="{y + 10}" font-size="9" fill="#176b3a">{escape("; ".join(attrs))}</text>')
    out.append(f'<text x="30" y="{height - 22}" font-size="10" fill="#555">{escape(STATO)} - valori da motore calcoli; il software non firma.</text></svg>')
    return "".join(out)


def export_pdf(svg: str, path: str | Path) -> None:
    from weasyprint import HTML
    HTML(string=svg).write_pdf(str(path))


def export_dwg(graph: Dict[str, Any], path: str | Path) -> None:
    """Hook futuro ezdxf: non attivo finche' non viene validata la tavola."""
    try:
        import ezdxf  # noqa: F401
    except ImportError as exc:
        raise NotImplementedError("Export DWG predisposto, ezdxf non attivo in questa fase.") from exc
    raise NotImplementedError("Export DWG predisposto ma non implementato: validare prima SVG/PDF e simbologia.")


def compare_topology(graph: Dict[str, Any], expected_types: Iterable[str], expected_edge_count: int | None = None) -> Dict[str, Any]:
    generated_types = {node["tipo"] for node in graph["nodi"]}
    expected = set(expected_types)
    result = {"nodi_attesi_mancanti": sorted(expected - generated_types), "tipi_extra": sorted(generated_types - expected), "archi_generati": len(graph["archi"])}
    if expected_edge_count is not None:
        result["archi_attesi"] = expected_edge_count
        result["archi_coerenti"] = len(graph["archi"]) == expected_edge_count
    result["topologia_coerente"] = not result["nodi_attesi_mancanti"] and not result["tipi_extra"] and result.get("archi_coerenti", True)
    return result
